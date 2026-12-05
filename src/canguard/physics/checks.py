"""Physics-consistency checks (docs/design/06 §1). Input: 100 Hz signal grid (decoded or measured), nominal parameters.

Each check returns a residual series; NaN marks samples where the check is masked (not applicable, or an input
signal is missing). Residuals are causal: only past samples are used (lfilter-based low-pass and lag).
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from scipy.signal import butter, lfilter

from canguard.simulator.vehicle import G, gear_ratio, predicted_accel, resistance_force
from canguard.utils.config import VehicleParams

CHECKS = ("wheel_front_lr", "wheel_rear_lr", "wheel_axle", "engine_wheel", "speed_accel", "steer_yaw", "pedal_accel")

# signals each check reads (for missing-signal masking)
CHECK_INPUTS = {
    "wheel_front_lr": ("whl_spd_fl", "whl_spd_fr", "whl_spd_rl", "whl_spd_rr", "yaw_rate"),
    "wheel_rear_lr": ("whl_spd_rl", "whl_spd_rr", "yaw_rate"),
    "wheel_axle": ("whl_spd_fl", "whl_spd_fr", "whl_spd_rl", "whl_spd_rr", "yaw_rate", "accel_x"),
    "engine_wheel": ("eng_rpm", "gear", "clutch_sw", "whl_spd_fl", "whl_spd_fr"),
    "speed_accel": ("accel_x", "whl_spd_rl", "whl_spd_rr"),
    "steer_yaw": ("steer_angle", "yaw_rate", "whl_spd_rl", "whl_spd_rr"),
    "pedal_accel": ("accel_x", "throttle_pct", "brake_press", "gear", "clutch_sw", "eng_rpm", "whl_spd_rl", "whl_spd_rr"),
}

LP_HZ = 2.0
MASK_AFTER_CLUTCH_S = 0.8
LAUNCH_ZONE_MPS = 4.5


def _lp(x: np.ndarray, fs: float, hz: float = LP_HZ) -> np.ndarray:
    b, a = butter(2, hz, fs=fs)
    x0 = np.nan_to_num(x[0]) if len(x) else 0.0
    return lfilter(b, a, np.nan_to_num(x, nan=x0) - x0) + x0


def _lag(x: np.ndarray, tau: float, dt: float) -> np.ndarray:
    alpha = 1.0 - np.exp(-dt / tau)  # exact discretisation of a first-order lag
    x0 = np.nan_to_num(x[0]) if len(x) else 0.0
    return lfilter([alpha], [1, -(1 - alpha)], np.nan_to_num(x, nan=x0) - x0) + x0


def _hold_mask(cond: np.ndarray, hold_s: float, dt: float) -> np.ndarray:
    """True where cond was true at any time in the last hold_s seconds (causal dilation)."""
    k = max(1, int(round(hold_s / dt)))
    c = np.concatenate([np.zeros(k, dtype=int), cond.astype(int)]).cumsum()
    return (c[k:] - c[:-k]) > 0


def compute_residuals(grid: pd.DataFrame, p: VehicleParams, dt: float = 0.01) -> pd.DataFrame:
    fs = 1.0 / dt
    get = lambda s: grid[s].to_numpy(dtype=float) if s in grid else np.full(len(grid), np.nan)  # noqa: E731
    fl, fr, rl, rr = (get(f"whl_spd_{w}") / 3.6 for w in ("fl", "fr", "rl", "rr"))
    yaw = np.radians(get("yaw_rate"))
    rpm, gear, clutch = get("eng_rpm"), get("gear"), get("clutch_sw")
    ax, thr, brk, steer = get("accel_x"), get("throttle_pct"), get("brake_press"), get("steer_angle")
    v_ref = 0.5 * (rl + rr)
    v_d = 0.5 * (fl + fr)
    v_ref_f = np.nan_to_num(v_ref)
    # masking speed: max of the available wheels, so spoofing some wheels to 0 cannot switch checks off
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        v_mask = np.nan_to_num(np.nanmax(np.vstack([fl, fr, rl, rr]), axis=0))
    out = pd.DataFrame({"t": grid["t"].to_numpy(), "v_ref": v_ref, "v_mask": v_mask})
    moving = v_mask >= 1.0

    # 1-2: left/right wheel agreement vs yaw (front uses the exact rigid-body kinematics)
    tf, tr_, L = p.track_front_m, p.track_rear_m, p.wheelbase_m
    fr_pred = np.hypot(v_ref + yaw * tf / 2, L * yaw)
    fl_pred = np.hypot(v_ref - yaw * tf / 2, L * yaw)
    out["wheel_front_lr"] = np.where(moving, (fr - fl) - (fr_pred - fl_pred), np.nan)
    out["wheel_rear_lr"] = np.where(moving, (rr - rl) - yaw * tr_, np.nan)
    # 3: front vs rear axle, compensating nominal longitudinal tyre slip from the measured acceleration
    #    (traction slips the driven front axle; braking slips both axles by brake distribution)
    m_ = p.mass_kg
    fx = m_ * _lp(ax, fs) + resistance_force(v_ref_f, p)
    fzf = p.front_weight_fraction * m_ * G
    fzr = (1 - p.front_weight_fraction) * m_ * G
    s_f = np.where(fx > 0, fx / (p.long_slip_stiffness * fzf), p.brake_front_fraction * fx / (p.long_slip_stiffness * fzf))
    s_r = np.where(fx > 0, 0.0, (1 - p.brake_front_fraction) * fx / (p.long_slip_stiffness * fzr))
    v_d_pred = np.hypot(v_ref / (1 + s_r), L * yaw) * (1 + s_f)
    out["wheel_axle"] = np.where(moving, v_d - v_d_pred, np.nan)

    # 4: engine to wheel with clutch / neutral / launch masking
    g_int = np.nan_to_num(gear, nan=0).astype(int).clip(0, 5)
    n_pred = np.nan_to_num(v_d) * np.nan_to_num(gear_ratio(p, g_int), nan=0.0) / (p.tyre_radius_m * 2 * np.pi / 60)
    disengaged = (g_int == 0) | (np.nan_to_num(clutch) > 0.5)
    launch = (g_int <= 1) & (np.nan_to_num(v_d) < LAUNCH_ZONE_MPS)
    masked = _hold_mask(disengaged, MASK_AFTER_CLUTCH_S, dt) | launch
    out["engine_wheel"] = np.where(~masked, (rpm - n_pred) / np.maximum(n_pred, 1000.0), np.nan)

    # 5: IMU acceleration vs derivative of reference speed (same low-pass on both sides)
    dv = np.gradient(_lp(v_ref, fs), dt)
    slow = _hold_mask(v_mask < 1.0, 1.0, dt)  # wheel-speed sensor low-speed cut-off transient
    out["speed_accel"] = np.where(~slow, _lp(ax, fs) - dv, np.nan)

    # 6: steering to yaw (steady-state bicycle model with first-order lag)
    delta = np.radians(steer) / p.steering_ratio
    yss = v_ref * delta / (L + p.understeer_gradient * v_ref**2 / G)
    out["steer_yaw"] = np.where(v_mask >= 2.0, _lp(yaw, fs) - _lp(_lag(yss, p.yaw_time_constant_s, dt), fs), np.nan)

    # 7: pedals to acceleration (nominal force model)
    a_pred = predicted_accel(np.nan_to_num(thr), np.nan_to_num(brk), g_int, np.nan_to_num(rpm, nan=p.idle_rpm),
                             v_ref_f, p, engaged=~disengaged)
    ok7 = moving & ~_hold_mask(disengaged | launch, MASK_AFTER_CLUTCH_S, dt)
    out["pedal_accel"] = np.where(ok7, _lp(ax, fs) - _lp(a_pred, fs), np.nan)

    # missing inputs -> masked
    for c, ins in CHECK_INPUTS.items():
        missing = np.zeros(len(grid), dtype=bool)
        for s in ins:
            missing |= np.isnan(get(s))
        out.loc[missing, c] = np.nan
    return out
