"""Sensor-fault injectors (docs/design/05 §4). Faults modify the 100 Hz sensor reading before CAN encoding; counters,
CRC and timing stay healthy, except the `dropout` variant with missing frames."""

from __future__ import annotations

import numpy as np
import pandas as pd

from canguard.can_layer.frames import FrameOp
from canguard.can_layer.messages import load_can_config

SENSOR_NOISE = {  # matches configs/vehicle_hatchback.yaml (used to size noise faults)
    "whl_spd_fl": 0.1, "whl_spd_fr": 0.1, "whl_spd_rl": 0.1, "whl_spd_rr": 0.1, "eng_rpm": 10.0,
    "throttle_pct": 0.2, "brake_press": 0.2, "steer_angle": 0.2, "accel_x": 0.03, "yaw_rate": 0.05,
}


def _ramp(n: int, n_on: int) -> np.ndarray:
    return np.clip(np.arange(n) / max(n_on, 1), 0, 1)


def _segments(n: int, dt: float, seg_s: tuple[float, float], rng) -> np.ndarray:
    """Alternating off/on mask (True = dropped) starting with a dropped segment."""
    mask = np.zeros(n, dtype=bool)
    i, off = 0, True
    while i < n:
        k = max(1, int(rng.uniform(*seg_s) / dt))
        if off:
            mask[i : i + k] = True
        i += k
        off = not off
    return mask


def apply_fault(meas: pd.DataFrame, scen: dict, scen_cfg: dict, rng: np.random.Generator,
                dt: float = 0.01) -> list[FrameOp]:
    """Modify `meas` in place for one fault scenario; returns frame ops (only for dropout-with-missing-frames)."""
    fam, sig = scen["family"], scen["targets"][0]
    prm = scen["params"]
    t = meas["t"].to_numpy()
    w = (t >= scen["start"]) & (t < scen["end"])
    idx = np.flatnonzero(w)
    if idx.size == 0:
        return []
    x = meas[sig].to_numpy(dtype=float).copy()
    n = idx.size
    scale = scen_cfg["signals"][sig]["scale"]
    lo, hi = scen_cfg["signals"][sig]["min"], scen_cfg["signals"][sig]["max"]
    seg = x[idx]
    ops: list[FrameOp] = []
    if fam == "stuck_at":
        new = np.full(n, x[idx[0]])
        if prm["tiny_noise"]:
            new = new + rng.normal(0, 0.3 * SENSOR_NOISE[sig], n)
    elif fam == "dropout":
        off = _segments(n, dt, tuple(prm["segment_s"]), rng)
        new = np.where(off, 0.0, seg)
        if prm["missing_frames"]:
            msg = load_can_config().message_of_signal(sig).name
            t_off = t[idx][off]
            ops.append(_drop_frames_op(msg, t_off, dt))
    elif fam == "noise_increase":
        k = prm["sigma_x"] * SENSOR_NOISE[sig]
        new = seg + rng.normal(0, 1, n) * k * _ramp(n, int(prm["onset_s"] / dt))
    elif fam == "drift":
        tau = np.arange(n) / n
        shape = (np.exp(3 * tau) - 1) / (np.e**3 - 1)
        walk = np.cumsum(rng.normal(0, 1, n)) / np.sqrt(n) * 0.1
        new = seg + prm["magnitude"] * (shape + walk * shape)
    elif fam == "intermittent_spikes":
        new = seg.copy()
        n_sp = rng.poisson(prm["rate_hz"] * n * dt)
        for _ in range(max(1, n_sp)):
            j = rng.integers(0, n)
            L = int(rng.integers(1, 4))
            if rng.random() < 0.3:
                new[j : j + L] = 0.0
            else:
                new[j : j + L] += rng.choice([-1, 1]) * rng.uniform(*prm["magnitude_x_scale"]) * scale
    elif fam == "scale_error":
        new = seg * (1 + prm["gain"] * _ramp(n, int(prm["onset_s"] / dt)))
    elif fam == "saturation":
        level = hi if prm["to_max"] else lo
        r = _ramp(n, int(prm["transient_s"] / dt))
        new = seg * (1 - r) + level * r
    elif fam == "gain_offset":
        r = _ramp(n, int(prm["onset_s"] / dt))
        new = seg * (1 + prm["gain"] * r) + prm["offset"] * r
    else:
        raise ValueError(fam)
    x[idx] = np.clip(new, lo, hi)
    meas[sig] = x
    return ops


def _drop_frames_op(msg_name: str, t_off: np.ndarray, dt: float) -> FrameOp:
    t_sorted = np.sort(t_off)

    def op(msg, plan, rng):
        if msg.name != msg_name or t_sorted.size == 0:
            return plan
        j = np.searchsorted(t_sorted, plan["t_send"].to_numpy())
        near = np.zeros(len(plan), dtype=bool)
        for jj in (j - 1, j):
            ok = (jj >= 0) & (jj < t_sorted.size)
            near[ok] |= np.abs(t_sorted[jj[ok]] - plan["t_send"].to_numpy()[ok]) < dt
        plan = plan.copy()
        plan.loc[near, "keep"] = False
        return plan

    return op


def sample_fault_params(fam: str, sig: str, scen_cfg: dict, rng: np.random.Generator) -> dict:
    f = scen_cfg["fault"]["families"][fam]
    scale = scen_cfg["signals"][sig]["scale"]
    sgn = float(rng.choice([-1, 1]))
    if fam == "stuck_at":
        return {"tiny_noise": bool(rng.random() < f["tiny_noise_prob"])}
    if fam == "dropout":
        return {"segment_s": f["segment_s"], "missing_frames": bool(rng.random() < f["missing_frames_prob"])}
    if fam == "noise_increase":
        return {"sigma_x": float(rng.uniform(*f["sigma_x"])), "onset_s": float(rng.uniform(*f["onset_s"]))}
    if fam == "drift":
        return {"magnitude": sgn * float(rng.uniform(*f["magnitude_x_scale"])) * scale}
    if fam == "intermittent_spikes":
        return {"rate_hz": float(rng.uniform(*f["rate_hz"])), "magnitude_x_scale": f["magnitude_x_scale"]}
    if fam == "scale_error":
        return {"gain": sgn * float(rng.uniform(*f["gain_abs"])), "onset_s": float(rng.uniform(*f["onset_s"]))}
    if fam == "saturation":
        return {"to_max": bool(rng.random() < 0.5), "transient_s": float(rng.uniform(*f["transient_s"]))}
    if fam == "gain_offset":
        return {"gain": sgn * float(rng.uniform(*f["gain_abs"])),
                "offset": float(rng.choice([-1, 1])) * float(rng.uniform(*f["offset_x_scale"])) * scale,
                "onset_s": float(rng.uniform(*f["onset_s"]))}
    raise ValueError(fam)
