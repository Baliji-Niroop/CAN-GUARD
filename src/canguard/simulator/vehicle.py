"""Closed-form vehicle relations (docs/04_vehicle_model_spec.md §3). SI units unless suffixed.

Sign convention: positive yaw rate = left turn; positive steering angle = left. Reference speed v is the
rear-axle-centre forward speed. All functions accept numpy arrays.
"""

from __future__ import annotations

import numpy as np

from canguard.utils.config import VehicleParams

G = 9.81
TWO_PI_OVER_60 = 2.0 * np.pi / 60.0


def gear_ratio(p: VehicleParams, gear):
    """Overall ratio i_g * i_f for gear 1..5; NaN for neutral (0)."""
    ratios = np.array([np.nan, *p.gear_ratios]) * p.final_drive
    return ratios[np.asarray(gear, dtype=int)]


def rpm_from_speed(v_driven, gear, p: VehicleParams, radius=None):
    """n = 60 * v * i_g * i_f / (2*pi*r) [rpm]; NaN in neutral."""
    r = p.tyre_radius_m if radius is None else radius
    return np.asarray(v_driven) * gear_ratio(p, gear) / (r * TWO_PI_OVER_60)


def speed_from_rpm(rpm, gear, p: VehicleParams, radius=None):
    """v = (2*pi*n/60) * r / (i_g * i_f) [m/s]."""
    r = p.tyre_radius_m if radius is None else radius
    return np.asarray(rpm) * TWO_PI_OVER_60 * r / gear_ratio(p, gear)


def wheel_speeds(v, yaw_rate, p: VehicleParams):
    """Kinematic wheel-centre speeds (FL, FR, RL, RR) [m/s] for rigid body, zero slip angle (§3.3)."""
    v = np.asarray(v, dtype=float)
    w = np.asarray(yaw_rate, dtype=float)
    rl = v - w * p.track_rear_m / 2
    rr = v + w * p.track_rear_m / 2
    lat = p.wheelbase_m * w
    fl = np.hypot(v - w * p.track_front_m / 2, lat)
    fr = np.hypot(v + w * p.track_front_m / 2, lat)
    return fl, fr, rl, rr


def front_axle_speed(v_ref, yaw_rate, p: VehicleParams):
    """Front-axle-centre speed predicted from rear-axle-centre speed and yaw."""
    return np.hypot(np.asarray(v_ref, dtype=float), p.wheelbase_m * np.asarray(yaw_rate, dtype=float))


def yaw_rate_ss(v, delta, p: VehicleParams):
    """Steady-state yaw rate psi_dot = v*delta / (L + K_us*v^2/g) [rad/s] (§3.4)."""
    v = np.asarray(v, dtype=float)
    return v * np.asarray(delta, dtype=float) / (p.wheelbase_m + p.understeer_gradient * v**2 / G)


def delta_for_yaw(v, yaw_rate, p: VehicleParams, v_min: float = 0.5):
    """Road-wheel angle that yields a steady-state yaw rate (inverse of yaw_rate_ss)."""
    v = np.maximum(np.asarray(v, dtype=float), v_min)
    return np.asarray(yaw_rate) * (p.wheelbase_m + p.understeer_gradient * v**2 / G) / v


def max_engine_torque(rpm, p: VehicleParams):
    """Full-load torque curve: 62% at 1000 rpm rising to peak at 2500, flat to 4500, 84% at redline."""
    x = np.asarray(rpm, dtype=float)
    shape = np.interp(x, [0, 1000, 2500, 4500, p.redline_rpm], [0.55, 0.62, 1.0, 1.0, 0.84])
    return p.peak_torque_nm * shape


def engine_drag_torque(rpm):
    """Closed-throttle engine drag [N*m]."""
    return 6.0 + 0.004 * np.asarray(rpm, dtype=float)


def resistance_force(v, p: VehicleParams, mass=None):
    """Aero + rolling resistance [N] (flat road, D-011)."""
    m = p.mass_kg if mass is None else mass
    v = np.asarray(v, dtype=float)
    return 0.5 * p.air_density * p.drag_area_m2 * v * np.abs(v) + p.rolling_resistance * m * G * np.sign(v)


def predicted_accel(throttle_pct, brake_bar, gear, rpm, v, p: VehicleParams, engaged=None):
    """Nominal longitudinal acceleration from pedals (used by the pedal_accel check)."""
    gear = np.asarray(gear, dtype=int)
    ratio = np.nan_to_num(gear_ratio(p, gear), nan=0.0)
    if engaged is None:
        engaged = gear > 0
    thr = np.asarray(throttle_pct, dtype=float)
    t_eng = thr / 100.0 * max_engine_torque(rpm, p) - engine_drag_torque(rpm) * np.clip(1.0 - thr / 5.0, 0.0, 1.0)
    f_tr = np.where(engaged, p.driveline_efficiency * t_eng * ratio / p.tyre_radius_m, 0.0)
    f_br = p.mass_kg * p.brake_gain * np.asarray(brake_bar)
    a = (f_tr - f_br - resistance_force(v, p)) / p.mass_kg
    return np.clip(a, -p.friction_mu * G, p.friction_mu * G)
