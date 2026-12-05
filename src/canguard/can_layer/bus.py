"""Streaming path over python-can's `virtual` interface (no SocketCAN; works on Windows/macOS/Linux).

The streamer sends the rows of a FrameTable as `can.Message`s; the receiver rebuilds a FrameTable and decodes it
with `cantools` (an independent decoder) so tests can compare against the vectorised batch decoder.
This module only ever opens the *virtual* interface.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Iterator

import can
import numpy as np
import pandas as pd

from canguard.can_layer.frames import DATA_COLS, FRAME_COLS
from canguard.can_layer.messages import CanConfig, build_database, load_can_config

VIRTUAL = "virtual"


def _bus(channel: str) -> can.BusABC:
    return can.Bus(interface=VIRTUAL, channel=channel, receive_own_messages=False)


def frames_to_messages(ft: pd.DataFrame) -> Iterator[can.Message]:
    data = ft[DATA_COLS].to_numpy(dtype=np.uint8)
    for i, (ts, cid) in enumerate(zip(ft["t_send"].to_numpy(), ft["can_id"].to_numpy(), strict=True)):
        yield can.Message(timestamp=float(ts), arbitration_id=int(cid), is_extended_id=False,
                          data=bytes(data[i]), dlc=8)


def roundtrip_virtual_bus(ft: pd.DataFrame, channel: str = "canguard-test", timeout: float = 5.0) -> pd.DataFrame:
    """Send every frame over a virtual bus and collect them on a second node. Returns a FrameTable.

    Simulated times are carried in frame order (the virtual bus preserves order); wall-clock times are ignored.
    """
    rx = _bus(channel)
    tx = _bus(channel)
    received: list[can.Message] = []
    n = len(ft)

    def reader():
        while len(received) < n:
            msg = rx.recv(timeout=timeout)
            if msg is None:
                break
            received.append(msg)

    th = threading.Thread(target=reader, daemon=True)
    th.start()
    try:
        for m in frames_to_messages(ft):
            tx.send(m)
        th.join(timeout + 1.0)
    finally:
        tx.shutdown()
        rx.shutdown()
    if len(received) != n:
        raise RuntimeError(f"virtual bus delivered {len(received)} of {n} frames")
    out = pd.DataFrame([list(m.data) for m in received], columns=DATA_COLS).astype(np.uint8)
    out.insert(0, "t_send", ft["t_send"].to_numpy())
    out.insert(1, "t_recv", ft["t_recv"].to_numpy())
    out.insert(2, "can_id", np.array([m.arbitration_id for m in received], dtype=np.int32))
    out["injected"] = ft["injected"].to_numpy()
    return out[FRAME_COLS]


def cantools_decode(ft: pd.DataFrame, cfg: CanConfig | None = None) -> dict[str, pd.DataFrame]:
    """Reference per-frame decoder using cantools (slow; for tests and the streaming receiver)."""
    cfg = cfg or load_can_config()
    db = build_database(cfg)
    rows: dict[str, list[dict]] = {m.name: [] for m in cfg.messages}
    data = ft[DATA_COLS].to_numpy(dtype=np.uint8)
    for i, cid in enumerate(ft["can_id"].to_numpy()):
        msg = db.get_message_by_frame_id(int(cid))
        d = msg.decode(bytes(data[i]), decode_choices=False, scaling=True)
        d["t_recv"] = float(ft["t_recv"].iloc[i])
        rows[msg.name].append(d)
    return {k: pd.DataFrame(v) for k, v in rows.items()}


def live_stream(ft: pd.DataFrame, channel: str = "canguard-live", speed: float = 1.0,
                stop: threading.Event | None = None) -> None:
    """Replay frames onto the virtual bus paced in (scaled) real time. Used by the dashboard Stream mode."""
    tx = _bus(channel)
    t0 = time.perf_counter()
    try:
        for m in frames_to_messages(ft):
            if stop is not None and stop.is_set():
                break
            delay = m.timestamp / speed - (time.perf_counter() - t0)
            if delay > 0:
                time.sleep(delay)
            tx.send(m)
    finally:
        tx.shutdown()
