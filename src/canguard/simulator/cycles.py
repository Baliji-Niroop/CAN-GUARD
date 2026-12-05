"""Seeded driving-cycle generator (docs/04 §4).

A cycle is a target-speed profile on the simulation grid plus a list of path events (turns, roundabouts,
lane changes). The `wltc_like` profile only resembles the *shape* of WLTC phases; it is NOT official data.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

CYCLES = ("city_stop_go", "arterial", "highway", "wltc_like")
KPH = 1 / 3.6


@dataclass
class PathEvent:
    kind: str  # "turn" | "roundabout" | "lane_change"
    t_start: float
    params: dict = field(default_factory=dict)


@dataclass
class Cycle:
    kind: str
    dt: float
    t: np.ndarray
    v_target: np.ndarray  # m/s
    events: list[PathEvent]
    bumps: list[float] = field(default_factory=list)  # filled by benign disturbances


class _Builder:
    def __init__(self, rng: np.random.Generator):
        self.rng = rng
        self.pts_t = [0.0]
        self.pts_v = [0.0]

    @property
    def t(self):
        return self.pts_t[-1]

    @property
    def v(self):
        return self.pts_v[-1]

    def ramp_to(self, v_new, accel):
        dv = abs(v_new - self.v)
        if dv > 1e-6:
            self.pts_t.append(self.t + dv / accel)
            self.pts_v.append(v_new)

    def hold(self, dur):
        self.pts_t.append(self.t + dur)
        self.pts_v.append(self.v)

    def stop(self, dec, dur):
        self.ramp_to(0.0, dec)
        self.hold(dur)


def _city(b: _Builder, dur, rng, vmax=45):
    b.hold(rng.uniform(2, 4))
    while b.t < dur:
        if rng.random() < 0.3:  # creeping in traffic
            b.ramp_to(rng.uniform(4, 9) * KPH, rng.uniform(0.5, 1.0))
            b.hold(rng.uniform(5, 15))
        b.ramp_to(rng.uniform(15, vmax) * KPH, rng.uniform(0.8, 1.6))
        b.hold(rng.uniform(4, 20))
        if rng.random() < 0.4:
            b.ramp_to(rng.uniform(15, vmax) * KPH, rng.uniform(0.6, 1.4))
            b.hold(rng.uniform(3, 12))
        b.stop(rng.uniform(1.0, 2.5), rng.uniform(2, 15))


def _arterial(b: _Builder, dur, rng):
    b.hold(rng.uniform(2, 4))
    b.ramp_to(rng.uniform(35, 60) * KPH, rng.uniform(0.8, 1.3))
    while b.t < dur:
        b.hold(rng.uniform(10, 35))
        if rng.random() < 0.25:
            b.stop(rng.uniform(1.0, 2.0), rng.uniform(5, 20))
            b.ramp_to(rng.uniform(30, 70) * KPH, rng.uniform(0.8, 1.3))
        else:
            b.ramp_to(rng.uniform(25, 70) * KPH, rng.uniform(0.5, 1.2))


def _highway(b: _Builder, dur, rng):
    b.hold(rng.uniform(2, 4))
    b.ramp_to(rng.uniform(60, 80) * KPH, rng.uniform(1.0, 1.5))
    while b.t < dur:
        b.ramp_to(rng.uniform(70, 105) * KPH, rng.uniform(0.3, 0.8))
        b.hold(rng.uniform(10, 40))
        if rng.random() < 0.35:  # overtake burst
            b.ramp_to(min(b.v + rng.uniform(10, 20) * KPH, 115 * KPH), rng.uniform(0.6, 1.0))
            b.hold(rng.uniform(5, 10))


def _wltc_like(b: _Builder, dur, rng):
    phase = dur / 4
    b.hold(rng.uniform(2, 4))
    for vmax, stop_p in ((56, 0.8), (76, 0.5), (97, 0.3), (120, 0.1)):
        end = b.t + phase
        while b.t < end:
            b.ramp_to(rng.uniform(0.5, 1.0) * vmax * KPH, rng.uniform(0.5, 1.2))
            b.hold(rng.uniform(5, 25))
            if rng.random() < stop_p:
                b.stop(rng.uniform(0.8, 1.6), rng.uniform(3, 12))


def _place_events(kind, t, v, rng) -> list[PathEvent]:
    events: list[PathEvent] = []
    rates = {  # events per second
        "city_stop_go": {"turn": 1 / 30, "roundabout": 1 / 120, "lane_change": 1 / 60},
        "arterial": {"turn": 1 / 60, "roundabout": 1 / 180, "lane_change": 1 / 25},
        "highway": {"turn": 0.0, "roundabout": 0.0, "lane_change": 1 / 20},
        "wltc_like": {"turn": 1 / 90, "roundabout": 1 / 240, "lane_change": 1 / 45},
    }[kind]
    speed_ok = {"turn": (3.0, 9.0), "roundabout": (4.0, 9.0), "lane_change": (8.0, 40.0)}
    busy_until = -1.0
    dur = t[-1]
    for ek, rate in rates.items():
        n = rng.poisson(rate * dur)
        for _ in range(n):
            lo, hi = speed_ok[ek]
            idx = np.flatnonzero((v >= lo) & (v <= hi))
            if idx.size == 0:
                continue
            ts = float(t[rng.choice(idx)])
            events.append(PathEvent(ek, ts, _event_params(ek, rng)))
    events.sort(key=lambda e: e.t_start)
    kept = []
    for e in events:  # no overlapping events
        if e.t_start > busy_until:
            kept.append(e)
            busy_until = e.t_start + 12.0
    return kept


def _event_params(kind, rng):
    if kind == "turn":
        return {"angle_rad": float(rng.choice([-1, 1]) * np.pi / 2), "radius_m": float(rng.uniform(8, 20))}
    if kind == "roundabout":
        # India drives on the left: roundabouts are traversed clockwise (negative yaw), exit ~90-270 deg.
        return {"angle_rad": float(-rng.uniform(np.pi / 2, 1.5 * np.pi)), "radius_m": float(rng.uniform(12, 25))}
    return {"offset_m": float(rng.choice([-1, 1]) * 3.5), "duration_s": float(rng.uniform(3.0, 6.0))}


def generate_cycle(kind: str, duration_s: float, seed: int, dt: float = 0.01) -> Cycle:
    if kind not in CYCLES:
        raise ValueError(f"unknown cycle {kind!r}")
    rng = np.random.default_rng(seed)
    b = _Builder(rng)
    {"city_stop_go": _city, "arterial": _arterial, "highway": _highway, "wltc_like": _wltc_like}[kind](
        b, duration_s, rng
    )
    t = np.arange(0.0, duration_s, dt)
    v = np.interp(t, b.pts_t, b.pts_v)
    # smooth corners of the piecewise-linear profile (1 s moving average), keep zeros at stops
    k = max(1, int(1.0 / dt))
    v = np.convolve(np.pad(v, (k // 2, k - k // 2 - 1), mode="edge"), np.ones(k) / k, mode="valid")
    v[v < 0.05] = 0.0
    events = _place_events(kind, t, v, rng)
    return Cycle(kind, dt, t, v, events)
