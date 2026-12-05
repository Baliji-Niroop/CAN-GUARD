"""Baselines for the ablation (docs/design/06 §8): timing-only rules and ML-only window features (no physics residuals)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from canguard.simulator.sim import ANALOG_SIGNALS

WINDOW_S = 2.0


def window_features(grid: pd.DataFrame, window_s: float = WINDOW_S, dt: float = 0.01) -> pd.DataFrame:
    """Non-overlapping windows of raw decoded signals: mean, std, min, max, last-first, flatness per signal."""
    k = int(window_s / dt)
    n_w = len(grid) // k
    out = {"t0": np.arange(n_w) * window_s, "t1": (np.arange(n_w) + 1) * window_s}
    for s in (*ANALOG_SIGNALS, "gear", "clutch_sw"):
        x = grid[s].to_numpy(dtype=float)[: n_w * k].reshape(n_w, k)
        x = np.nan_to_num(x, nan=0.0)
        out[f"{s}_mean"] = x.mean(1)
        out[f"{s}_std"] = x.std(1)
        if s in ANALOG_SIGNALS:
            out[f"{s}_min"] = x.min(1)
            out[f"{s}_max"] = x.max(1)
            out[f"{s}_delta"] = x[:, -1] - x[:, 0]
            # flatness on value changes (100 Hz grid holds values between frames, so compare 2 samples apart)
            out[f"{s}_flat"] = np.mean(x[:, 2:] == x[:, :-2], axis=1)
    return pd.DataFrame(out)


def timing_only_class(feats: dict) -> str:
    """Rules for the timing-only IDS: protocol anomalies -> attack, silence/loss only -> fault."""
    if feats.get("crc_errors", 0) > 0 or feats.get("counter_errors", 0) > 0 or feats.get("rate_ratio_max", 1) > 1.5:
        return "attack"
    return "fault"


def windows_to_events(times: np.ndarray, pred: np.ndarray, conf: np.ndarray, window_s: float = WINDOW_S,
                      merge_gap_s: float = 1.0) -> list[dict]:
    """Merge consecutive non-normal windows into events; class = duration-weighted majority."""
    events: list[dict] = []
    cur = None
    for t0, c, p in zip(times, pred, conf, strict=True):
        if c == "normal":
            continue
        if cur is not None and t0 - cur["t_off"] <= merge_gap_s + 1e-9:
            cur["t_off"] = t0 + window_s
            cur["votes"].append(c)
            cur["conf"].append(p)
        else:
            if cur is not None:
                events.append(cur)
            cur = {"t_on": float(t0), "t_off": float(t0 + window_s), "votes": [c], "conf": [p]}
    if cur is not None:
        events.append(cur)
    for e in events:
        vals, cnt = np.unique(e["votes"], return_counts=True)
        e["pred"] = str(vals[np.argmax(cnt)])
        e["confidence"] = float(np.mean(e["conf"]))
        del e["votes"], e["conf"]
    return events
