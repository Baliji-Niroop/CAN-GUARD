"""Time-domain vehicle + driver simulation at 100 Hz (docs/04).

Produces ground truth and measured (sensor-model) signals for the 12 canonical signals. Benign disturbances
(tyre radius, payload, ABS, clutch slip, speed bumps, low-mu spin) are part of the simulated world.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field

import numpy as np
import pandas as pd
from scipy.signal import butter, lfilter

from canguard.simulator.cycles import Cycle, generate_cycle
from canguard.simulator.vehicle import G
from canguard.utils.config import VehicleConfig, load_vehicle_config

SIGNALS = (
    "whl_spd_fl", "whl_spd_fr", "whl_spd_rl", "whl_spd_rr", "eng_rpm", "gear", "clutch_sw",
    "throttle_pct", "brake_press", "steer_angle", "accel_x", "yaw_rate",
)
ANALOG_SIGNALS = tuple(s for s in SIGNALS if s not in ("gear", "clutch_sw"))


@dataclass
class BenignSpec:
    """World-side disturbances. Times in seconds. Defaults = none."""

    tyre_radius_factor: float = 1.0
    tyre_change_t: float = 0.0
    payload_kg: float = 0.0
    abs_events: list[float] = field(default_factory=list)
    low_mu_events: list[tuple[float, float]] = field(default_factory=list)  # (start, duration)
    speed_bumps: list[float] = field(default_factory=list)
    harsh_clutch: bool = False


@dataclass
class SimRun:
    cycle: str
    seed: int
    dt: float
    t: np.ndarray
    truth: pd.DataFrame
    meas: pd.DataFrame
    benign: BenignSpec
    windows: dict = field(default_factory=dict)  # benign activity windows actually realised

    def meta(self) -> dict:
        return {"cycle": self.cycle, "seed": self.seed, "dt": self.dt, "benign": asdict(self.benign)}


# ---------- scalar helpers (inlined for loop speed) ----------
def _tmax(rpm: float, peak: float, red: float) -> float:
    if rpm <= 1000:
        f = 0.55 + 0.07 * max(rpm, 0) / 1000
    elif rpm <= 2500:
        f = 0.62 + 0.38 * (rpm - 1000) / 1500
    elif rpm <= 4500:
        f = 1.0
    else:
        f = 1.0 - 0.16 * min(rpm - 4500, red - 4500) / (red - 4500)
    return peak * f


def simulate(
    cycle: Cycle | str,
    seed: int,
    cfg: VehicleConfig | None = None,
    duration_s: float = 240.0,
    benign: BenignSpec | None = None,
) -> SimRun:
    cfg = cfg or load_vehicle_config()
    p, d = cfg.vehicle, cfg.driver
    dt = cfg.sim.dt
    if isinstance(cycle, str):
        cycle = generate_cycle(cycle, duration_s, seed, dt)
    benign = benign or BenignSpec()
    rng = np.random.default_rng(seed + 7_000_003)
    n = len(cycle.t)
    t_arr = cycle.t

    # --- target speed with speed-bump slow-downs ---
    vt_arr = cycle.v_target.copy()
    for tb in benign.speed_bumps:
        m = (t_arr > tb - 5.0) & (t_arr < tb + 0.8)
        vt_arr[m] = np.minimum(vt_arr[m], 12 / 3.6)
    k = int(1.0 / dt)
    vt_arr = np.convolve(np.pad(vt_arr, (k // 2, k - k // 2 - 1), mode="edge"), np.ones(k) / k, mode="valid")
    at_arr = np.gradient(vt_arr, dt)

    ratios = [0.0] + [g * p.final_drive for g in p.gear_ratios]
    r_nom = p.tyre_radius_m
    mass = p.mass_kg + benign.payload_kg
    eta, kb = p.driveline_efficiency, p.brake_gain
    n_up = d.upshift_rpm.get(cycle.kind, 2500.0)
    to_rpm = 60.0 / (2 * math.pi)
    fzf = p.front_weight_fraction * mass * G
    fzr = (1 - p.front_weight_fraction) * mass * G
    cx = p.long_slip_stiffness
    yaw_alpha = 1.0 - math.exp(-dt / p.yaw_time_constant_s)

    out = {k_: np.zeros(n) for k_ in (
        "v", "a", "yaw", "delta", "rpm", "gear", "clutch", "throttle", "brake",
        "w_fl", "w_fr", "w_rl", "w_rr", "abs_active", "low_mu", "bump_ax", "mode",
    )}

    # --- state ---
    v = 0.0
    yaw = 0.0
    delta = 0.0
    heading = 0.0
    rpm = p.idle_rpm
    gear = 0
    gear_rep = 0
    clutch = 0
    mode = "stop"
    mode_t = 0.0
    shift_from = shift_to = 0
    shift_dur = 0.6
    last_shift = -10.0
    rpm_off = 0.0
    n_slip = 1500.0
    thr = 0.0
    brk = 0.0
    integ = 0.0
    stop_time = 0.0
    yaw_noise = 0.0
    slip_noise = np.zeros(4)
    ev_idx = 0
    ev = None
    ev_t0 = 0.0
    ev_h0 = 0.0
    abs_queue = sorted(benign.abs_events)
    abs_until = -1.0
    abs_p = 0.0
    abs_phase = rng.uniform(0, 2 * np.pi, 4)
    abs_f = 7.0
    windows = {"abs": [], "low_mu": [], "bump": [], "clutch_slip": []}

    for i in range(n):
        t = t_arr[i]
        r_true = r_nom * (benign.tyre_radius_factor if t >= benign.tyre_change_t else 1.0)
        vt = vt_arr[i]
        mu = p.friction_mu
        low_mu = any(s <= t < s + du for s, du in benign.low_mu_events)
        if low_mu:
            mu = 0.3

        # ---------- driver longitudinal demand ----------
        e = vt - v
        if not (thr >= 99.0 and e > 0):  # conditional integration (anti-windup)
            integ = min(max(integ + e * dt, -1.5), 1.5)
        if vt < 0.05 and v < 0.3:
            integ = 0.0
        u = at_arr[i] + d.kp * e + d.ki * integ

        # ---------- ABS events ----------
        if abs_queue and t >= abs_queue[0]:
            t0 = abs_queue.pop(0)
            if v > 8.0:
                abs_until = t + rng.uniform(1.0, 2.5)
                abs_p = rng.uniform(90, 120)
                abs_f = rng.uniform(5, 9)
                windows["abs"].append([float(t0), float(abs_until)])
        abs_active = t < abs_until and v > 1.0

        # ---------- gear / clutch state machine ----------
        mode_t += dt
        v_front = v  # updated below via kinematics; good approximation for decisions
        n_pred_cur = v_front * ratios[gear] / r_true * to_rpm if gear > 0 else 0.0
        if mode == "stop":
            gear, gear_rep, clutch = 0, 0, 0
            if vt > 0.3:
                mode, mode_t = "select", 0.0
        elif mode == "select":
            clutch = 1
            gear_rep = 0 if mode_t < 0.25 else 1
            if mode_t >= 0.5:
                gear, gear_rep, clutch = 1, 1, 0
                lo, hi = d.launch_slip_rpm
                n_slip = rng.uniform(lo, hi) + (rng.uniform(800, 1300) if benign.harsh_clutch else 0.0)
                mode, mode_t = "slip", 0.0
                if benign.harsh_clutch:
                    windows["clutch_slip"].append([float(t), float(t)])
        elif mode == "slip":
            clutch = 0
            n_pred1 = v_front * ratios[1] / r_true * to_rpm
            if n_pred1 >= rpm - 30 and v > 1.0:
                mode, mode_t = "engaged", 0.0
                if benign.harsh_clutch and windows["clutch_slip"]:
                    windows["clutch_slip"][-1][1] = float(t)
            elif vt < 0.05 and v < d.clutch_in_below_mps:
                mode, mode_t = "coast", 0.0
        elif mode == "engaged":
            clutch = 0
            can_shift = t - last_shift > d.min_shift_interval_s
            if gear >= 2 and n_pred_cur < p.idle_rpm * 1.05 and vt < 3.0:
                mode, mode_t = "coast", 0.0  # avoid lugging below idle: clutch in
            elif (n_pred_cur > n_up and (u > -0.2 or n_pred_cur > n_up + 1500) and gear < 5 and can_shift)                     or n_pred_cur > p.redline_rpm - 200:
                if gear < 5:
                    shift_from, shift_to = gear, gear + 1
                    mode, mode_t = "shift", 0.0
            elif gear > 1 and n_pred_cur < d.downshift_rpm and can_shift:
                if gear == 2 and vt < 3.0:
                    mode, mode_t = "coast", 0.0
                else:
                    shift_from, shift_to = gear, gear - 1
                    mode, mode_t = "shift", 0.0
            elif gear == 1 and n_pred_cur < p.idle_rpm + 50:
                if vt > 0.3:
                    mode, mode_t = "slip", 0.0
                    n_slip = p.idle_rpm + 250
                else:
                    mode, mode_t = "coast", 0.0
            if mode == "shift":
                clutch = 1
                gear_rep = shift_from
                lo, hi = d.shift_duration_s
                shift_dur = rng.uniform(lo, hi) * (2.2 if benign.harsh_clutch else 1.0)
                last_shift = t
        elif mode == "shift":
            clutch = 1
            frac = mode_t / shift_dur
            gear_rep = shift_from if frac < 0.25 else (0 if frac < 0.75 else shift_to)
            if mode_t >= shift_dur:
                gear, gear_rep, clutch = shift_to, shift_to, 0
                mode, mode_t = "engaged", 0.0
                n_new = v_front * ratios[gear] / r_true * to_rpm
                rpm_off = max(rpm - n_new, 0.0) * 0.3 + (rng.uniform(400, 900) if benign.harsh_clutch else 0.0)
                if benign.harsh_clutch:
                    windows["clutch_slip"].append([float(t), float(t + 2.0)])
        elif mode == "coast":
            clutch = 1
            gear_rep = gear
            if v < 0.05:
                stop_time += dt
                if stop_time >= d.neutral_after_stop_s:
                    mode, mode_t, stop_time = "stop", 0.0, 0.0
                    gear = gear_rep = clutch = 0
            else:
                stop_time = 0.0
            if mode == "coast" and vt > 0.3:
                if v < 2.0:
                    gear, gear_rep, clutch = 1, 1, 0
                    n_slip = rng.uniform(*d.launch_slip_rpm)
                    mode, mode_t = "slip", 0.0
                else:
                    g = 1
                    for gg in range(1, 6):
                        if v * ratios[gg] / r_true * to_rpm >= d.downshift_rpm + 100:
                            g = gg
                    gear, gear_rep, clutch = g, g, 0
                    mode, mode_t = "engaged", 0.0
                    rpm_off = max(rpm - v * ratios[g] / r_true * to_rpm, 0.0) * 0.3
        if mode in ("engaged", "slip"):
            gear_rep = gear
            clutch = 0
        if mode in ("engaged", "slip") and mode_t == 0.0 and clutch == 1:
            pass
        elif mode == "engaged" and v < d.clutch_in_below_mps and vt < 0.5 and u < 0:
            mode, mode_t = "coast", 0.0
            clutch = 1

        driving = mode in ("engaged", "slip")
        ratio = ratios[gear] if gear > 0 else 0.0

        # ---------- pedals ----------
        if abs_active:
            thr_cmd, brk_cmd = 0.0, abs_p
        elif not driving:
            thr_cmd = 0.0
            f_res = 0.5 * p.air_density * p.drag_area_m2 * v * v + p.rolling_resistance * mass * G * (v > 0.01)
            a_coast = -f_res / mass
            brk_cmd = max(0.0, (a_coast - u) / kb) if u < a_coast - 0.05 else 0.0
            if v < 0.05 and vt < 0.05:
                brk_cmd = max(brk_cmd, 12.0)
        else:
            f_res = 0.5 * p.air_density * p.drag_area_m2 * v * v + p.rolling_resistance * mass * G * (v > 0.01)
            rpm_for_t = max(rpm, p.idle_rpm)
            drag_f = (6.0 + 0.004 * rpm_for_t) * eta * ratio / r_true if mode == "engaged" else 0.0
            a_coast = -(f_res + drag_f) / mass
            if u >= a_coast:
                t_req = (mass * u + f_res) * r_true / (eta * ratio) + (6.0 + 0.004 * rpm_for_t)
                thr_cmd = min(max(100.0 * t_req / _tmax(rpm_for_t, p.peak_torque_nm, p.redline_rpm), 0.0), 100.0)
                brk_cmd = 0.0
            else:
                thr_cmd = 0.0
                brk_cmd = max(0.0, (a_coast - u) / kb) if u < a_coast - 0.05 else 0.0
            if low_mu:
                thr_cmd = max(thr_cmd, 35.0)
        dthr = d.throttle_rate_pct_s * dt
        dbrk = d.brake_rate_bar_s * dt * (4.0 if abs_active else 1.0)
        thr += min(max(thr_cmd - thr, -dthr), dthr)
        brk += min(max(brk_cmd - brk, -dbrk), dbrk)
        thr = min(max(thr, 0.0), 100.0)
        brk = max(brk, 0.0)

        # ---------- engine speed ----------
        if mode == "engaged":
            rpm_off *= math.exp(-dt / (0.8 if benign.harsh_clutch else 0.15))
        elif mode == "slip":
            target = p.idle_rpm + (n_slip - p.idle_rpm) * min(1.0, thr / 30.0)
            rpm += (max(target, p.idle_rpm + 100) - rpm) * dt / 0.3
        elif mode == "shift":
            target = v * ratios[shift_to] / r_true * to_rpm
            rpm += (max(target, p.idle_rpm) - rpm) * dt / max(shift_dur / 3, 0.05)
        else:
            rpm += (p.idle_rpm - rpm) * dt / 0.6

        # ---------- longitudinal force balance ----------
        rpm_t = max(rpm, p.idle_rpm)
        if driving:
            t_e = thr / 100.0 * _tmax(rpm_t, p.peak_torque_nm, p.redline_rpm)
            if mode == "engaged":  # closed-throttle drag fades out between 0 and 5 % throttle
                t_e -= (6.0 + 0.004 * rpm_t) * max(0.0, 1.0 - thr / 5.0)
            f_tr = eta * t_e * ratio / r_true
        else:
            f_tr = 0.0
        f_tr_lim = mu * fzf
        f_tr = min(max(f_tr, -f_tr_lim), f_tr_lim)
        f_br = mass * kb * brk
        if abs_active:
            f_br = min(f_br, 0.85 * mu * mass * G)
        f_res = 0.5 * p.air_density * p.drag_area_m2 * v * v + p.rolling_resistance * mass * G * (v > 0.01)
        if v <= 0.01:
            # static: brakes / rolling hold the car unless traction exceeds them
            net = f_tr - f_br - p.rolling_resistance * mass * G
            a = max(net, 0.0) / mass
        else:
            a = (f_tr - f_br - f_res) / mass
        a = min(max(a, -mu * G), mu * G)
        v = max(v + a * dt, 0.0)
        if v == 0.0:
            a = 0.0 if a < 0 else a

        # ---------- lateral: path events -> desired yaw -> steering -> yaw ----------
        while ev is None and ev_idx < len(cycle.events) and cycle.events[ev_idx].t_start <= t:
            ev = cycle.events[ev_idx]
            ev_idx += 1
            ev_t0, ev_h0 = t, heading
        yaw_noise += (-yaw_noise / 2.0) * dt + 0.003 * math.sqrt(dt) * rng.standard_normal()
        yaw_d = yaw_noise
        if ev is not None:
            if ev.kind in ("turn", "roundabout"):
                ang, rad = ev.params["angle_rad"], ev.params["radius_m"]
                if abs(heading - ev_h0) < abs(ang) and t - ev_t0 < 40:
                    yaw_d += math.copysign(max(v, 1.0) / rad, ang)
                else:
                    ev = None
            else:
                tau = t - ev_t0
                T = ev.params["duration_s"]
                if tau < T:
                    ay = 2 * math.pi * ev.params["offset_m"] / T**2 * math.sin(2 * math.pi * tau / T)
                    yaw_d += ay / max(v, 3.0)
                else:
                    ev = None
        ay_max = p.max_lateral_g * G
        if v > 0.5:
            yaw_d = min(max(yaw_d, -ay_max / v), ay_max / v)
        vv = max(v, 0.5)
        delta_cmd = yaw_d * (p.wheelbase_m + p.understeer_gradient * vv * vv / G) / vv
        delta_cmd = min(max(delta_cmd, -p.max_road_wheel_angle_rad), p.max_road_wheel_angle_rad)
        ddel = math.radians(d.steer_rate_deg_s) / p.steering_ratio * dt
        delta += min(max(delta_cmd - delta, -ddel), ddel)
        yaw_ss = v * delta / (p.wheelbase_m + p.understeer_gradient * v * v / G)
        yaw += (yaw_ss - yaw) * yaw_alpha  # exact discretisation of the first-order lag
        heading += yaw * dt

        # ---------- wheel speeds (ground speed of wheel periphery) ----------
        rl = v - yaw * p.track_rear_m / 2
        rr = v + yaw * p.track_rear_m / 2
        lat = p.wheelbase_m * yaw
        fl = math.hypot(v - yaw * p.track_front_m / 2, lat)
        fr = math.hypot(v + yaw * p.track_front_m / 2, lat)
        bf = p.brake_front_fraction
        s_f = (f_tr - f_br * bf) / (cx * fzf) if v > 0.5 else 0.0
        s_r = -(f_br * (1 - bf)) / (cx * fzr) if v > 0.5 else 0.0
        slip_noise += -slip_noise / 1.0 * dt + 0.0007 * math.sqrt(dt) * rng.standard_normal(4)
        s = np.array([s_f, s_f, s_r, s_r]) + slip_noise
        if low_mu and v > 0.5 and thr > 20:
            spin = 0.10 + 0.2 * min(1.0, (thr - 20) / 40)
            s[0] += spin
            s[1] += spin * rng.uniform(0.8, 1.0)
        if abs_active:
            osc = 0.5 + 0.5 * np.sin(2 * np.pi * abs_f * (t - abs_until) + abs_phase)
            s -= 0.04 + 0.18 * osc
        wfl, wfr, wrl, wrr = fl * (1 + s[0]), fr * (1 + s[1]), rl * (1 + s[2]), rr * (1 + s[3])
        if mode == "engaged":
            omega_f = 0.5 * (wfl + wfr) / r_true
            rpm = max(omega_f * ratio * to_rpm + rpm_off, p.idle_rpm * 0.9)

        out["v"][i], out["a"][i], out["yaw"][i], out["delta"][i] = v, a, yaw, delta
        out["rpm"][i], out["gear"][i], out["clutch"][i] = rpm, gear_rep, clutch
        out["throttle"][i], out["brake"][i] = thr, brk
        # wheel-speed sensors count rotation; the ECU converts with the NOMINAL radius
        scale = r_nom / r_true
        out["w_fl"][i], out["w_fr"][i] = wfl * scale, wfr * scale
        out["w_rl"][i], out["w_rr"][i] = wrl * scale, wrr * scale
        out["abs_active"][i], out["low_mu"][i] = abs_active, low_mu
        out["mode"][i] = {"stop": 0, "select": 1, "slip": 2, "engaged": 3, "shift": 4, "coast": 5}[mode]

    # ---------- speed bumps: IMU pitch disturbance and wheel ripple ----------
    bump_ax = np.zeros(n)
    wheel_ripple = np.zeros((4, n))
    for tb in benign.speed_bumps:
        i0 = int(tb / dt)
        if i0 >= n:
            continue
        vb = max(out["v"][i0], 1.0)
        amp = rng.uniform(1.0, 2.0)
        windows["bump"].append([float(tb), float(tb + p.wheelbase_m / vb + 0.6)])
        for axle, delay in ((0, 0.0), (1, p.wheelbase_m / vb)):
            j0 = i0 + int(delay / dt)
            tt = np.arange(0, int(0.6 / dt)) * dt
            j1 = min(j0 + len(tt), n)
            if j0 >= n:
                continue
            seg = np.exp(-tt / 0.15) * np.sin(2 * np.pi * 3.0 * tt)
            bump_ax[j0:j1] += amp * (1 if axle == 0 else -0.6) * seg[: j1 - j0]
            rip = 0.02 * np.exp(-tt / 0.1) * np.sin(2 * np.pi * 8.0 * tt)
            for w in ((0, 1) if axle == 0 else (2, 3)):
                wheel_ripple[w, j0:j1] += rip[: j1 - j0]
    for w, key in enumerate(("w_fl", "w_fr", "w_rl", "w_rr")):
        out[key] *= 1 + wheel_ripple[w]
    out["bump_ax"] = bump_ax
    for s0, du in benign.low_mu_events:
        windows["low_mu"].append([float(s0), float(s0 + du)])

    truth = pd.DataFrame(
        {
            "t": t_arr,
            "v": out["v"], "a": out["a"], "yaw": out["yaw"], "delta": out["delta"],
            "whl_spd_fl": out["w_fl"] * 3.6, "whl_spd_fr": out["w_fr"] * 3.6,
            "whl_spd_rl": out["w_rl"] * 3.6, "whl_spd_rr": out["w_rr"] * 3.6,
            "eng_rpm": out["rpm"], "gear": out["gear"].astype(int), "clutch_sw": out["clutch"].astype(int),
            "throttle_pct": out["throttle"], "brake_press": out["brake"],
            "steer_angle": np.degrees(out["delta"]) * p.steering_ratio,
            "accel_x": out["a"] + bump_ax, "yaw_rate": np.degrees(out["yaw"]),
            "abs_active": out["abs_active"].astype(bool), "low_mu": out["low_mu"].astype(bool),
            "mode": out["mode"].astype(int),
        }
    )
    meas = sensor_model(truth, cfg, rng, dt)
    return SimRun(cycle.kind, seed, dt, t_arr, truth, meas, benign, windows)


def sensor_model(truth: pd.DataFrame, cfg: VehicleConfig, rng: np.random.Generator, dt: float) -> pd.DataFrame:
    """Add per-run bias and white noise; IMU low-pass; wheel-speed low-speed cut-off."""
    sp = cfg.sensors
    n = len(truth)
    meas = pd.DataFrame({"t": truth["t"].to_numpy()})

    def noisy(col, spec):
        b = rng.uniform(-spec.bias, spec.bias)
        return truth[col].to_numpy() + b + rng.normal(0, spec.noise, n)

    for w in ("fl", "fr", "rl", "rr"):
        x = noisy(f"whl_spd_{w}", sp.whl_spd)
        x[truth[f"whl_spd_{w}"].to_numpy() < sp.whl_spd_min_kph] = 0.0
        meas[f"whl_spd_{w}"] = np.maximum(x, 0.0)
    meas["eng_rpm"] = np.maximum(noisy("eng_rpm", sp.eng_rpm), 0.0)
    meas["gear"] = truth["gear"].to_numpy()
    meas["clutch_sw"] = truth["clutch_sw"].to_numpy()
    meas["throttle_pct"] = np.clip(noisy("throttle_pct", sp.throttle_pct), 0, 100)
    meas["brake_press"] = np.maximum(noisy("brake_press", sp.brake_press), 0.0)
    meas["steer_angle"] = noisy("steer_angle", sp.steer_angle)
    ax = noisy("accel_x", sp.accel_x) + rng.normal(0, sp.accel_x.vibration, n)
    if sp.accel_x.lowpass_hz:
        bb, aa = butter(2, sp.accel_x.lowpass_hz, fs=1 / dt)
        ax = lfilter(bb, aa, ax - ax[0]) + ax[0]
    meas["accel_x"] = ax
    meas["yaw_rate"] = noisy("yaw_rate", sp.yaw_rate)
    return meas
