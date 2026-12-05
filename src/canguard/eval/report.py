"""Evaluation suite + report generation (docs/07). Regenerates every table and figure in docs/results/.

All numbers are computed from SIMULATED data. Development runs use split="val"; the final numbers use the test
split exactly once (logged in DECISIONS.md).
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from canguard import SIMULATED_DATA_NOTICE  # noqa: E402
from canguard.classify.baselines import timing_only_class  # noqa: E402
from canguard.classify.rules import rules_class  # noqa: E402
from canguard.detect.analyze import Calibration  # noqa: E402
from canguard.eval import metrics as M  # noqa: E402
from canguard.eval.runner import (  # noqa: E402
    artifacts_dir,
    calibrate,
    fit_models,
    load_specs,
    ml_only_events,
    run_all,
)
from canguard.physics.checks import CHECKS  # noqa: E402
from canguard.utils.config import REPO_ROOT, load_vehicle_config, load_yaml  # noqa: E402

SYSTEMS = ("timing_only", "ml_only", "physics_only", "canguard_dt", "canguard_rf")


def results_dir(profile: str) -> Path:
    d = REPO_ROOT / "docs" / "results" if profile == "full" else REPO_ROOT / "docs" / "results" / profile
    d.mkdir(parents=True, exist_ok=True)
    return d


def _with_preds(ev: pd.DataFrame, models: dict, which: str) -> pd.DataFrame:
    e = ev.copy()
    if not len(e):
        e["pred"], e["confidence"] = [], []
        return e
    if which == "physics_only":
        e["pred"] = [rules_class(r) for r in e.to_dict("records")]
        e["confidence"] = 1.0
    elif which == "timing_only":
        e["pred"] = [timing_only_class(r) for r in e.to_dict("records")]
        e["confidence"] = 1.0
    else:
        clf = models["decision_tree" if which == "canguard_dt" else "random_forest"]
        pred, conf = clf.predict(e)
        e["pred"], e["confidence"] = pred, conf
    return e


def system_tables(res: dict, models: dict, labels: dict, grace: float) -> dict[str, pd.DataFrame]:
    out = {
        "timing_only": _with_preds(res["timing_events"], models, "timing_only"),
        "physics_only": _with_preds(res["events"], models, "physics_only"),
        "canguard_dt": _with_preds(res["events"], models, "canguard_dt"),
        "canguard_rf": _with_preds(res["events"], models, "canguard_rf"),
    }
    if res.get("windows") is not None and "ml_only" in models:
        out["ml_only"] = ml_only_events(res["windows"], models["ml_only"], labels, grace)
    return out


def summarize(sys_ev: dict, labels: dict, split: str) -> tuple[pd.DataFrame, dict]:
    rows, scs = [], {}
    for name, ev in sys_ev.items():
        sc = M.scenario_table(ev, labels, split)
        scs[name] = sc
        d = M.detection_summary(sc, ev, labels, split)
        d.update(M.classification_summary(ev, split))
        b = M.benign_summary(sc, ev, labels, split)
        d["benign_attack_rate"] = float(sc.loc[sc["class"] == "benign", "any_attack_pred"].mean())
        d["benign_runs_attack_rate"] = float(b.iloc[-1]["attack_classified_rate"])
        d.update(M.culprit_summary(sc))
        rows.append({"system": name, **d})
    return pd.DataFrame(rows).set_index("system"), scs


def _md(df: pd.DataFrame, floatfmt: str = ".3f") -> str:
    return df.to_markdown(floatfmt=floatfmt)


def _save(df: pd.DataFrame, out: Path, name: str, title: str, note: str = "") -> str:
    df.to_csv(out / f"{name}.csv")
    txt = f"## {title}\n\n{note}\n\n{_md(df)}\n"
    (out / f"{name}.md").write_text(f"> {SIMULATED_DATA_NOTICE}\n\n" + txt, encoding="utf-8")
    return txt


def _bar(df: pd.DataFrame, col: str, out: Path, name: str, title: str, ylabel: str) -> None:
    fig, ax = plt.subplots(figsize=(9, 4))
    df[col].plot.bar(ax=ax, color="#3b6ea5")
    ax.set_title(f"{title}\n(SIMULATED DATA)")
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, max(1.0, float(np.nanmax(df[col].to_numpy())) * 1.1) if len(df) else 1)
    plt.xticks(rotation=35, ha="right")
    fig.tight_layout()
    fig.savefig(out / f"{name}.png", dpi=90)
    plt.close(fig)


def _confusion_png(cm: pd.DataFrame, out: Path, name: str, title: str) -> None:
    fig, ax = plt.subplots(figsize=(6, 5))
    a = cm.to_numpy().astype(float)
    norm = a / np.maximum(a.sum(1, keepdims=True), 1)
    ax.imshow(norm, cmap="Blues", vmin=0, vmax=1)
    for i in range(a.shape[0]):
        for j in range(a.shape[1]):
            ax.text(j, i, int(a[i, j]), ha="center", va="center", color="black" if norm[i, j] < 0.6 else "white")
    ax.set_xticks(range(4), [c.replace("pred_", "") for c in cm.columns], rotation=30, ha="right")
    ax.set_yticks(range(4), [c.replace("true_", "") for c in cm.index])
    ax.set_title(f"{title}\n(SIMULATED DATA, rows = truth)")
    fig.tight_layout()
    fig.savefig(out / f"{name}.png", dpi=90)
    plt.close(fig)


def evaluate(profile: str, workers: int | None = None, split: str = "test", stress: bool = True,
             out_dir: Path | None = None) -> dict:
    t0 = time.time()
    exp = load_yaml("experiment")
    grace = exp["event_match_grace_s"]
    art = artifacts_dir(profile)
    out = Path(out_dir) if out_dir else results_dir(profile)
    out.mkdir(parents=True, exist_ok=True)
    calib = Calibration.load(art / "calibration.json")
    models = joblib.load(art / "models.joblib")
    labels = json.loads((art / "labels.json").read_text(encoding="utf-8"))
    res = {"events": pd.read_parquet(art / "events.parquet"),
           "timing_events": pd.read_parquet(art / "timing_events.parquet"),
           "windows": pd.read_parquet(art / "windows.parquet")}
    specs = load_specs(profile)
    split_specs = [s for s in specs if s["split"] == split]
    sections: list[str] = []
    summary: dict = {"profile": profile, "split": split, "calibration_margin": calib.margin}

    # ---------- 1. main table ----------
    sys_ev = system_tables(res, models, labels, grace)
    main, scs = summarize(sys_ev, labels, split)
    cols = ["recall_all", "recall_attack", "recall_fault", "event_precision", "f1_detection", "fa_per_h_normal",
            "fa_events_normal", "normal_hours", "ttd_median_s", "ttd_p95_s", "macro_f1_4class",
            "attack_vs_fault_macro_f1", "benign_attack_rate", "culprit_top1_single", "culprit_top3_single",
            "culprit_set_single"]
    main = main[[c for c in cols if c in main.columns]]
    sections.append(_save(main, out, "main_results", f"Main results ({split} split)",
                          "Detection recall is per labelled fault/attack scenario; FA/h counts unmatched events on "
                          "normal runs; macro-F1 over matched + unmatched events; culprit metrics on detected "
                          "single-target scenarios. physics_only, canguard_dt and canguard_rf share the same detector "
                          "(identical detection columns) and differ only in classification."))
    summary["main"] = main.reset_index().to_dict("records")
    cg = sys_ev["canguard_rf"]
    sc = scs["canguard_rf"]
    cm = M.confusion(cg, split)
    sections.append(_save(cm, out, "confusion_canguard_rf", "Confusion matrix — CAN-Guard (random forest), events"))
    _confusion_png(cm, out, "confusion_canguard_rf", "CAN-Guard RF event confusion")
    if "ml_only" in sys_ev:
        cm2 = M.confusion(sys_ev["ml_only"], split)
        sections.append(_save(cm2, out, "confusion_ml_only", "Confusion matrix — ML-only baseline, events"))
    fam = M.per_family(sc).set_index(["class", "family"])
    sections.append(_save(fam, out, "per_family_canguard_rf", "Per-family breakdown — CAN-Guard RF"))
    rec = pd.DataFrame({n: M.per_family(scs[n]).set_index(["class", "family"])["recall"] for n in scs})
    sections.append(_save(rec, out, "recall_by_family_systems", "Detection recall per family, all systems"))
    fig, ax = plt.subplots(figsize=(12, 4.5))
    rec.plot.bar(ax=ax, width=0.8)
    ax.set_ylabel("recall")
    ax.set_title("Detection recall per scenario family (SIMULATED DATA)")
    ax.set_xticklabels([f"{c}:{f}" for c, f in rec.index], rotation=45, ha="right")
    fig.tight_layout()
    fig.savefig(out / "recall_by_family_systems.png", dpi=90)
    plt.close(fig)
    ben = M.benign_summary(sc, cg, labels, split).set_index("family")
    sections.append(_save(ben, out, "benign_lookalikes", "Benign look-alikes — CAN-Guard RF",
                          "alarm_rate = share of benign windows with a matched event; attack_classified_rate = share "
                          "with any matched event classified attack (must stay low)."))
    # attacker levels
    att = sc[sc["class"] == "attack"].copy()
    att["correct"] = att["pred"] == "attack"
    lv = att.groupby("level").agg(n=("run_id", "count"), recall=("detected", "mean"),
                                  classified_attack=("correct", "mean"), ttd_median=("ttd", "median"))
    lv_t = scs["timing_only"][scs["timing_only"]["class"] == "attack"].groupby("level")["detected"].mean()
    lv["timing_only_recall"] = lv_t
    if "ml_only" in scs:
        lv["ml_only_recall"] = scs["ml_only"][scs["ml_only"]["class"] == "attack"].groupby("level")["detected"].mean()
    a2_single = att[(att["level"] == "A2") & ~att["targets"].str.contains(r"\|")]
    lv.loc["A2_single_signal", ["n", "recall"]] = [len(a2_single), a2_single["detected"].mean()]
    sections.append(_save(lv, out, "attacker_levels", "Attacker levels — CAN-Guard RF"))
    summary["attacker_levels"] = lv.reset_index().to_dict("records")
    # A3 analysis: which checks fire on coordinated attacks
    a3_ev = cg[(cg["split"] == split) & (cg["truth_family"] == "coordinated")]
    a3_checks = pd.Series([c for x in a3_ev["checks"] for c in str(x).split("|") if c]).value_counts()
    a3 = pd.DataFrame({"events_with_check": a3_checks})
    a3["share_of_A3_events"] = a3["events_with_check"] / max(len(a3_ev), 1)
    sections.append(_save(a3, out, "a3_checks", "A3 (coordinated) — which checks fire",
                          f"{len(a3_ev)} matched events on {int((sc['level'] == 'A3').sum())} A3 scenarios."))
    # time to detect figure
    fig, ax = plt.subplots(figsize=(7, 4))
    for cls in ("attack", "fault"):
        x = sc.loc[(sc["class"] == cls) & sc["detected"], "ttd"].clip(lower=0)
        if len(x):
            ax.hist(x, bins=40, alpha=0.6, label=cls)
    ax.set_xlabel("time to detect [s]")
    ax.set_title("Time to detect — CAN-Guard (SIMULATED DATA)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / "time_to_detect.png", dpi=90)
    plt.close(fig)
    # PR / ROC for P(attack) on events (attack vs rest)
    _pr_roc(cg[cg["split"] == split], models["random_forest"], out)

    # ---------- 2. held-out families ----------
    ho = exp["held_out_families"]
    m_ho = fit_models(res["events"], res["windows"], exp, exclude_families=ho)
    sys_ho = system_tables(res, m_ho, labels, grace)
    rows = []
    for name in ("canguard_rf", "canguard_dt", "ml_only"):
        if name not in sys_ho:
            continue
        s2 = M.scenario_table(sys_ho[name], labels, split)
        s2 = s2[s2["family"].isin(ho)]
        for f, g in s2.groupby("family"):
            rows.append({"system": name, "family": f, "n": len(g), "recall": g["detected"].mean(),
                         "class_acc": (g["pred"] == g["class"]).mean()})
    hot = pd.DataFrame(rows).set_index(["system", "family"])
    sections.append(_save(hot, out, "held_out_families",
                          f"Held-out families ({', '.join(ho)}) — models retrained without them",
                          "CAN-Guard detection is unsupervised (calibrated on normal data) so its recall does not "
                          "depend on training families; classification and the ML-only detector do."))
    summary["held_out"] = hot.reset_index().to_dict("records")

    # ---------- 3. runtime ----------
    rt = _runtime([s for s in split_specs if s["kind"] in ("attack", "fault")][:10], profile, calib, models)
    sections.append(_save(rt, out, "runtime", "Runtime (single process, desktop CPU, Python)",
                          "Indicative only; not an embedded-feasibility claim."))
    summary["runtime"] = rt.reset_index().to_dict("records")

    # ---------- 4. stress tests & ablations ----------
    if stress:
        st = stress_tests(profile, specs, split_specs, calib, models, labels, workers, grace)
        for name, (df, title, note) in st.items():
            sections.append(_save(df, out, name, title, note))
            summary[name] = df.reset_index().to_dict("records")
        _stress_figs(st, out)

    # ---------- 5. failure gallery ----------
    gal = failure_gallery(cg, sc, labels, split, profile, out)
    sections.append(_save(gal, out, "failure_gallery", "Failure gallery (worst 10 mistakes)",
                          "Plots: docs/results/failures/*.png"))

    # ---------- 6. summary file ----------
    write_summary(out, summary, sections, split, time.time() - t0)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=float), encoding="utf-8")
    print(f"[eval] {profile}/{split}: wrote {out} ({time.time() - t0:.0f} s)")
    return summary


def _pr_roc(ev: pd.DataFrame, clf, out: Path) -> None:
    from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score, roc_curve

    if not len(ev) or ev["truth"].nunique() < 2:
        return
    P = clf.predict_proba(ev)
    y = (ev["truth"] == "attack").to_numpy()
    s = P["attack"].to_numpy()
    if y.all() or not y.any():
        return
    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    p, r, _ = precision_recall_curve(y, s)
    ax[0].plot(r, p)
    ax[0].set_xlabel("recall")
    ax[0].set_ylabel("precision")
    ax[0].set_title(f"P(attack) events: AP={average_precision_score(y, s):.3f}")
    fpr, tpr, _ = roc_curve(y, s)
    ax[1].plot(fpr, tpr)
    ax[1].plot([0, 1], [0, 1], "k--", lw=0.5)
    ax[1].set_xlabel("FPR")
    ax[1].set_ylabel("TPR")
    ax[1].set_title(f"ROC AUC={roc_auc_score(y, s):.3f}")
    fig.suptitle("Attack vs rest on detected events — CAN-Guard RF (SIMULATED DATA)")
    fig.tight_layout()
    fig.savefig(out / "pr_roc_attack.png", dpi=90)
    plt.close(fig)


def _runtime(specs: list[dict], profile: str, calib: Calibration, models: dict) -> pd.DataFrame:
    from canguard.detect.analyze import analyze
    from canguard.eval.runner import frames_for

    tot_f, tot_t, n_ev, t_cls = 0, 0.0, 0, 0.0
    for s in specs:
        frames, _ = frames_for(s, profile)
        t = time.perf_counter()
        an = analyze(frames, s["duration_s"], calib)
        tot_t += time.perf_counter() - t
        tot_f += len(frames)
        if an.features:
            X = pd.DataFrame(an.features)
            t = time.perf_counter()
            models["random_forest"].predict(X)
            t_cls += time.perf_counter() - t
            n_ev += len(X)
    return pd.DataFrame({"value": {"frames_processed": tot_f, "analysis_seconds": tot_t,
                                   "frames_per_second": tot_f / max(tot_t, 1e-9),
                                   "classification_ms_per_event": 1000 * t_cls / max(n_ev, 1)}})


def _canguard_summary(res: dict, models: dict, labels: dict, split: str) -> dict:
    ev = _with_preds(res["events"], models, "canguard_rf")
    sc = M.scenario_table(ev, labels, split)
    d = M.detection_summary(sc, ev, labels, split)
    d.update(M.classification_summary(ev, split))
    d.update(M.culprit_summary(sc))
    return {k: d.get(k) for k in ("recall_all", "recall_attack", "recall_fault", "fa_per_h_normal",
                                  "macro_f1_4class", "attack_vs_fault_macro_f1", "culprit_top1_single")}


def stress_tests(profile, specs, split_specs, calib, models, labels, workers, grace) -> dict:
    out: dict = {}
    eval_specs = split_specs
    p = load_vehicle_config().vehicle
    # (a) remove each physics check (re-calibrated on validation with that check disabled)
    rows = []
    for c in CHECKS:
        keep = tuple(x for x in CHECKS if x != c)
        cal_c = calibrate(profile, specs, workers, enabled_checks=keep)
        r = run_all(eval_specs, profile, cal_c, workers, {"windows": False, "prm": {"enabled_checks": keep}})
        rows.append({"removed_check": c, **_canguard_summary(r, models, labels, split_specs[0]["split"])})
    r = run_all(eval_specs, profile, calib, workers, {"windows": False, "prm": {"use_timing": False}})
    rows.append({"removed_check": "timing (all messages)", **_canguard_summary(r, models, labels,
                                                                                split_specs[0]["split"])})
    out["ablation_checks"] = (pd.DataFrame(rows).set_index("removed_check"), "Ablation — remove one check",
                              "Each row re-calibrates thresholds on validation-normal data without that check; the "
                              "classifier is the main model.")
    sp = split_specs[0]["split"]
    # (b) missing signals / messages at inference
    rows = []
    for s in ("whl_spd_fl", "whl_spd_fr", "whl_spd_rl", "whl_spd_rr", "eng_rpm", "gear", "throttle_pct",
              "brake_press", "steer_angle", "accel_x", "yaw_rate"):
        r = run_all(eval_specs, profile, calib, workers, {"windows": False, "drop_signals": [s]})
        rows.append({"missing": s, **_canguard_summary(r, models, labels, sp)})
    for m in ("WheelSpeeds", "EngineData", "Pedals", "Steering", "Dynamics"):
        r = run_all(eval_specs, profile, calib, workers, {"windows": False, "drop_messages": [m]})
        rows.append({"missing": f"msg:{m}", **_canguard_summary(r, models, labels, sp)})
    out["missing_signals"] = (pd.DataFrame(rows).set_index("missing"), "Missing-signal robustness",
                              "Signal/message removed at inference; dependent checks are masked. Scenarios targeting "
                              "the removed signal remain in the denominator.")
    # (c) noise sweep (regenerated runs)
    rows = []
    for k in (0.5, 1.0, 1.5, 2.0, 3.0):
        r = run_all(eval_specs, profile, calib, workers, {"windows": False, "build_kw": {"sensor_noise_scale": k}})
        rows.append({"noise_scale": k, **_canguard_summary(r, models, labels, sp)})
    out["noise_sweep"] = (pd.DataFrame(rows).set_index("noise_scale"), "Sensor-noise sensitivity",
                          "Test runs regenerated with sensor noise x k; detector calibrated at x1.")
    # (d) parameter mismatch: simulator truth differs from detector's nominal parameters
    rows = []
    for name, ov in (("tyre_radius x0.94", {"tyre_radius_m": p.tyre_radius_m * 0.94}),
                     ("tyre_radius x0.97", {"tyre_radius_m": p.tyre_radius_m * 0.97}),
                     ("tyre_radius x1.03", {"tyre_radius_m": p.tyre_radius_m * 1.03}),
                     ("tyre_radius x1.06", {"tyre_radius_m": p.tyre_radius_m * 1.06}),
                     ("final_drive x0.98", {"final_drive": p.final_drive * 0.98}),
                     ("final_drive x1.02", {"final_drive": p.final_drive * 1.02})):
        r = run_all(eval_specs, profile, calib, workers, {"windows": False, "build_kw": {"param_overrides": ov}})
        rows.append({"mismatch": name, **_canguard_summary(r, models, labels, sp)})
    out["parameter_mismatch"] = (pd.DataFrame(rows).set_index("mismatch"), "Parameter mismatch",
                                 "Simulator uses perturbed parameters (ECU converts wheel speed with the true radius); "
                                 "detector keeps nominal values.")
    # (e) stealth analysis: the same A3 runs with the attacker also modelling tyre slip and spoofing pedals (A3+)
    import copy

    a3_specs = [copy.deepcopy(s) for s in split_specs if any(x["family"] == "coordinated" for x in s["scenarios"])]
    rows = []
    for variant in ("A3", "A3+ (slip-aware, pedals spoofed)"):
        specs_v = copy.deepcopy(a3_specs)
        if variant != "A3":
            for s in specs_v:
                for x in s["scenarios"]:
                    if x["family"] == "coordinated":
                        x["params"]["full_stealth"] = True
        r = run_all(specs_v, profile, calib, workers, {"windows": False})
        ev = _with_preds(r["events"], models, "canguard_rf")
        sc3 = M.scenario_table(ev, r["labels"], sp)
        sc3 = sc3[sc3["family"] == "coordinated"]
        chk = pd.Series([c for x in ev.loc[ev["truth_family"] == "coordinated", "checks"] for c in str(x).split("|")
                         if c]).value_counts()
        rows.append({"variant": variant, "n": len(sc3), "recall": sc3["detected"].mean(),
                     "classified_attack": (sc3["pred"] == "attack").mean(),
                     "ttd_median_s": sc3["ttd"].median(),
                     "checks_firing": ", ".join(f"{k}:{v}" for k, v in chk.items())})
    out["stealth_analysis"] = (pd.DataFrame(rows).set_index("variant"), "Stealth (A3) analysis",
                               "Same test runs and fake trajectories; A3+ additionally models tyre slip and spoofs "
                               "throttle/brake with the exact inverse of the detector's nominal pedal model. Only the "
                               "steering stays genuine, and the fake yaw is derived from it.")
    return out


def _stress_figs(st: dict, out: Path) -> None:
    if "noise_sweep" in st:
        df = st["noise_sweep"][0]
        fig, ax = plt.subplots(figsize=(7, 4))
        for c in ("recall_attack", "recall_fault", "attack_vs_fault_macro_f1"):
            ax.plot(df.index, df[c], marker="o", label=c)
        ax2 = ax.twinx()
        ax2.plot(df.index, df["fa_per_h_normal"], "k--", marker="x", label="FA/h (right)")
        ax.set_xlabel("sensor noise scale")
        ax.legend(loc="lower left")
        ax2.legend(loc="upper right")
        ax.set_title("Noise sweep (SIMULATED DATA)")
        fig.tight_layout()
        fig.savefig(out / "noise_sweep.png", dpi=90)
        plt.close(fig)
    if "missing_signals" in st:
        _bar(st["missing_signals"][0], "recall_all", out, "missing_signals", "Recall with one signal/message missing",
             "recall")
    if "ablation_checks" in st:
        _bar(st["ablation_checks"][0], "recall_all", out, "ablation_checks", "Recall with one check removed", "recall")


def failure_gallery(ev: pd.DataFrame, sc: pd.DataFrame, labels: dict, split: str, profile: str, out: Path,
                    n: int = 10) -> pd.DataFrame:
    from canguard.can_layer.receiver import decode_frames, resample
    from canguard.eval.runner import frames_for, load_specs

    fails = []
    missed = sc[(sc["class"] == "attack") & ~sc["detected"]].assign(kind_err="missed attack")
    a2f = sc[(sc["class"] == "attack") & (sc["pred"] == "fault")].assign(kind_err="attack called fault")
    f2a = sc[(sc["class"] == "fault") & (sc["pred"] == "attack")].assign(kind_err="fault called attack")
    b2a = sc[(sc["class"] == "benign") & sc["any_attack_pred"]].assign(kind_err="benign called attack")
    for df in (missed, a2f, f2a, b2a):
        fails.append(df.assign(_d=df["end"] - df["start"]).sort_values("_d", ascending=False).head(3))
    gal = pd.concat(fails).head(n) if fails else pd.DataFrame()
    if not len(gal):
        return pd.DataFrame({"note": ["no mistakes of the tracked kinds"]})
    fd = out / "failures"
    fd.mkdir(exist_ok=True)
    specs = {s["run_id"]: s for s in load_specs(profile)}
    rows = []
    for i, r in enumerate(gal.itertuples()):
        spec = specs[r.run_id]
        frames, _ = frames_for(spec, profile)
        g = resample(decode_frames(frames), spec["duration_s"])
        t0, t1 = max(0, r.start - 15), min(spec["duration_s"], r.end + 15)
        w = (g.t >= t0) & (g.t <= t1)
        tg = [x for x in str(r.targets).split("|") if x in g] or ["whl_spd_rl"]
        fig, ax = plt.subplots(2, 1, figsize=(9, 5), sharex=True)
        for s in tg[:4]:
            ax[0].plot(g.t[w], g[s][w], lw=0.8, label=s)
        ax[0].axvspan(r.start, r.end, color="red", alpha=0.15, label="labelled window")
        ax[0].legend(fontsize=7)
        ax[1].plot(g.t[w], g["whl_spd_rl"][w], lw=0.7, label="whl_spd_rl")
        ax[1].plot(g.t[w], g["eng_rpm"][w] / 50, lw=0.7, label="eng_rpm/50")
        ax[1].legend(fontsize=7)
        e = ev[(ev["run_id"] == r.run_id) & (ev["scenario_idx"] == r.scenario_idx)]
        for _, x in e.iterrows():
            ax[1].axvspan(x["t_on"], x["t_off"], color="orange", alpha=0.3)
        fig.suptitle(f"{r.kind_err}: {r.family} {r.level} on {r.targets} ({r.run_id}) — SIMULATED DATA", fontsize=9)
        fig.tight_layout()
        fn = f"failure_{i:02d}.png"
        fig.savefig(fd / fn, dpi=80)
        plt.close(fig)
        why = _why(r, e)
        rows.append({"rank": i, "error": r.kind_err, "run_id": r.run_id, "family": r.family, "level": r.level,
                     "targets": r.targets, "duration_s": round(r.end - r.start, 1), "plot": f"failures/{fn}",
                     "note": why})
    return pd.DataFrame(rows).set_index("rank")


def _why(r, e: pd.DataFrame) -> str:
    if r.kind_err == "missed attack":
        if r.level == "A3":
            return "coordinated attack kept wheel/engine/accel/yaw mutually consistent"
        if r.family in ("ramp", "constant_offset"):
            return "spoof magnitude/slope stayed within calibrated residual noise or was absorbed by bias tracking"
        if r.family == "replay":
            return "replayed values were physically plausible for the current driving state"
        return "physics residuals and timing stayed below calibrated thresholds"
    if not len(e):
        return ""
    x = e.iloc[0]
    return (f"checks={x.get('checks', '')}; flatness={x.get('suspect_flatness', 0):.2f}; "
            f"onset={x.get('onset_sharpness', 0):.2f}; noise_ratio={x.get('resid_noise_ratio', 0):.2f}")


def write_summary(out: Path, summary: dict, sections: list[str], split: str, seconds: float) -> None:
    hdr = [
        "# Results summary (auto-generated)",
        "",
        f"> **{SIMULATED_DATA_NOTICE}** Every number below was produced by `make eval` "
        f"(`python -m canguard.pipeline --profile {summary['profile']} eval`) on the **{split}** split.",
        "",
        f"Profile: `{summary['profile']}` · split: `{split}` · detector threshold margin (CV on validation): "
        f"{summary['calibration_margin']} · runtime {seconds:.0f} s.",
        "",
    ]
    (out / "results_summary.md").write_text("\n".join(hdr) + "\n" + "\n".join(sections), encoding="utf-8")
