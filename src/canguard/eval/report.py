"""Evaluation + report generation. Regenerates every table and figure in docs/results/.

All numbers are computed from SIMULATED data. Development runs use split="val"; the final numbers use the test
split exactly once.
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
from canguard.eval import metrics as M  # noqa: E402
from canguard.eval.runner import artifacts_dir  # noqa: E402
from canguard.utils.config import REPO_ROOT, load_yaml  # noqa: E402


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
    return {
        "timing_only": _with_preds(res["timing_events"], models, "timing_only"),
        "physics_only": _with_preds(res["events"], models, "physics_only"),
        "canguard_dt": _with_preds(res["events"], models, "canguard_dt"),
        "canguard_rf": _with_preds(res["events"], models, "canguard_rf"),
    }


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


def evaluate(profile: str, workers: int | None = None, split: str = "test", out_dir: Path | None = None) -> dict:
    t0 = time.time()
    exp = load_yaml("experiment")
    grace = exp["event_match_grace_s"]
    art = artifacts_dir(profile)
    out = Path(out_dir) if out_dir else results_dir(profile)
    out.mkdir(parents=True, exist_ok=True)
    models = joblib.load(art / "models.joblib")
    labels = json.loads((art / "labels.json").read_text(encoding="utf-8"))
    res = {"events": pd.read_parquet(art / "events.parquet"),
           "timing_events": pd.read_parquet(art / "timing_events.parquet")}
    sections: list[str] = []
    summary: dict = {"profile": profile, "split": split}

    # 1. main comparison table: four systems on the same events
    sys_ev = system_tables(res, models, labels, grace)
    main, scs = summarize(sys_ev, labels, split)
    cols = ["recall_all", "recall_attack", "recall_fault", "event_precision", "f1_detection", "fa_per_h_normal",
            "ttd_median_s", "macro_f1_4class", "attack_vs_fault_macro_f1", "culprit_top1_single"]
    main = main[[c for c in cols if c in main.columns]]
    sections.append(_save(main, out, "main_results", f"Main results ({split} split)",
                          "Recall is per labelled fault/attack scenario; fa_per_h_normal counts unmatched events on "
                          "normal runs; culprit_top1_single = suspect signal correct on detected single-signal "
                          "scenarios. physics_only, canguard_dt and canguard_rf share one detector and differ only "
                          "in classification; timing_only looks at CAN protocol anomalies only."))
    summary["main"] = main.reset_index().to_dict("records")
    cg, sc = sys_ev["canguard_rf"], scs["canguard_rf"]

    # 2. confusion matrix
    cm = M.confusion(cg, split)
    sections.append(_save(cm, out, "confusion_canguard_rf", "Confusion matrix: CAN-Guard (random forest), events"))
    _confusion_png(cm, out, "confusion_canguard_rf", "CAN-Guard RF event confusion")

    # 3. per-family breakdown
    fam = M.per_family(sc).set_index(["class", "family"])
    sections.append(_save(fam, out, "per_family_canguard_rf", "Per-family breakdown: CAN-Guard RF"))

    # 4. time to detect + PR/ROC figures
    fig, ax = plt.subplots(figsize=(7, 4))
    for cls in ("attack", "fault"):
        x = sc.loc[(sc["class"] == cls) & sc["detected"], "ttd"].clip(lower=0)
        if len(x):
            ax.hist(x, bins=40, alpha=0.6, label=cls)
    ax.set_xlabel("time to detect [s]")
    ax.set_title("Time to detect: CAN-Guard (SIMULATED DATA)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / "time_to_detect.png", dpi=90)
    plt.close(fig)
    _pr_roc(cg[cg["split"] == split], models["random_forest"], out)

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


def write_summary(out: Path, summary: dict, sections: list[str], split: str, seconds: float) -> None:
    hdr = [
        "# Results summary (auto-generated)",
        "",
        f"> **{SIMULATED_DATA_NOTICE}** Every number below was produced by `make eval` "
        f"(`python -m canguard.pipeline --profile {summary['profile']} eval`) on the **{split}** split.",
        "",
        f"Profile: `{summary['profile']}` · split: `{split}` · runtime {seconds:.0f} s.",
        "",
    ]
    (out / "results_summary.md").write_text("\n".join(hdr) + "\n" + "\n".join(sections), encoding="utf-8")
