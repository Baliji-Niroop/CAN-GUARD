"""Benign look-alike sampling (docs/design/04 §3.6, docs/design/05 §5). World-side changes go into BenignSpec; natural frame-loss
bursts are a FrameOp."""

from __future__ import annotations

import numpy as np

from canguard.can_layer.frames import FrameOp
from canguard.simulator.cycles import Cycle
from canguard.simulator.sim import BenignSpec

BENIGN_FAMILIES = ("tyre_radius_change", "payload_change", "abs_braking", "clutch_slip", "speed_bump",
                   "frame_loss", "low_mu_spin")


def _times_where(cycle: Cycle, cond: np.ndarray, n: int, rng, t_min: float, gap: float = 15.0) -> list[float]:
    idx = np.flatnonzero(cond & (cycle.t >= t_min) & (cycle.t <= cycle.t[-1] - 8))
    out: list[float] = []
    for _ in range(50):
        if len(out) >= n or idx.size == 0:
            break
        tt = float(cycle.t[rng.choice(idx)])
        if all(abs(tt - o) > gap for o in out):
            out.append(tt)
    return sorted(out)


def sample_benign(family: str, cycle: Cycle, duration: float, prm_cfg: dict, rng: np.random.Generator,
                  t_min: float) -> tuple[BenignSpec, dict]:
    """Return (BenignSpec, params). Event windows are taken from the realised simulation (SimRun.windows)."""
    spec = BenignSpec()
    prm: dict = {}
    vt = cycle.v_target
    at = np.gradient(vt, cycle.dt)
    if family == "tyre_radius_change":
        f = 1 + float(rng.choice([-1, 1])) * float(rng.uniform(*prm_cfg["factor_abs"]))
        spec.tyre_radius_factor, spec.tyre_change_t = f, float(rng.uniform(t_min, duration / 2))
        prm = {"factor": f, "t_change": spec.tyre_change_t}
    elif family == "payload_change":
        spec.payload_kg = float(rng.uniform(*prm_cfg["payload_kg"]))
        prm = {"payload_kg": spec.payload_kg}
    elif family == "abs_braking":
        spec.abs_events = _times_where(cycle, vt > 12, int(rng.integers(prm_cfg["n_events"][0],
                                                                       prm_cfg["n_events"][1] + 1)), rng, t_min)
    elif family == "clutch_slip":
        spec.harsh_clutch = True
    elif family == "speed_bump":
        spec.speed_bumps = _times_where(cycle, (vt > 4) & (vt < 15), int(rng.integers(prm_cfg["n_events"][0],
                                        prm_cfg["n_events"][1] + 1)), rng, t_min)
    elif family == "low_mu_spin":
        ts = _times_where(cycle, (vt > 2) & (vt < 15) & (at > 0.3), int(rng.integers(prm_cfg["n_events"][0],
                          prm_cfg["n_events"][1] + 1)), rng, t_min)
        spec.low_mu_events = [(t, float(rng.uniform(*prm_cfg["duration_s"]))) for t in ts]
    elif family == "frame_loss":
        n = int(rng.integers(prm_cfg["n_bursts"][0], prm_cfg["n_bursts"][1] + 1))
        bursts = sorted(float(x) for x in rng.uniform(t_min, duration - 5, n))
        prm = {"bursts": [{"t": b, "message": str(rng.choice(["WheelSpeeds", "EngineData", "Pedals", "Steering",
                                                                 "Dynamics"])),
                           "frames": int(rng.integers(prm_cfg["burst_frames"][0], prm_cfg["burst_frames"][1] + 1))}
                          for b in bursts]}
    else:
        raise ValueError(family)
    return spec, prm


def frame_loss_op(bursts: list[dict]) -> FrameOp:
    def op(msg, plan, rng):
        mine = [b for b in bursts if b["message"] == msg.name]
        if not mine:
            return plan
        plan = plan.copy()
        t = plan["t_send"].to_numpy()
        for b in mine:
            j = int(np.searchsorted(t, b["t"]))
            plan.loc[plan.index[j : j + b["frames"]], "keep"] = False
        return plan

    return op


def benign_windows(family: str, prm: dict, windows: dict, duration: float, msg_periods: dict) -> list[list[float]]:
    if family == "tyre_radius_change":
        return [[prm["t_change"], duration]]
    if family == "payload_change":
        return [[0.0, duration]]
    if family == "abs_braking":
        return windows.get("abs", [])
    if family == "clutch_slip":
        return windows.get("clutch_slip", [])
    if family == "speed_bump":
        return windows.get("bump", [])
    if family == "low_mu_spin":
        return windows.get("low_mu", [])
    if family == "frame_loss":
        return [[b["t"], b["t"] + (b["frames"] + 1) * msg_periods[b["message"]]] for b in prm["bursts"]]
    raise ValueError(family)
