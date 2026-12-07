"""Training orchestration: calibrate the detector on validation-normal runs, process every run (regenerated from
its spec, D-029), fit classifiers and baselines. Writes artifacts/<profile>/."""

from __future__ import annotations

import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import joblib
import pandas as pd

from canguard.classify.model import EventClassifier
from canguard.detect.analyze import Calibration, analyze, decode_run, detector_config
from canguard.detect.detector import DetectorParams, calibrate_with_cv, cusum_stats
from canguard.eval.matching import match_event, truth_of
from canguard.physics.checks import compute_residuals
from canguard.physics.residuals import NoiseModel
from canguard.scenarios.labeler import build_run, data_dir
from canguard.utils.config import REPO_ROOT, load_vehicle_config, load_yaml


def default_workers(workers: int | None) -> int:
    """Cap pool size: each worker imports numpy/scipy/sklearn (~0.5 GB); 16 GB machines ran out with 24 (D-038)."""
    return workers or max(1, min(8, (os.cpu_count() or 2) - 1))


def artifacts_dir(profile: str) -> Path:
    return REPO_ROOT / "artifacts" / profile


def load_specs(profile: str) -> list[dict]:
    d = data_dir(profile) / "runs"
    return [json.loads((p / "spec.json").read_text(encoding="utf-8")) for p in sorted(d.iterdir())]


def frames_for(spec: dict, profile: str | None = None, **build_kw):
    """Stored frames if present (quick profile) and no stress overrides, else rebuild from spec."""
    if profile and not build_kw:
        f = data_dir(profile) / "runs" / spec["run_id"] / "frames.parquet"
        if f.exists():
            lab = json.loads((f.parent / "labels.json").read_text(encoding="utf-8"))
            return pd.read_parquet(f), lab
    br = build_run(spec, **build_kw)
    return br.frames, br.labels


# ---------------- calibration ----------------
def _val_residuals(args):
    spec, profile = args
    frames, _ = frames_for(spec, profile)
    _, grid, _ = decode_run(frames, spec["duration_s"])
    return compute_residuals(grid, load_vehicle_config().vehicle)


def calibrate(profile: str, specs: list[dict], workers: int | None = None, enabled_checks=None) -> Calibration:
    exp = load_yaml("experiment")
    vn = [s for s in specs if s["split"] == "val" and s["kind"] == "normal"]
    with ProcessPoolExecutor(max_workers=default_workers(workers)) as ex:
        res = list(ex.map(_val_residuals, [(s, profile) for s in vn]))
    noise = NoiseModel.fit(res)
    det = detector_config()
    prm = DetectorParams(**{k: v for k, v in det.items() if k in DetectorParams.__dataclass_fields__})
    if enabled_checks is not None:
        prm.enabled_checks = tuple(enabled_checks)
    S = [cusum_stats(r, noise, prm)[1] for r in res]
    th, margin = calibrate_with_cv(S, [s["duration_s"] for s in vn], prm, exp["false_alarm_budget_per_h"])
    return Calibration(noise, th, margin, det)


# ---------------- per-run processing ----------------
def process_spec(args) -> dict:
    """Analyse one run; returns event rows (CAN-Guard / physics), timing-only event rows and window rows."""
    spec, profile, calib_d, opts = args
    calib = Calibration.from_dict(calib_d) if isinstance(calib_d, dict) else calib_d
    exp = load_yaml("experiment")
    grace = exp["event_match_grace_s"]
    build_kw = opts.get("build_kw", {})
    frames, labels = frames_for(spec, profile, **build_kw)
    prm = calib.params(**opts.get("prm", {}))
    an = analyze(frames, spec["duration_s"], calib, prm=prm, drop_signals=tuple(opts.get("drop_signals", ())),
                 drop_messages=tuple(opts.get("drop_messages", ())))
    scen = labels["scenarios"]
    base = {"run_id": spec["run_id"], "split": spec["split"], "kind": spec["kind"], "cycle": spec["cycle"],
            "run_family": spec.get("family") or ""}

    def rows_for(events, feats, sus=None):
        out = []
        for k, (e, f) in enumerate(zip(events, feats, strict=True)):
            j = match_event(e.t_on, e.t_off, scen, grace)
            r = {**base, "event_idx": k, "t_on": e.t_on, "t_off": e.t_off, "checks": "|".join(e.checks),
                 "messages": "|".join(e.messages), "scenario_idx": j, "truth": truth_of(j, scen),
                 "truth_family": scen[j]["family"] if j >= 0 else "",
                 "truth_targets": "|".join(scen[j]["targets"]) if j >= 0 else "",
                 "truth_level": (scen[j]["attacker_level"] or "") if j >= 0 else "", **f}
            if sus is not None:
                r["top_suspect"] = sus[k].top or ""
                r["suspect_set"] = "|".join(sus[k].suspect_set)
                r["suspects"] = "|".join(s for s, _ in sus[k].ranking[:3])
            out.append(r)
        return out

    ev_rows = rows_for(an.events, an.features, an.suspects)
    t_rows = rows_for(an.timing_events, an.timing_features)
    hours = spec["duration_s"] / 3600
    return {"events": ev_rows, "timing_events": t_rows, "labels": labels, "hours": hours}


def run_all(specs: list[dict], profile: str, calib: Calibration, workers: int | None = None,
            opts: dict | None = None) -> dict:
    opts = opts or {}
    args = [(s, profile, calib, opts) for s in specs]
    with ProcessPoolExecutor(max_workers=default_workers(workers)) as ex:
        results = list(ex.map(process_spec, args, chunksize=2))
    ev = pd.DataFrame([r for res in results for r in res["events"]])
    tev = pd.DataFrame([r for res in results for r in res["timing_events"]])
    labels = {res["labels"]["run_id"]: res["labels"] for res in results}
    return {"events": ev, "timing_events": tev, "labels": labels}


# ---------------- train entry point ----------------
def train(profile: str, workers: int | None = None) -> None:
    exp = load_yaml("experiment")
    out = artifacts_dir(profile)
    out.mkdir(parents=True, exist_ok=True)
    specs = load_specs(profile)
    t0 = time.time()
    calib = calibrate(profile, specs, workers)
    calib.save(out / "calibration.json")
    print(f"[train] calibration: margin {calib.margin}, thresholds "
          f"{ {k: round(v, 1) for k, v in calib.thresholds.items()} } ({time.time() - t0:.0f} s)")
    res = run_all(specs, profile, calib, workers)
    res["events"].to_parquet(out / "events.parquet", index=False)
    res["timing_events"].to_parquet(out / "timing_events.parquet", index=False)
    (out / "labels.json").write_text(json.dumps(res["labels"]), encoding="utf-8")
    print(f"[train] processed {len(specs)} runs: {len(res['events'])} events ({time.time() - t0:.0f} s)")
    models = fit_models(res["events"], exp)
    joblib.dump(models, out / "models.joblib")
    print(f"[train] models saved -> {out} ({time.time() - t0:.0f} s)")


def fit_models(events: pd.DataFrame, exp: dict) -> dict:
    tr, va = events[events["split"] == "train"], events[events["split"] == "val"]
    m = exp["models"]
    return {
        "decision_tree": EventClassifier("decision_tree", m["decision_tree"]).fit(tr, va),
        "random_forest": EventClassifier("random_forest", m["random_forest"]).fit(tr, va),
    }
