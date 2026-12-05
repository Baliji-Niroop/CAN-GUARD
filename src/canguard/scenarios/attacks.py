"""Attack injectors as FrameOps on the simulated frame plan (docs/design/05 §2-3, D-015).

SYNTHETIC ONLY: these functions manipulate rows of an in-memory frame plan produced by our own simulator, for the
python-can *virtual* bus or offline parquet files. They contain no real-vehicle identifiers and no transmission
code for physical interfaces (see docs/design/08).

A1: extra frames beside the genuine sender (stale counter and/or invalid CRC, doubled rate).
A2: genuine content replaced with valid counter/CRC/period (compromised sender or rewriting gateway).
A3: coherent multi-signal fake trajectory (WheelSpeeds + EngineData.eng_rpm + Dynamics), pedals/steering genuine.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from canguard.can_layer.frames import FrameOp
from canguard.can_layer.messages import load_can_config
from canguard.simulator.vehicle import (
    G,
    gear_ratio,
    predicted_accel,
    resistance_force,
)
from canguard.utils.config import VehicleParams


def _window(plan: pd.DataFrame, scen: dict) -> np.ndarray:
    t = plan["t_send"].to_numpy()
    return (t >= scen["start"]) & (t < scen["end"])


def _spoof_values(fam: str, prm: dict, genuine: np.ndarray, t: np.ndarray, start: float, end: float,
                  lookup) -> np.ndarray:
    if fam == "fixed_value":
        return np.full_like(genuine, prm["value"])
    if fam in ("constant_offset", "step"):
        return genuine + prm["offset"]
    if fam == "ramp":
        frac = np.clip((t - start) / max(end - start, 1e-6), 0, 1)
        return genuine + prm["offset"] * frac
    if fam == "replay":
        return lookup(t - prm["lag_s"])
    raise ValueError(fam)


def value_attack_op(scen: dict, meas: pd.DataFrame, dt: float = 0.01) -> FrameOp:
    """fixed_value / constant_offset / ramp / step / replay at level A1 or A2 on one or more target signals."""
    fam, lvl, prm = scen["family"], scen["attacker_level"], scen["params"]
    targets = list(scen["targets"])
    msg_name = load_can_config().message_of_signal(targets[0]).name
    nmax = len(meas) - 1

    def op(msg, plan, rng):
        if msg.name != msg_name:
            return plan
        w = _window(plan, scen)
        if not w.any():
            return plan
        plan = plan.copy()
        t = plan["t_send"].to_numpy()[w]
        new_vals = {}
        for s in (x.name for x in msg.signals):
            col = meas[s].to_numpy()

            def lookup(tt, col=col):
                return col[np.clip((tt / dt).astype(int), 0, nmax)]

            if s in targets or fam == "replay":
                new_vals[s] = _spoof_values(fam, prm, plan.loc[w, s].to_numpy(), t, scen["start"], scen["end"],
                                            lookup)
        if lvl == "A2":
            for s, v in new_vals.items():
                plan.loc[w, s] = v
            return plan
        # A1: inject extra frames between the genuine ones
        inj = plan.loc[w].copy()
        for s, v in new_vals.items():
            inj[s] = v
        inj["t_send"] = inj["t_send"] + rng.uniform(0.2, 0.8, len(inj)) * msg.period_s
        inj["injected"] = True
        inj["keep"] = True
        bad = rng.random(len(inj)) < prm.get("bad_crc_prob", 0.7)
        inj["crc_override"] = np.where(bad, rng.integers(0, 256, len(inj)), -1)
        if fam == "replay":  # recorded frames carry their old counters
            inj["counter"] = ((inj["counter"].to_numpy() - int(round(prm["lag_s"] / msg.period_s))) % 16)
        else:  # attacker does not know the counter: random / stale
            inj["counter"] = rng.integers(0, 16, len(inj))
        return pd.concat([plan, inj], ignore_index=True)

    return op


def flooding_op(scen: dict) -> FrameOp:
    msg_name = scen["params"]["message"]
    mult = scen["params"]["rate_multiplier"]

    def op(msg, plan, rng):
        if msg.name != msg_name:
            return plan
        w = _window(plan, scen)
        if not w.any():
            return plan
        n_extra = int((scen["end"] - scen["start"]) / msg.period_s * (mult - 1))
        t_new = np.sort(rng.uniform(scen["start"], scen["end"], n_extra))
        src = plan.loc[w]
        j = np.clip(np.searchsorted(src["t_send"].to_numpy(), t_new) - 1, 0, len(src) - 1)
        inj = src.iloc[j].copy()
        inj["t_send"] = t_new
        inj["injected"] = True
        inj["keep"] = True
        inj["counter"] = rng.integers(0, 16, len(inj))
        inj["crc_override"] = np.where(rng.random(len(inj)) < 0.7, rng.integers(0, 256, len(inj)), -1)
        return pd.concat([plan, inj], ignore_index=True)

    return op


def suspension_op(scen: dict) -> FrameOp:
    msg_name = scen["params"]["message"]

    def op(msg, plan, rng):
        if msg.name != msg_name:
            return plan
        plan = plan.copy()
        plan.loc[_window(plan, scen), "keep"] = False
        return plan

    return op


def coordinated_trajectory(scen: dict, meas: pd.DataFrame, p: VehicleParams, rng: np.random.Generator,
                           dt: float = 0.01) -> pd.DataFrame:
    """A3 fake signals on the 100 Hz grid inside the window, consistent with the attacker's fake speed profile.

    Ramp to v0+dv at the fake acceleration, hold, then ramp back to the genuine speed so the attack ends smoothly.
    Yaw is derived from the GENUINE steering and the fake speed (keeps steer_yaw consistent).
    """
    t = meas["t"].to_numpy()
    w = (t >= scen["start"]) & (t < scen["end"])
    idx = np.flatnonzero(w)
    prm = scen["params"]
    v_gen = 0.5 * (meas["whl_spd_rl"].to_numpy() + meas["whl_spd_rr"].to_numpy()) / 3.6
    v0 = v_gen[idx[0]]
    v_tgt = max(0.0, v0 + prm["fake_speed_change_kph"] / 3.6)
    a = prm["fake_accel_mps2"]
    n = idx.size
    v = np.empty(n)
    cur = v0
    n_back = int(0.3 * n)
    for k in range(n):
        goal = v_tgt if k < n - n_back else v_gen[idx[k]]
        step = np.clip(goal - cur, -a * dt, a * dt)
        cur = max(0.0, cur + step)
        v[k] = cur
    steer = np.radians(meas["steer_angle"].to_numpy()[idx]) / p.steering_ratio
    yss = v * steer / (p.wheelbase_m + p.understeer_gradient * v**2 / G)
    alpha = 1 - np.exp(-dt / p.yaw_time_constant_s)
    yaw = np.empty(n)
    y = np.radians(meas["yaw_rate"].to_numpy()[idx[0]])
    for k in range(n):
        y += (yss[k] - y) * alpha
        yaw[k] = y
    tf, tr, L = p.track_front_m, p.track_rear_m, p.wheelbase_m
    rl, rr = v - yaw * tr / 2, v + yaw * tr / 2
    fl, fr = np.hypot(v - yaw * tf / 2, L * yaw), np.hypot(v + yaw * tf / 2, L * yaw)
    acc = np.gradient(v, dt)
    full = bool(prm.get("full_stealth", False))
    if full:
        # "A3+" (stealth analysis only): the attacker also models tyre slip and spoofs the pedals so that the
        # nominal force model agrees with the fake acceleration. Only steering stays genuine.
        fx = p.mass_kg * acc + resistance_force(v, p)
        fzf = p.front_weight_fraction * p.mass_kg * G
        fzr = (1 - p.front_weight_fraction) * p.mass_kg * G
        s_f = np.where(fx > 0, fx / (p.long_slip_stiffness * fzf),
                       p.brake_front_fraction * fx / (p.long_slip_stiffness * fzf))
        s_r = np.where(fx > 0, 0.0, (1 - p.brake_front_fraction) * fx / (p.long_slip_stiffness * fzr))
        fl, fr = fl * (1 + s_f), fr * (1 + s_f)
        rl, rr = rl * (1 + s_r), rr * (1 + s_r)
    gear = meas["gear"].to_numpy()[idx].astype(int)
    clutch = meas["clutch_sw"].to_numpy()[idx]
    rpm_gen = meas["eng_rpm"].to_numpy()[idx]
    ratio = np.nan_to_num(gear_ratio(p, gear), nan=0.0)
    rpm_fake = 0.5 * (fl + fr) * ratio / (p.tyre_radius_m * 2 * np.pi / 60)
    rpm = np.where((gear > 0) & (clutch < 0.5), np.maximum(rpm_fake, p.idle_rpm * 0.9), rpm_gen)
    nz = lambda s: rng.normal(0, s, n)  # noqa: E731 - attacker mimics sensor noise
    extra = {}
    if full:
        # exact inverse of the detector's nominal pedal model (worst case: the attacker knows the detector)
        engaged = (gear > 0) & (clutch < 0.5)
        rpm_t = np.maximum(rpm, p.idle_rpm)
        a0 = predicted_accel(np.zeros(n), np.zeros(n), gear, rpm_t, v, p, engaged=engaged)
        lo_t, hi_t = np.zeros(n), np.full(n, 100.0)
        for _ in range(30):
            mid = 0.5 * (lo_t + hi_t)
            up = predicted_accel(mid, np.zeros(n), gear, rpm_t, v, p, engaged=engaged) < acc
            lo_t, hi_t = np.where(up, mid, lo_t), np.where(up, hi_t, mid)
        thr = np.where(acc >= a0, 0.5 * (lo_t + hi_t), 0.0)
        brk = np.where(acc < a0, (a0 - acc) / p.brake_gain, 0.0)
        extra = {"throttle_pct": np.clip(thr + nz(0.2), 0, 100), "brake_press": np.clip(brk + nz(0.2), 0, None)}
    return pd.DataFrame({
        **extra,
        "t": t[idx],
        "whl_spd_fl": np.maximum(fl * 3.6 + nz(0.1), 0), "whl_spd_fr": np.maximum(fr * 3.6 + nz(0.1), 0),
        "whl_spd_rl": np.maximum(rl * 3.6 + nz(0.1), 0), "whl_spd_rr": np.maximum(rr * 3.6 + nz(0.1), 0),
        "eng_rpm": rpm + nz(10.0), "accel_x": acc + nz(0.03), "yaw_rate": np.degrees(yaw) + nz(0.05),
    })


def coordinated_op(scen: dict, fake: pd.DataFrame, dt: float = 0.01) -> FrameOp:
    cols = tuple(c for c in fake.columns if c != "t")
    ft = fake["t"].to_numpy()

    def op(msg, plan, rng):
        names = [s.name for s in msg.signals if s.name in cols]
        if not names:
            return plan
        w = _window(plan, scen)
        if not w.any():
            return plan
        plan = plan.copy()
        j = np.clip(np.searchsorted(ft, plan.loc[w, "t_send"].to_numpy()) - 1, 0, len(ft) - 1)
        for s in names:
            plan.loc[w, s] = fake[s].to_numpy()[j]
        return plan

    return op


def sample_attack_params(fam: str, level: str, targets: list[str], scen_cfg: dict, rng: np.random.Generator,
                         duration: float) -> dict:
    f = scen_cfg["attack"]["families"][fam]
    sgn = float(rng.choice([-1, 1]))
    prm: dict = {"bad_crc_prob": scen_cfg["attack"]["a1_bad_crc_prob"]} if level == "A1" else {}
    if fam == "fixed_value":
        lo, hi = scen_cfg["signals"][targets[0]]["fixed"]
        prm["value"] = 0.0 if rng.random() < f["exact_zero_prob"] else float(rng.uniform(lo, hi))
    elif fam in ("constant_offset", "ramp", "step"):
        prm["offset"] = sgn * float(rng.uniform(*f["magnitude_x_scale"])) * scen_cfg["signals"][targets[0]]["scale"]
    elif fam == "replay":
        prm["lag_s"] = float(rng.uniform(f["min_lag_s"], max(f["min_lag_s"] + 1, duration)))
    elif fam == "flooding":
        prm["rate_multiplier"] = float(rng.uniform(*f["rate_multiplier"]))
    elif fam == "coordinated":
        prm["fake_speed_change_kph"] = float(rng.uniform(*f["fake_speed_change_kph"]))
        prm["fake_accel_mps2"] = float(rng.uniform(*f["fake_accel_mps2"]))
    return prm
