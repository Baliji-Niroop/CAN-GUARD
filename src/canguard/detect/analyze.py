"""Run-level analysis shared by training, evaluation, inference and the dashboard:
frames -> decoded grid + timing -> residuals -> CUSUM -> events -> culprits -> features."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from canguard.can_layer.messages import load_can_config
from canguard.can_layer.receiver import decode_frames, resample, timing_stats, unknown_id_counts
from canguard.classify.features import event_features
from canguard.detect.detector import (
    DetectorParams,
    Event,
    cusum_stats,
    physics_alarms,
    segment,
    timing_alarms,
)
from canguard.physics.checks import CHECKS, compute_residuals
from canguard.physics.residuals import NoiseModel, speed_bin
from canguard.physics.signature_matrix import (
    Suspects,
    context_at,
    event_pattern,
    jacobian,
    rank_culprits,
    signal_activity,
)
from canguard.utils.config import VehicleParams, load_vehicle_config, load_yaml


@dataclass
class Calibration:
    noise: NoiseModel
    thresholds: dict[str, float]
    margin: float
    detector: dict = field(default_factory=dict)

    def params(self, **overrides) -> DetectorParams:
        prm = DetectorParams(**{k: v for k, v in self.detector.items() if k in DetectorParams.__dataclass_fields__})
        prm.thresholds = dict(self.thresholds)
        for k, v in overrides.items():
            setattr(prm, k, v)
        return prm

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"noise": self.noise.to_dict(), "thresholds": self.thresholds,
                                    "margin": self.margin, "detector": self.detector}, indent=1), encoding="utf-8")

    @classmethod
    def from_dict(cls, d: dict) -> Calibration:
        return cls(NoiseModel.from_dict(d["noise"]), d["thresholds"], d["margin"], d.get("detector", {}))

    @classmethod
    def load(cls, path: Path) -> Calibration:
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def detector_config() -> dict:
    return dict(load_yaml("experiment")["detector"])


@dataclass
class Analysis:
    grid: pd.DataFrame
    timing: pd.DataFrame
    residuals: pd.DataFrame
    z: np.ndarray
    S: np.ndarray
    events: list[Event]
    suspects: list[Suspects]
    features: list[dict]
    timing_events: list[Event]
    timing_features: list[dict]
    decoded: dict


def decode_run(frames: pd.DataFrame, duration: float, drop_signals: tuple[str, ...] = (),
               drop_messages: tuple[str, ...] = ()):
    cfg = load_can_config()
    unk = unknown_id_counts(frames, duration, cfg)
    if drop_messages:
        ids = [cfg.by_name(m).id for m in drop_messages]
        frames = frames[~frames["can_id"].isin(ids)]
    decoded = decode_frames(frames)
    grid = resample(decoded, duration)
    for m in drop_messages:
        for s in cfg.by_name(m).signals:
            grid[s.name] = np.nan
    for s in drop_signals:
        grid[s] = np.nan
    timing = timing_stats(decoded, duration, unknown_counts=unk)
    for m in drop_messages:  # an unseen message cannot raise timing alarms
        for col in [c for c in timing.columns if c.startswith(m + "_")]:
            timing[col] = 1.0 if col.endswith(("_rate", "_gap")) else 0.0
    return decoded, grid, timing


def _suspects_for(ev: Event, grid, z, noise: NoiseModel, p: VehicleParams) -> Suspects:
    if not ev.checks:  # timing-only event: suspects are the anomalous message's signals
        cfg = load_can_config()
        known = {m.name for m in cfg.messages}
        sigs = [s.name for m in ev.messages if m in known for s in cfg.by_name(m).signals if s.name != "clutch_sw"]
        return Suspects([(s, 1.0) for s in sigs], sigs)
    med, rms, avail = event_pattern(z, ev.i_on, ev.i_off)
    ctx = context_at(grid, ev.i_on)
    vm = max(ctx[f"whl_spd_{w}"] for w in ("fl", "fr", "rl", "rr")) / 3.6
    b = int(speed_bin(np.array([vm]))[0])
    sigma = np.array([noise.sigma[c][b] for c in CHECKS])
    return rank_culprits(med, avail, jacobian(ctx, sigma, p), rms,
                         signal_activity=signal_activity(grid, ev.i_on, ev.i_off))


def analyze(frames: pd.DataFrame, duration: float, calib: Calibration, p: VehicleParams | None = None,
            prm: DetectorParams | None = None, drop_signals: tuple[str, ...] = (),
            drop_messages: tuple[str, ...] = (), dt: float = 0.01) -> Analysis:
    p = p or load_vehicle_config().vehicle
    prm = prm or calib.params()
    decoded, grid, timing = decode_run(frames, duration, drop_signals, drop_messages)
    res = compute_residuals(grid, p, dt)
    cap = np.array([prm.thresholds[c] * prm.cusum_cap_ratio for c in CHECKS])
    z, S = cusum_stats(res, calib.noise, prm, dt, cap=cap)
    talarm = timing_alarms(timing, len(grid), prm, dt=dt)
    alarms = physics_alarms(S, prm)
    if prm.use_timing:
        alarms.update({m: talarm[m].to_numpy() for m in talarm.columns})
    t = grid["t"].to_numpy()
    events = segment(alarms, t, prm, dt)
    sus = [_suspects_for(e, grid, z, calib.noise, p) for e in events]
    feats = [event_features(e, grid, z, timing, decoded, s, dt) for e, s in zip(events, sus, strict=True)]
    tev = segment({m: talarm[m].to_numpy() for m in talarm.columns}, t, prm, dt)
    tfeats = [event_features(e, grid, z, timing, decoded, None, dt) for e in tev]
    return Analysis(grid, timing, res, z, S, events, sus, feats, tev, tfeats, decoded)
