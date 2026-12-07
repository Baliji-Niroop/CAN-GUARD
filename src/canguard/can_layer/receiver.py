"""Receiver side: decode a FrameTable, resample to a 100 Hz grid, compute timing / counter / CRC statistics.

Signal reconstruction uses *all* frames, including ones with bad CRC (models receivers that do not check E2E;
D-020). Timing statistics are what the protocol checks consume.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from canguard.can_layer.codec import decode
from canguard.can_layer.frames import DATA_COLS
from canguard.can_layer.messages import CanConfig, load_can_config

TIMING_BIN_S = 0.1


def decode_frames(ft: pd.DataFrame, cfg: CanConfig | None = None) -> dict[str, pd.DataFrame]:
    cfg = cfg or load_can_config()
    out = {}
    for msg in cfg.messages:
        sub = ft[ft["can_id"] == msg.id]
        dec = decode(msg, sub[DATA_COLS].to_numpy(dtype=np.uint8), cfg)
        df = pd.DataFrame(dec)
        df.insert(0, "t_recv", sub["t_recv"].to_numpy())
        df.insert(1, "t_send", sub["t_send"].to_numpy())
        if "injected" in sub:
            df["injected"] = sub["injected"].to_numpy()
        out[msg.name] = df.reset_index(drop=True)
    return out


def resample(decoded: dict[str, pd.DataFrame], duration_s: float, dt: float = 0.01,
             cfg: CanConfig | None = None, signals: list[str] | None = None) -> pd.DataFrame:
    """Last-value hold on receive time. Before the first frame the first value is used. Adds age_<msg> [s]."""
    cfg = cfg or load_can_config()
    grid = np.arange(0.0, duration_s, dt)
    res = pd.DataFrame({"t": grid})
    for msg in cfg.messages:
        df = decoded[msg.name]
        names = [s.name for s in msg.signals if signals is None or s.name in signals]
        if len(df) == 0:
            for nme in names:
                res[nme] = np.nan
            res[f"age_{msg.name}"] = np.inf
            continue
        tr = df["t_recv"].to_numpy()
        idx = np.searchsorted(tr, grid, side="right") - 1
        valid = idx >= 0
        idx_c = np.maximum(idx, 0)
        for nme in names:
            res[nme] = df[nme].to_numpy()[idx_c]
        res[f"age_{msg.name}"] = np.where(valid, grid - tr[idx_c], np.inf)
    return res


def unknown_id_counts(ft: pd.DataFrame, duration_s: float, cfg: CanConfig | None = None,
                      bin_s: float = TIMING_BIN_S) -> np.ndarray:
    """Count frames per bin_s bin whose arbitration ID is not defined in CanConfig."""
    cfg = cfg or load_can_config()
    nb = max(1, int(np.ceil(duration_s / bin_s)))
    if not len(ft):
        return np.zeros(nb, dtype=float)
    known = {m.id for m in cfg.messages}
    unk = ft[~ft["can_id"].isin(known)]
    if not len(unk):
        return np.zeros(nb, dtype=float)
    tr = unk["t_recv"].to_numpy(dtype=float)
    b = np.clip((tr / bin_s).astype(int), 0, nb - 1)
    return np.bincount(b, minlength=nb).astype(float)


def timing_stats(decoded: dict[str, pd.DataFrame], duration_s: float, cfg: CanConfig | None = None,
                 bin_s: float = TIMING_BIN_S, unknown_counts: np.ndarray | None = None) -> pd.DataFrame:
    """Per-message statistics on bin_s bins: rate ratio, counter errors, CRC errors, near-duplicates, max gap."""
    cfg = cfg or load_can_config()
    nb = max(1, int(np.ceil(duration_s / bin_s)))
    out = pd.DataFrame({"t": np.arange(nb) * bin_s})
    out["UnknownID_cnt"] = (
        np.asarray(unknown_counts, dtype=float)[:nb] if unknown_counts is not None else np.zeros(nb, dtype=float)
    )
    for msg in cfg.messages:
        df = decoded[msg.name]
        tr = df["t_recv"].to_numpy()
        b = np.minimum((tr / bin_s).astype(int), nb - 1)
        cnt = np.bincount(b, minlength=nb)
        expected = bin_s / msg.period_s
        c = df["counter"].to_numpy()
        dc = np.diff(c, prepend=c[:1] - 1) % 16 if len(c) else c
        cerr = ~np.isin(dc, (1, 2, 3))
        crc_err = ~df["crc_ok"].to_numpy(dtype=bool)
        dtp = np.diff(tr, prepend=tr[:1] - msg.period_s) if len(tr) else tr
        dup = dtp < 0.5 * msg.period_s
        # max silence: gap from previous frame, attributed to the bin where the gap ends; also ongoing silence
        gap = np.zeros(nb)
        if len(tr):
            np.maximum.at(gap, b, dtp)
            last = np.searchsorted(tr, out["t"].to_numpy() + bin_s, side="right") - 1
            ongoing = np.where(last >= 0, out["t"].to_numpy() + bin_s - tr[np.maximum(last, 0)], bin_s)
            gap = np.maximum(gap, ongoing)
        else:
            gap[:] = duration_s
        out[f"{msg.name}_rate"] = cnt / expected
        out[f"{msg.name}_cnt_err"] = np.bincount(b, weights=cerr, minlength=nb)
        out[f"{msg.name}_crc_err"] = np.bincount(b, weights=crc_err, minlength=nb)
        out[f"{msg.name}_dup"] = np.bincount(b, weights=dup, minlength=nb)
        out[f"{msg.name}_gap"] = gap / msg.period_s  # in periods
    return out
