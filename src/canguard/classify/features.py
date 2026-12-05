"""Explainable per-event features (docs/design/06 §6)."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from canguard.can_layer.messages import load_can_config
from canguard.physics.checks import CHECKS
from canguard.utils.config import load_yaml

MESSAGES = ("WheelSpeeds", "EngineData", "Pedals", "Steering", "Dynamics")
# physical sensor ranges (sensor datasheet knowledge; shared with configs/scenarios.yaml "signals")
SENSOR_RANGE = {k: (v["min"], v["max"]) for k, v in load_yaml("scenarios")["signals"].items()}
SIGNAL_GROUP = {"whl_spd_fl": 0, "whl_spd_fr": 0, "whl_spd_rl": 0, "whl_spd_rr": 0, "eng_rpm": 1, "gear": 1,
                "throttle_pct": 2, "brake_press": 2, "steer_angle": 3, "accel_x": 4, "yaw_rate": 4}


def _flatness(x: np.ndarray) -> float:
    if x.size < 3:
        return 0.0
    return float(np.mean(np.diff(x) == 0))


def _replay_similarity(sig: np.ndarray, i_on: int, i_off: int, max_len: int = 500) -> float:
    """Max normalised cross-correlation of the event's first differences against earlier history (FFT)."""
    seg = np.diff(sig[i_on : min(i_off + 1, i_on + max_len)])
    hist = np.diff(sig[: max(i_on - 1, 0)])
    m = seg.size
    if m < 50 or hist.size < m + 50 or np.std(seg) == 0:
        return 0.0
    seg = (seg - seg.mean()) / (seg.std() + 1e-12)
    n = hist.size
    nfft = 1 << int(np.ceil(np.log2(n + m)))
    corr = np.fft.irfft(np.fft.rfft(hist, nfft) * np.conj(np.fft.rfft(seg, nfft)), nfft)[: n - m + 1]
    c1 = np.concatenate([[0.0], np.cumsum(hist)])
    c2 = np.concatenate([[0.0], np.cumsum(hist**2)])
    s1 = c1[m:] - c1[:-m]
    s2 = c2[m:] - c2[:-m]
    std = np.sqrt(np.maximum(s2 / m - (s1 / m) ** 2, 1e-12))
    ncc = corr / (m * std)
    ncc[std < 1e-9] = 0.0
    return float(np.clip(np.max(ncc), -1, 1))


def event_features(ev, grid: pd.DataFrame, z: np.ndarray, timing: pd.DataFrame, decoded: dict[str, pd.DataFrame],
                   suspects, dt: float = 0.01) -> dict:
    cfg = load_can_config()
    n = len(grid)
    i_on, i_off = ev.i_on, ev.i_off
    seg_z = z[i_on : i_off + 1]
    absz = np.abs(np.nan_to_num(seg_z))
    involved = [CHECKS.index(c) for c in ev.checks] or list(range(len(CHECKS)))
    jtop = involved[int(np.argmax(absz[:, involved].max(axis=0)))] if absz.size else 0
    zt = np.nan_to_num(z[:, jtop])
    peak = float(absz[:, involved].max()) if absz.size else 0.0
    a0, a1 = max(0, i_on - 20), min(n - 1, i_on + 40)
    jump = np.abs(zt[a0 + 20 : a1 + 1] - zt[a0 : a1 + 1 - 20]).max() if a1 - a0 > 21 else 0.0
    hp = zt[i_on : i_off + 1] - pd.Series(zt[i_on : i_off + 1]).rolling(50, min_periods=1, center=True).mean().to_numpy()
    sign_changes = np.sum(np.diff(np.sign(zt[i_on : i_off + 1])) != 0)
    pre = slice(max(0, i_on - 1000), max(1, i_on - 100))
    post = slice(min(n - 1, i_off + 50), min(n, i_off + 250))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        pre_z = np.nanmean(np.abs(z[pre][:, involved])) if i_on > 200 else 1.0
        post_z = np.nanmean(np.abs(z[post][:, involved])) if i_off + 60 < n else np.nan
        pre_z = 1.0 if not np.isfinite(pre_z) else pre_z

    t_on, t_off = ev.t_on, ev.t_off
    feats: dict = {
        "duration": t_off - t_on, "peak_z": min(peak, 1e3), "mean_abs_z": float(np.nanmean(absz[:, involved])),
        "onset_sharpness": float(jump / (peak + 1e-9)) if peak > 0 else 0.0,
        "resid_noise_ratio": float(np.std(hp)), "spike_rate": float(sign_changes / max(t_off - t_on, dt)),
        "return_to_normal": float(post_z / (pre_z + 1e-9)) if np.isfinite(post_z) else 1.0,
        "n_checks": len(ev.checks), "n_messages_timing": len(ev.messages),
    }
    for j, c in enumerate(CHECKS):
        feats[f"chk_{c}"] = float(c in ev.checks)
        with np.errstate(all="ignore"):
            col = seg_z[:, j]
            feats[f"absmed_{c}"] = float(np.abs(np.nanmedian(col))) if np.any(~np.isnan(col)) else 0.0
    # driving context
    g = grid.iloc[i_on : i_off + 1]
    warnings.filterwarnings("ignore", category=RuntimeWarning, module=__name__)
    feats["speed_mean"] = float(np.nanmean(g[[f"whl_spd_{w}" for w in ("fl", "fr", "rl", "rr")]].max(axis=1)))
    feats["accel_abs_mean"] = float(np.nanmean(np.abs(g["accel_x"]))) if "accel_x" in g else 0.0
    feats["steer_abs_mean"] = float(np.nanmean(np.abs(g["steer_angle"]))) if "steer_angle" in g else 0.0
    feats["brake_max"] = float(np.nanmax(g["brake_press"])) if "brake_press" in g and g["brake_press"].notna().any() else 0.0
    feats["throttle_mean"] = float(np.nanmean(g["throttle_pct"])) if "throttle_pct" in g else 0.0
    # protocol / timing within the event (+0.5 s margin)
    tw = (timing["t"] >= t_on - 0.5) & (timing["t"] <= t_off + 0.5)
    tt = timing.loc[tw]
    feats["counter_errors"] = float(tt.filter(like="_cnt_err").to_numpy().sum())
    feats["crc_errors"] = float(tt.filter(like="_crc_err").to_numpy().sum())
    feats["dup_frames"] = float(tt.filter(like="_dup").to_numpy().sum())
    feats["rate_ratio_max"] = float(tt.filter(like="_rate").to_numpy().max()) if len(tt) else 1.0
    feats["gap_max"] = float(tt.filter(like="_gap").to_numpy().max()) if len(tt) else 1.0
    for m in MESSAGES:
        feats[f"tmsg_{m}"] = float(m in ev.messages)
    # culprit
    top = suspects.top if suspects is not None else None
    sc = [s for _, s in suspects.ranking] if suspects is not None else []
    feats["culprit_score_top"] = float(sc[0]) if sc else 0.0
    feats["culprit_margin"] = float(sc[0] - sc[1]) if len(sc) > 1 else float(sc[0]) if sc else 0.0
    feats["n_suspects"] = len(suspects.suspect_set) if suspects is not None else 0
    feats["suspect_group"] = SIGNAL_GROUP.get(top, -1) if top else -1
    # suspect-signal value behaviour on its own message frames
    feats.update({"suspect_flatness": 0.0, "flatness_delta": 0.0, "diff_var_ratio": 1.0, "exact_zero_frac": 0.0,
                  "at_limit_frac": 0.0, "replay_similarity": 0.0, "jitter_ratio": 1.0})
    if top and top in grid:
        msg = cfg.message_of_signal(top)
        d = decoded[msg.name]
        tr = d["t_recv"].to_numpy()
        x = d[top].to_numpy(dtype=float)
        e0, e1 = np.searchsorted(tr, [t_on, t_off])
        p0 = np.searchsorted(tr, t_on - 10.0)
        xe, xp = x[e0:e1], x[p0:e0]
        if xe.size > 3:
            feats["suspect_flatness"] = _flatness(xe)
            feats["flatness_delta"] = _flatness(xe) - _flatness(xp)
            vp = np.var(np.diff(xp)) if xp.size > 3 else np.nan
            feats["diff_var_ratio"] = float(np.log10((np.var(np.diff(xe)) + 1e-9) / (vp + 1e-9))) if np.isfinite(vp) else 0.0
            feats["exact_zero_frac"] = float(np.mean(xe == 0.0))
            lo, hi = SENSOR_RANGE.get(top, (-np.inf, np.inf))
            tol = 0.002 * (hi - lo)
            feats["at_limit_frac"] = float(np.mean((xe <= lo + tol) | (xe >= hi - tol)))
            feats["replay_similarity"] = _replay_similarity(x, e0, e1)
            dtr = np.diff(tr[e0:e1])
            feats["jitter_ratio"] = float(np.std(dtr) / (msg.jitter_ms / 1000 * np.sqrt(2) + 1e-9)) if dtr.size > 3 else 1.0
    return feats
