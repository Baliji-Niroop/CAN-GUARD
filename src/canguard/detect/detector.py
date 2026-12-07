"""EWMA + CUSUM detection on normalised residuals, timing alarms, and event segmentation (docs/design/06 §4-5)."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from canguard.can_layer.messages import CanConfig, load_can_config
from canguard.can_layer.receiver import TIMING_BIN_S
from canguard.physics.checks import CHECKS
from canguard.physics.residuals import NoiseModel


@dataclass
class DetectorParams:
    ewma_lambda: float = 0.1
    cusum_k: float = 1.0
    cusum_cap_ratio: float = 1.2  # S is capped at ratio x threshold at detection time (no windup, D-039)
    bias_tau_s: float = 120.0
    bias_freeze_z: float = 2.0
    warmup_s: float = 20.0
    warmup_tau_s: float = 5.0
    merge_gap_s: float = 1.0
    min_event_s: float = 0.1
    timing_rate_max: float = 1.5
    timing_gap_periods: float = 5.0
    thresholds: dict[str, float] = field(default_factory=lambda: dict.fromkeys(CHECKS, 30.0))
    enabled_checks: tuple[str, ...] = CHECKS
    use_timing: bool = True
    use_physics: bool = True


@dataclass
class Event:
    t_on: float
    t_off: float
    i_on: int
    i_off: int
    checks: list[str]
    messages: list[str]

    @property
    def duration(self) -> float:
        return self.t_off - self.t_on


def cusum_stats(res: pd.DataFrame, noise: NoiseModel, prm: DetectorParams, dt: float = 0.01,
                cap: np.ndarray | None = None):
    """Return (z, S) arrays (n, n_checks): bias-tracked normalised residual and two-sided CUSUM statistic.

    With cap=None S is independent of the threshold, so thresholds can be calibrated after the fact.
    With a per-check cap (n_checks,) S saturates there, so an alarm ends soon after the cause ends.
    """
    r = res[list(CHECKS)].to_numpy(dtype=float)
    cen, sig = noise.arrays(res)
    n, m = r.shape
    z = np.zeros((n, m))
    S = np.zeros((n, m))
    alpha = dt / prm.bias_tau_s
    lam, k, fz = prm.ewma_lambda, prm.cusum_k, prm.bias_freeze_z
    valid = ~np.isnan(r)
    rr = np.nan_to_num(r)
    dev = rr - cen  # deviation from the calibrated per-speed-bin centre
    alpha_w = dt / prm.warmup_tau_s
    n_warm = int(prm.warmup_s / dt)  # warm-up = first warmup_s seconds of the RUN (time-based, not valid samples)
    for j in range(m):
        b = 0.0  # residual bias (per-run sensor offsets): fast during warm-up, then slow and only while quiet
        e = sp = sm = 0.0
        cj = float(cap[j]) if cap is not None else np.inf
        dj, sj, vj = dev[:, j].tolist(), sig[:, j].tolist(), valid[:, j].tolist()
        zj, Sj = z[:, j], S[:, j]
        for i in range(n):
            if not vj[i]:
                e = sp = sm = 0.0
                continue
            x = (dj[i] - b) / sj[i]
            if i < n_warm:  # warm-up: learn per-run sensor offsets quickly, no detection
                b += alpha_w * (dj[i] - b)
                continue
            if -fz < x < fz:
                b += alpha * (dj[i] - b)
            e += lam * (x - e)
            sp = min(cj, max(0.0, sp + e - k))
            sm = min(cj, max(0.0, sm - e - k))
            zj[i] = x
            Sj[i] = sp if sp > sm else sm
    z[~valid] = np.nan
    return z, S


def timing_alarms(ts: pd.DataFrame, n_grid: int, prm: DetectorParams, cfg: CanConfig | None = None,
                  dt: float = 0.01) -> pd.DataFrame:
    """Per-message boolean alarm on the 100 Hz grid.

    Bin statistics are only known once the bin has closed, so a bin's alarm is painted on the NEXT bin (causal)."""
    cfg = cfg or load_can_config()
    rep = int(round(TIMING_BIN_S / dt))
    out = {}
    for msg in cfg.messages:
        rate = ts[f"{msg.name}_rate"].to_numpy()
        high = rate > prm.timing_rate_max
        high2 = high & np.concatenate([[False], high[:-1]])  # sustained 200 ms
        a = (ts[f"{msg.name}_crc_err"].to_numpy() > 0) | (ts[f"{msg.name}_cnt_err"].to_numpy() > 0) | high2
        a |= ts[f"{msg.name}_gap"].to_numpy() > prm.timing_gap_periods
        out[msg.name] = np.concatenate([np.zeros(rep, dtype=bool), np.repeat(a, rep)])[:n_grid]
        if len(out[msg.name]) < n_grid:
            out[msg.name] = np.pad(out[msg.name], (0, n_grid - len(out[msg.name])))
    if "UnknownID_cnt" in ts:
        u = ts["UnknownID_cnt"].to_numpy() > 0
        ua = np.concatenate([np.zeros(rep, dtype=bool), np.repeat(u, rep)])[:n_grid]
        if len(ua) < n_grid:
            ua = np.pad(ua, (0, n_grid - len(ua)))
        out["UnknownID"] = ua
    return pd.DataFrame(out)


def segment(alarms: dict[str, np.ndarray], t: np.ndarray, prm: DetectorParams, dt: float = 0.01) -> list[Event]:
    """Merge per-channel alarms (checks and messages) into events."""
    if not alarms:
        return []
    names = list(alarms)
    A = np.column_stack([alarms[nm] for nm in names]).astype(bool)
    anya = A.any(axis=1)
    idx = np.flatnonzero(anya)
    if idx.size == 0:
        return []
    gap = int(round(prm.merge_gap_s / dt))
    breaks = np.flatnonzero(np.diff(idx) > gap)
    starts = np.concatenate([[idx[0]], idx[breaks + 1]])
    ends = np.concatenate([idx[breaks], [idx[-1]]])
    msgs = {m.name for m in load_can_config().messages} | {"UnknownID"}
    events = []
    for s, e in zip(starts, ends, strict=True):
        if (e - s + 1) * dt < prm.min_event_s:
            continue
        involved = [names[j] for j in range(len(names)) if A[s : e + 1, j].any()]
        events.append(Event(float(t[s]), float(t[e]), int(s), int(e),
                            [x for x in involved if x in CHECKS], [x for x in involved if x in msgs]))
    return events


def physics_alarms(S: np.ndarray, prm: DetectorParams) -> dict[str, np.ndarray]:
    if not prm.use_physics:
        return {}
    return {c: S[:, j] > prm.thresholds[c] for j, c in enumerate(CHECKS) if c in prm.enabled_checks}


def count_events(alarm: np.ndarray, dt: float, merge_gap_s: float) -> int:
    idx = np.flatnonzero(alarm)
    if idx.size == 0:
        return 0
    return 1 + int(np.sum(np.diff(idx) > int(round(merge_gap_s / dt))))


def merged_event_count(S_list: list[np.ndarray], th: dict[str, float], prm: DetectorParams,
                       dt: float = 0.01) -> int:
    tot = 0
    for S in S_list:
        al = np.zeros(S.shape[0], dtype=bool)
        for j, c in enumerate(CHECKS):
            al |= S[:, j] > th[c]
        tot += count_events(al, dt, prm.merge_gap_s)
    return tot


MARGINS = (1.0, 1.1, 1.2, 1.3, 1.5, 1.75, 2.0, 2.5, 3.0, 4.0, 5.0)


def calibrate_with_cv(S_list: list[np.ndarray], durations_s: list[float], prm: DetectorParams,
                      budget_per_h: float, dt: float = 0.01) -> tuple[dict[str, float], float]:
    """Choose the safety margin by 2-fold cross-validation INSIDE the validation set, then fit on all of it."""
    idx = np.arange(len(S_list))
    folds = [idx % 2 == 0, idx % 2 == 1]
    chosen = MARGINS[-1]
    total_h = sum(durations_s) / 3600
    for mg in MARGINS:
        held_out_events = 0  # pooled over both folds (lower variance than requiring each half separately)
        for f in folds:
            tr = [S_list[i] for i in idx[f]]
            te = [S_list[i] for i in idx[~f]]
            h_tr = sum(durations_s[i] for i in idx[f]) / 3600
            th = calibrate_thresholds(tr, h_tr, prm, budget_per_h, margin=mg, dt=dt)
            held_out_events += merged_event_count(te, th, prm, dt)
        if held_out_events <= budget_per_h * total_h:
            chosen = mg
            break
    th = calibrate_thresholds(S_list, sum(durations_s) / 3600, prm, budget_per_h, margin=chosen, dt=dt)
    return th, chosen


def calibrate_thresholds(S_list: list[np.ndarray], hours: float, prm: DetectorParams, budget_per_h: float,
                         margin: float = 1.15, dt: float = 0.01) -> dict[str, float]:
    """Per-check threshold: smallest h giving <= budget/n_checks events per hour on validation normal runs,
    times a safety margin. Then a common scale-up until the merged rate meets the budget."""
    m = len(CHECKS)
    allowed = budget_per_h / m * hours
    th = {}
    for j, c in enumerate(CHECKS):
        allS = np.concatenate([S[:, j] for S in S_list])
        lo, hi = 0.5, max(float(allS.max()) * 1.01, 1.0)
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            n_ev = sum(count_events(S[:, j] > mid, dt, prm.merge_gap_s) for S in S_list)
            if n_ev <= allowed:
                hi = mid
            else:
                lo = mid
        th[c] = hi * margin
    scale = 1.0
    for _ in range(30):
        if merged_event_count(S_list, {c: v * scale for c, v in th.items()}, prm, dt) <= budget_per_h * hours:
            break
        scale *= 1.1
    return {c: v * scale for c, v in th.items()}
