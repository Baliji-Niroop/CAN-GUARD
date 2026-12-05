"""Frame scheduler: 100 Hz signals -> timestamped CAN frames with jitter, natural loss, counters and CRC.

Attacks and some benign/fault effects act on the *frame plan* through FrameOps (callables), so the batch and
streaming paths share one source of frames.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
import pandas as pd

from canguard.can_layer.codec import encode
from canguard.can_layer.messages import CanConfig, MessageDef, load_can_config

DATA_COLS = [f"d{k}" for k in range(8)]
FRAME_COLS = ["t_send", "t_recv", "can_id", *DATA_COLS, "injected"]

# A FrameOp receives (message definition, frame plan, rng) and returns the modified plan.
# Plan columns: t_send, counter, keep, injected, crc_override (-1 = correct CRC), <signal columns>.
FrameOp = Callable[[MessageDef, pd.DataFrame, np.random.Generator], pd.DataFrame]


def nominal_plan(msg: MessageDef, signals: pd.DataFrame, dt: float, rng: np.random.Generator,
                 loss_prob: float) -> pd.DataFrame:
    duration = float(signals["t"].iloc[-1]) + dt
    period = msg.period_s
    phase = rng.uniform(0, period)
    k = np.arange(int((duration - phase) / period))
    t_send = phase + k * period + rng.normal(0, msg.jitter_ms / 1000.0, k.size)
    t_send = np.clip(np.maximum.accumulate(t_send), 0, duration - 1e-6)
    idx = np.minimum((t_send / dt).astype(int), len(signals) - 1)  # ECU samples the latest value
    plan = pd.DataFrame({
        "t_send": t_send,
        "counter": k % 16,
        "keep": rng.random(k.size) >= loss_prob,  # lost frames still consume a counter value
        "injected": np.zeros(k.size, dtype=bool),
        "crc_override": np.full(k.size, -1, dtype=np.int64),
    })
    for s in msg.signals:
        plan[s.name] = signals[s.name].to_numpy()[idx]
    return plan


def schedule_frames(signals: pd.DataFrame, rng: np.random.Generator, cfg: CanConfig | None = None,
                    dt: float = 0.01, ops: Sequence[FrameOp] = ()) -> pd.DataFrame:
    """Return the FrameTable (sorted by receive time)."""
    cfg = cfg or load_can_config()
    parts = []
    for msg in cfg.messages:
        plan = nominal_plan(msg, signals, dt, rng, cfg.bus.natural_loss_prob)
        for op in ops:
            plan = op(msg, plan, rng)
        plan = plan[plan["keep"]].sort_values("t_send", kind="stable").reset_index(drop=True)
        data = encode(msg, {s.name: plan[s.name].to_numpy() for s in msg.signals}, plan["counter"].to_numpy(),
                      cfg, plan["crc_override"].to_numpy())
        lo, hi = cfg.bus.latency_ms
        df = pd.DataFrame(data, columns=DATA_COLS)
        df.insert(0, "t_send", plan["t_send"].to_numpy())
        df.insert(1, "t_recv", plan["t_send"].to_numpy() + rng.uniform(lo, hi, len(plan)) / 1000.0)
        df.insert(2, "can_id", msg.id)
        df["injected"] = plan["injected"].to_numpy()
        parts.append(df)
    ft = pd.concat(parts, ignore_index=True).sort_values("t_recv", kind="stable").reset_index(drop=True)
    ft["can_id"] = ft["can_id"].astype(np.int32)
    return ft[FRAME_COLS]
