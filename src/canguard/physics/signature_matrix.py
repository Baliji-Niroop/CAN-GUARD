"""Signal-by-check signature matrix and culprit ranking (docs/design/06 §3).

Two layers:
1. A qualitative signature (which checks a signal participates in, with sign) — documentation and fallback.
2. A context-dependent Jacobian J (signals x checks, in z-units per unit signal change) obtained by finite
   differences of the *static* check equations at the event's operating point, divided by the calibrated noise.
   A constant error of size d on signal i moves the residual pattern by d * J_i, so the culprit is the signal whose
   J_i best explains the observed pattern (least squares <=> |cosine|).
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np

from canguard.physics.checks import CHECKS
from canguard.simulator.vehicle import G, gear_ratio, predicted_accel, resistance_force
from canguard.utils.config import VehicleParams

SIGNATURE: dict[str, dict[str, object]] = {
    "whl_spd_fl": {"wheel_front_lr": -1, "wheel_axle": +1, "engine_wheel": -1},
    "whl_spd_fr": {"wheel_front_lr": +1, "wheel_axle": +1, "engine_wheel": -1},
    "whl_spd_rl": {"wheel_rear_lr": -1, "wheel_axle": -1, "speed_accel": "p", "steer_yaw": "p", "pedal_accel": "p"},
    "whl_spd_rr": {"wheel_rear_lr": +1, "wheel_axle": -1, "speed_accel": "p", "steer_yaw": "p", "pedal_accel": "p"},
    "eng_rpm": {"engine_wheel": +1, "pedal_accel": "p"},
    "gear": {"engine_wheel": "p", "pedal_accel": "p"},
    "throttle_pct": {"pedal_accel": -1},
    "brake_press": {"pedal_accel": +1},
    "steer_angle": {"steer_yaw": -1},
    "accel_x": {"speed_accel": +1, "pedal_accel": +1, "wheel_axle": -1},
    "yaw_rate": {"wheel_front_lr": -1, "wheel_rear_lr": -1, "steer_yaw": +1, "wheel_axle": "p"},
}
CULPRIT_SIGNALS = tuple(SIGNATURE)
TIE_MARGIN = 0.05
STEP = {
    "whl_spd_fl": 1.0, "whl_spd_fr": 1.0, "whl_spd_rl": 1.0, "whl_spd_rr": 1.0, "eng_rpm": 50.0, "gear": 1.0,
    "throttle_pct": 5.0, "brake_press": 2.0, "steer_angle": 5.0, "accel_x": 0.2, "yaw_rate": 1.0,
}


def signature_vector(signal: str) -> tuple[np.ndarray, np.ndarray]:
    """(signed vector, participation mask) over CHECKS from the qualitative signature."""
    sig = SIGNATURE[signal]
    vec = np.array([float(sig[c]) if isinstance(sig.get(c), int) else 0.0 for c in CHECKS])
    part = np.array([c in sig for c in CHECKS])
    return vec, part


def static_residuals(x: dict[str, float], p: VehicleParams) -> np.ndarray:
    """Steady-state versions of the 7 checks (no filters; a constant offset has no derivative effect)."""
    fl, fr, rl, rr = (x[f"whl_spd_{w}"] / 3.6 for w in ("fl", "fr", "rl", "rr"))
    yaw = np.radians(x["yaw_rate"])
    v_ref, v_d = 0.5 * (rl + rr), 0.5 * (fl + fr)
    L, tf, tr = p.wheelbase_m, p.track_front_m, p.track_rear_m
    r1 = (fr - fl) - (np.hypot(v_ref + yaw * tf / 2, L * yaw) - np.hypot(v_ref - yaw * tf / 2, L * yaw))
    r2 = (rr - rl) - yaw * tr
    fx = p.mass_kg * x["accel_x"] + float(resistance_force(v_ref, p))
    fzf = p.front_weight_fraction * p.mass_kg * G
    fzr = (1 - p.front_weight_fraction) * p.mass_kg * G
    if fx > 0:
        s_f, s_r = fx / (p.long_slip_stiffness * fzf), 0.0
    else:
        s_f = p.brake_front_fraction * fx / (p.long_slip_stiffness * fzf)
        s_r = (1 - p.brake_front_fraction) * fx / (p.long_slip_stiffness * fzr)
    r3 = v_d - np.hypot(v_ref / (1 + s_r), L * yaw) * (1 + s_f)
    g = int(np.clip(round(x["gear"]), 0, 5))
    if g > 0:
        n_pred = v_d * float(gear_ratio(p, g)) / (p.tyre_radius_m * 2 * np.pi / 60)
        r4 = (x["eng_rpm"] - n_pred) / max(n_pred, 1000.0)
    else:
        r4 = 0.0
    r5 = x["accel_x"]  # speed_accel: an accelerometer offset shifts it 1:1; constant wheel offsets do not
    delta = np.radians(x["steer_angle"]) / p.steering_ratio
    r6 = yaw - v_ref * delta / (L + p.understeer_gradient * v_ref**2 / G)
    a_pred = float(predicted_accel(x["throttle_pct"], x["brake_press"], g, x["eng_rpm"], v_ref, p,
                                   engaged=g > 0 and x.get("clutch_sw", 0) < 0.5))
    r7 = x["accel_x"] - a_pred
    return np.array([r1, r2, r3, r4, r5, r6, r7], dtype=float)


def jacobian(context: dict[str, float], sigma: np.ndarray, p: VehicleParams) -> np.ndarray:
    """(n_signals, n_checks) sensitivities in z-units per unit signal change at the operating point."""
    base = static_residuals(context, p)
    J = np.zeros((len(CULPRIT_SIGNALS), len(CHECKS)))
    for i, s in enumerate(CULPRIT_SIGNALS):
        xp = dict(context)
        xp[s] = context[s] + STEP[s]
        if s == "gear" and context["gear"] >= 5:
            xp[s] = context[s] - 1
        J[i] = (static_residuals(xp, p) - base) / STEP[s] / sigma
    return J


@dataclass
class Suspects:
    ranking: list[tuple[str, float]]
    suspect_set: list[str]

    @property
    def top(self) -> str | None:
        return self.ranking[0][0] if self.ranking and self.ranking[0][1] > 0 else None


def _cos(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    return float(abs(a @ b) / (na * nb)) if na > 0 and nb > 0 else 0.0


def rank_culprits(pattern: np.ndarray, available: np.ndarray, J: np.ndarray | None = None,
                  rms: np.ndarray | None = None, exclude: tuple[str, ...] = (),
                  signal_activity: dict[str, float] | None = None) -> Suspects:
    """Rank signals by how well their (Jacobian) signature explains the residual pattern.

    pattern: median z per check over the event; rms: optional RMS z per check (captures noisy faults whose median
    is ~0); available: bool per check. Without J the qualitative signature is used.
    """
    p = np.where(available, np.nan_to_num(pattern), 0.0)
    q = np.where(available, np.nan_to_num(rms), 0.0) if rms is not None else None
    scores = []
    tie_keys: dict[str, tuple[float, float]] = {}
    for i, s in enumerate(CULPRIT_SIGNALS):
        if s in exclude:
            continue
        vec = J[i] if J is not None else signature_vector(s)[0]
        v = np.where(available, vec, 0.0)
        if not np.any(v):
            _, part = signature_vector(s)
            loud = np.abs(p) >= 3.0
            sc = 0.5 * float(np.mean(loud[part & available])) if (part & available).any() and loud.any() else 0.0
            scores.append((s, sc * (1 - float(np.mean(loud & ~part)))))
            continue
        signed = _cos(p, v)
        sc = max(signed, 0.95 * _cos(q, np.abs(v))) if q is not None else signed
        tie_keys[s] = (signed, (signal_activity or {}).get(s, 0.0))
        scores.append((s, sc))
    # primary: physics fit; ties (within TIE_MARGIN) broken by the signed fit, then by the signal's own activity
    # change (variance of its first difference vs before the event), which separates e.g. noisy FL from FR
    scores.sort(key=lambda x: -x[1])
    if not scores or scores[0][1] <= 0:
        return Suspects(scores, [])
    top = scores[0][1]
    margin = TIE_MARGIN * top  # relative: when every match is weak, tiny score gaps must not create huge ties
    tied = [x for x in scores if x[1] >= top - margin]
    rest = [x for x in scores if x[1] < top - margin]
    tied.sort(key=lambda x: (-round(tie_keys.get(x[0], (0, 0))[0], 2), -tie_keys.get(x[0], (0, 0))[1]))
    ranking = tied + rest
    return Suspects(ranking, [s for s, _ in tied])


def event_pattern(z: np.ndarray, i_on: int, i_off: int, min_avail: float = 0.5):
    """(median z, RMS z, availability) per check over [i_on, i_off]."""
    seg = z[i_on : i_off + 1]
    avail = np.mean(~np.isnan(seg), axis=0) >= min_avail
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        med = np.nanmedian(seg, axis=0)
        rms = np.sqrt(np.nanmean(seg**2, axis=0))
    return np.where(avail, med, np.nan), np.where(avail, rms, np.nan), avail


def context_at(grid, i: int, lookback: int = 200) -> dict[str, float]:
    """Operating point: median of the decoded signals just before index i (pre-event, if possible)."""
    j0, j1 = max(0, i - lookback), max(1, i)
    seg = grid.iloc[j0:j1]
    ctx = {}
    for s in (*CULPRIT_SIGNALS, "clutch_sw"):
        val = seg[s].median() if s in seg and seg[s].notna().any() else 0.0
        ctx[s] = float(val)
    return ctx


def signal_activity(grid, i_on: int, i_off: int, lookback: int = 1000) -> dict[str, float]:
    """|log10 ratio| of first-difference variance in the event vs before it, per culprit signal."""
    out = {}
    for s in CULPRIT_SIGNALS:
        if s not in grid:
            continue
        x = grid[s].to_numpy(dtype=float)
        ev = np.diff(x[i_on : i_off + 1])
        pre = np.diff(x[max(0, i_on - lookback) : max(1, i_on - 50)])
        if ev.size < 5 or pre.size < 5 or np.isnan(ev).all() or np.isnan(pre).all():
            out[s] = 0.0
            continue
        out[s] = float(abs(np.log10((np.nanvar(ev) + 1e-9) / (np.nanvar(pre) + 1e-9))))
    return out
