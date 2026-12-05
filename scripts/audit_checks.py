"""Phase 10 audit checks (reproducibility, shortcut learning, path hygiene). SIMULATED DATA.

Writes docs/results/audit_checks.md. Usage: python scripts/audit_checks.py [--profile full] [--skip-shortcut]
"""

from __future__ import annotations

import argparse
import copy
import json
import re
from pathlib import Path

import joblib
import pandas as pd

from canguard.detect.analyze import Calibration
from canguard.eval import metrics as M
from canguard.eval.report import _canguard_summary, _with_preds
from canguard.eval.runner import artifacts_dir, load_specs, run_all
from canguard.scenarios.labeler import build_run, data_dir, frames_hash
from canguard.utils.config import REPO_ROOT


def check_determinism(profile: str, n: int = 4) -> list[str]:
    man = pd.read_csv(data_dir(profile) / "manifest.csv").drop_duplicates("run_id").set_index("run_id")
    specs = load_specs(profile)
    picks = specs[:: max(1, len(specs) // n)][:n]
    out = []
    for s in picks:
        h1, h2 = frames_hash(build_run(s).frames), frames_hash(build_run(s).frames)
        stored = man.loc[s["run_id"], "frames_sha"]
        out.append(f"| {s['run_id']} | {h1} | {h2} | {stored} | {'OK' if h1 == h2 == stored else 'MISMATCH'} |")
    return out


def check_paths() -> list[str]:
    bad = []
    pat = re.compile(r"[A-Za-z]:\\\\|C:/Users|/home/\w+|/Users/\w+")
    for p in list((REPO_ROOT / "src").rglob("*.py")) + list((REPO_ROOT / "app").rglob("*.py")) + \
            list((REPO_ROOT / "scripts").rglob("*.py")):
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if pat.search(line) and "pat = re.compile" not in line:
                bad.append(f"{p.relative_to(REPO_ROOT)}:{i}")
    return bad


def perturb(spec: dict) -> dict:
    """Shift attack parameter distributions outside the training ranges (shortcut-learning check)."""
    s = copy.deepcopy(spec)
    for x in s["scenarios"]:
        if x["class"] != "attack":
            continue
        prm = x["params"]
        if "offset" in prm:
            prm["offset"] *= 1.7
        if "value" in prm:
            prm["value"] = prm["value"] * 0.5 + (7.0 if prm["value"] == 0 else 0.0)  # no exact zeros
        if "rate_multiplier" in prm:
            prm["rate_multiplier"] = 1.6 + 0.5 * prm["rate_multiplier"]
        if "lag_s" in prm:
            prm["lag_s"] = max(20.0, prm["lag_s"] * 0.6)
        if "bad_crc_prob" in prm:
            prm["bad_crc_prob"] = 0.2
    return s


def check_shortcut(profile: str) -> pd.DataFrame:
    calib = Calibration.load(artifacts_dir(profile) / "calibration.json")
    models = joblib.load(artifacts_dir(profile) / "models.joblib")
    specs = [s for s in load_specs(profile) if s["split"] == "test" and s["kind"] == "attack"]
    rows = []
    for name, ss in (("original test attacks", specs), ("shifted parameter distributions", [perturb(s) for s in specs])):
        r = run_all(ss, profile, calib, None, {"windows": False})
        ev = _with_preds(r["events"], models, "canguard_rf")
        sc = M.scenario_table(ev, r["labels"], "test")
        att = sc[sc["class"] == "attack"]
        rows.append({"variant": name, "n_attack_scenarios": len(att), "recall_attack": att["detected"].mean(),
                     "classified_attack_of_all": (att["pred"] == "attack").mean(),
                     **{k: v for k, v in _canguard_summary(r, models, r["labels"], "test").items()
                        if k in ("attack_vs_fault_macro_f1",)}})
    return pd.DataFrame(rows).set_index("variant")


def check_seed_stability(profile: str) -> pd.DataFrame:
    """Same frozen pipeline on validation vs test runs (disjoint seeds): numbers should be similar."""
    art = artifacts_dir(profile)
    models = joblib.load(art / "models.joblib")
    labels = json.loads((art / "labels.json").read_text(encoding="utf-8"))
    res = {"events": pd.read_parquet(art / "events.parquet")}
    rows = []
    for sp in ("val", "test"):
        ev = _with_preds(res["events"], models, "canguard_rf")
        sc = M.scenario_table(ev, labels, sp)
        d = M.detection_summary(sc, ev, labels, sp)
        d.update(M.classification_summary(ev, sp))
        rows.append({"split": sp, "recall_all": d["recall_all"], "fa_per_h_normal": d["fa_per_h_normal"],
                     "attack_vs_fault_macro_f1": d["attack_vs_fault_macro_f1"]})
    return pd.DataFrame(rows).set_index("split")


def main(profile: str, skip_shortcut: bool) -> Path:
    lines = ["# Audit checks (auto-generated, SIMULATED DATA)", ""]
    lines += ["## A. Determinism (same seed -> identical frames)", "",
              "| run | build 1 | build 2 | manifest | status |", "|---|---|---|---|---|", *check_determinism(profile), ""]
    bad = check_paths()
    lines += ["## A. Absolute paths in code", "", "none found" if not bad else "\n".join(f"- {b}" for b in bad), ""]
    lines += ["## A/B. Seed stability (validation vs test, frozen pipeline)", "",
              check_seed_stability(profile).to_markdown(floatfmt=".3f"), ""]
    if not skip_shortcut:
        lines += ["## B. Shortcut-learning check (attack parameters shifted outside training ranges)", "",
                  check_shortcut(profile).to_markdown(floatfmt=".3f"), ""]
    out = REPO_ROOT / "docs" / "results" / ("audit_checks.md" if profile == "full" else f"{profile}/audit_checks.md")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(out)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default="full")
    ap.add_argument("--skip-shortcut", action="store_true")
    a = ap.parse_args()
    main(a.profile, a.skip_shortcut)
