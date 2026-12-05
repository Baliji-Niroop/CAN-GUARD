"""Dataset planning, deterministic run building, labels and manifest (docs/05 §6-7).

A run is fully determined by its spec (labels.json): rebuilding it reproduces the frames bit-exactly (D-029).
"""

from __future__ import annotations

import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from canguard.can_layer.frames import schedule_frames
from canguard.can_layer.messages import load_can_config
from canguard.scenarios.attacks import (
    coordinated_op,
    coordinated_trajectory,
    flooding_op,
    sample_attack_params,
    suspension_op,
    value_attack_op,
)
from canguard.scenarios.benign import BENIGN_FAMILIES, benign_windows, frame_loss_op, sample_benign
from canguard.scenarios.faults import apply_fault, sample_fault_params
from canguard.simulator.cycles import generate_cycle
from canguard.simulator.sim import BenignSpec, simulate
from canguard.utils.config import REPO_ROOT, config_hash, load_vehicle_config, load_yaml

ATTACK_FAMILIES = ("fixed_value", "constant_offset", "ramp", "step", "replay", "flooding", "suspension", "coordinated")
FAULT_FAMILIES = ("stuck_at", "dropout", "noise_increase", "drift", "intermittent_spikes", "scale_error",
                  "saturation", "gain_offset")
A3_TARGETS = ["whl_spd_fl", "whl_spd_fr", "whl_spd_rl", "whl_spd_rr", "eng_rpm", "accel_x", "yaw_rate"]


def data_dir(profile: str) -> Path:
    return REPO_ROOT / "data" / profile


def _rng(*keys) -> np.random.Generator:
    h = hashlib.sha256("|".join(map(str, keys)).encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "little"))


def _sample_scenario(cls: str, fam: str, duration: float, scen_cfg: dict, rng, t_from: float) -> dict | None:
    gen = scen_cfg["generation"]
    cfg_block = scen_cfg["attack" if cls == "attack" else "fault"]
    d_lo, d_hi = cfg_block["duration_s"]
    t_max = duration - gen["end_guard_s"]
    if t_max - t_from < d_lo + 1:
        return None
    dur = float(min(rng.uniform(d_lo, d_hi), t_max - t_from - 1))
    start = float(rng.uniform(t_from, t_max - dur))
    level = None
    if cls == "attack":
        level = str(rng.choice(scen_cfg["attack"]["families"][fam]["levels"]))
        if fam in ("flooding", "suspension", "replay"):
            msg = load_can_config().messages[int(rng.integers(0, 5))]
            targets = [s.name for s in msg.signals]
        elif fam == "coordinated":
            targets = list(A3_TARGETS)
        else:
            targets = [str(rng.choice(gen["analog_targets"]))]
        prm = sample_attack_params(fam, level, targets, scen_cfg, rng, duration)
        if fam in ("flooding", "suspension", "replay"):
            prm["message"] = load_can_config().message_of_signal(targets[0]).name
    else:
        targets = [str(rng.choice(gen["analog_targets"]))]
        prm = sample_fault_params(fam, targets[0], scen_cfg, rng)
    return {"class": cls, "family": fam, "targets": targets, "start": round(start, 3), "end": round(start + dur, 3),
            "attacker_level": level, "params": prm}


def plan_dataset(profile: str, exp: dict | None = None, scen_cfg: dict | None = None) -> list[dict]:
    """Deterministic list of run specs (without realised benign windows)."""
    exp = exp or load_yaml("experiment")
    scen_cfg = scen_cfg or load_yaml("scenarios")
    pr = exp["profiles"][profile]
    rng = _rng("plan", profile)
    fams = [("attack", f) for f in ATTACK_FAMILIES] + [("fault", f) for f in FAULT_FAMILIES] + \
           [("benign", f) for f in BENIGN_FAMILIES]
    kinds = [("normal", None)] * pr["n_normal"]
    order = rng.permutation(pr["n_scenario"])
    kinds += [fams[i % len(fams)] for i in order]
    # stratified split assignment: within each class, order runs by family (random order inside a family) and
    # deal splits with a repeating 60/20/20 pattern so every family is spread over train / val / test
    pattern = ("train", "val", "train", "test", "train")
    splits = {}
    for cls_key in ("normal", "attack", "fault", "benign"):
        idx = [i for i, k in enumerate(kinds) if k[0] == cls_key]
        jitter = rng.permutation(len(idx))
        idx = [i for _, _, i in sorted(zip([str(kinds[i][1]) for i in idx], jitter, idx, strict=True))]
        for j, i in enumerate(idx):
            splits[i] = pattern[j % len(pattern)]
    counters = {"train": 0, "val": 0, "test": 0}
    specs = []
    gen = scen_cfg["generation"]
    for i, (cls, fam) in enumerate(kinds):
        split = splits[i]
        k = counters[split]
        counters[split] += 1
        seed = exp["seeds"][split] + k
        r = _rng("run", profile, split, k)
        cycle = exp["cycles"][i % len(exp["cycles"])]
        duration = float(round(r.uniform(*pr["duration_s"]), 1))
        spec = {"run_id": f"{profile}_{split}_{k:05d}", "split": split, "seed": int(seed), "cycle": cycle,
                "duration_s": duration, "kind": cls, "family": fam, "scenarios": [], "benign_params": None}
        if cls in ("attack", "fault"):
            s1 = _sample_scenario(cls, fam, duration, scen_cfg, r, gen["min_start_s"])
            if s1:
                spec["scenarios"].append(s1)
                if r.random() < gen["compound_prob"]:
                    other = "fault" if cls == "attack" else "attack"
                    pool = FAULT_FAMILIES if other == "fault" else ATTACK_FAMILIES
                    s2 = _sample_scenario(other, str(r.choice(pool)), duration, scen_cfg, r, s1["end"] + 5)
                    if s2:
                        spec["scenarios"].append(s2)
        elif cls == "benign":
            spec["benign_family"] = fam
        specs.append(spec)
    return specs


@dataclass
class BuiltRun:
    spec: dict
    labels: dict
    meas: pd.DataFrame          # sensor-level signals after faults (before CAN)
    truth: pd.DataFrame
    frames: pd.DataFrame


def build_run(spec: dict, scen_cfg: dict | None = None, vcfg=None, store_truth: bool = False,
              sensor_noise_scale: float = 1.0, param_overrides: dict | None = None) -> BuiltRun:
    """Simulate, inject, schedule frames. Deterministic in spec. Overrides are for stress tests only."""
    scen_cfg = scen_cfg or load_yaml("scenarios")
    vcfg = vcfg or load_vehicle_config()
    if sensor_noise_scale != 1.0 or param_overrides:
        vcfg = vcfg.model_copy(deep=True)
        for nm in ("whl_spd", "eng_rpm", "throttle_pct", "brake_press", "steer_angle", "accel_x", "yaw_rate"):
            sp = getattr(vcfg.sensors, nm)
            sp.noise *= sensor_noise_scale
            sp.vibration *= sensor_noise_scale
        for k, v in (param_overrides or {}).items():
            setattr(vcfg.vehicle, k, v)
    dt = vcfg.sim.dt
    seed, duration = spec["seed"], spec["duration_s"]
    cycle = generate_cycle(spec["cycle"], duration, seed, dt)
    benign = BenignSpec()
    bparams = None
    fam_b = spec.get("benign_family")
    if fam_b:
        benign, bparams = sample_benign(fam_b, cycle, duration, scen_cfg["benign"]["families"][fam_b],
                                        _rng("benign", spec["run_id"]), scen_cfg["generation"]["min_start_s"])
    run = simulate(cycle, seed, vcfg, duration, benign)
    meas = run.meas.copy()
    rng = _rng("inject", spec["run_id"])
    ops = []
    for sc in spec["scenarios"]:
        if sc["class"] == "fault":
            ops += apply_fault(meas, sc, scen_cfg, rng, dt)
    for sc in spec["scenarios"]:
        if sc["class"] != "attack":
            continue
        fam = sc["family"]
        if fam == "flooding":
            ops.append(flooding_op(sc))
        elif fam == "suspension":
            ops.append(suspension_op(sc))
        elif fam == "coordinated":
            ops.append(coordinated_op(sc, coordinated_trajectory(sc, meas, vcfg.vehicle, rng, dt), dt))
        else:
            ops.append(value_attack_op(sc, meas, dt))
    labels_sc = [dict(s) for s in spec["scenarios"]]
    if fam_b == "frame_loss":
        ops.append(frame_loss_op(bparams["bursts"]))
    if fam_b:
        periods = {m.name: m.period_s for m in load_can_config().messages}
        for w0, w1 in benign_windows(fam_b, bparams or {}, run.windows, duration, periods):
            labels_sc.append({"class": "benign", "family": fam_b, "targets": [], "start": round(float(w0), 3),
                              "end": round(float(w1), 3), "attacker_level": None, "params": bparams or {}})
    frames = schedule_frames(meas, _rng("can", spec["run_id"]), dt=dt, ops=ops)
    labels = {
        "run_id": spec["run_id"], "split": spec["split"], "seed": seed, "cycle": spec["cycle"],
        "duration_s": duration, "kind": spec["kind"], "family": spec.get("family"),
        "config_hash": config_hash({"v": vcfg.model_dump(), "s": scen_cfg}),
        "simulated": True, "scenarios": labels_sc,
    }
    return BuiltRun(spec, labels, meas, run.truth if store_truth else None, frames)


def _build_and_store(args) -> dict:
    spec, out_dir, store_frames = args
    br = build_run(spec)
    rd = Path(out_dir) / "runs" / spec["run_id"]
    rd.mkdir(parents=True, exist_ok=True)
    (rd / "labels.json").write_text(json.dumps(br.labels, indent=1), encoding="utf-8")
    (rd / "spec.json").write_text(json.dumps(spec, indent=1), encoding="utf-8")
    if store_frames:
        br.frames.to_parquet(rd / "frames.parquet", compression="snappy", index=False)
    h = frames_hash(br.frames)
    return {"labels": br.labels, "frames_sha": h, "n_frames": len(br.frames)}


def manifest_rows(labels: dict, frames_sha: str = "") -> list[dict]:
    base = {"run_id": labels["run_id"], "split": labels["split"], "cycle": labels["cycle"],
            "duration_s": labels["duration_s"], "kind": labels["kind"], "frames_sha": frames_sha}
    if not labels["scenarios"]:
        return [{**base, "class": "normal", "family": "", "targets": "", "attacker_level": "", "start": "", "end": ""}]
    return [{**base, "class": s["class"], "family": s["family"], "targets": "|".join(s["targets"]),
             "attacker_level": s["attacker_level"] or "", "start": s["start"], "end": s["end"]}
            for s in labels["scenarios"]]


def generate_dataset(profile: str, workers: int | None = None, store_frames: bool | None = None) -> pd.DataFrame:
    exp = load_yaml("experiment")
    if store_frames is None:
        store_frames = exp["profiles"][profile]["store_frames"]
    specs = plan_dataset(profile, exp)
    out = data_dir(profile)
    out.mkdir(parents=True, exist_ok=True)
    args = [(s, str(out), store_frames) for s in specs]
    if workers == 1:
        results = [_build_and_store(a) for a in args]
    else:
        with ProcessPoolExecutor(max_workers=workers or max(1, min(12, (__import__('os').cpu_count() or 2) - 1))) as ex:
            results = list(ex.map(_build_and_store, args, chunksize=4))
    rows = [r for res in results for r in manifest_rows(res["labels"], res["frames_sha"])]
    man = pd.DataFrame(rows)
    man.to_csv(out / "manifest.csv", index=False)
    summary = man.groupby(["split", "class"]).size().unstack(fill_value=0)
    summary.to_csv(out / "manifest_summary.csv")
    return man


def load_labels(profile: str) -> list[dict]:
    d = data_dir(profile) / "runs"
    return [json.loads((p / "labels.json").read_text(encoding="utf-8")) for p in sorted(d.iterdir())]


def load_spec(profile: str, run_id: str) -> dict:
    return json.loads((data_dir(profile) / "runs" / run_id / "spec.json").read_text(encoding="utf-8"))


def frames_hash(frames: pd.DataFrame) -> str:
    """Content hash of a FrameTable (used for reproducibility checks in the manifest and the audit)."""
    return hashlib.sha256(pd.util.hash_pandas_object(frames, index=False).to_numpy().tobytes()).hexdigest()[:16]
