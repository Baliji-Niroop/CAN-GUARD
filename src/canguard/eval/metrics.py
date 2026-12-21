"""Metrics. Inputs are per-system event tables with columns
run_id, split, kind, t_on, t_off, pred, confidence, scenario_idx, truth, [top_suspect, suspect_set, suspects]."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, f1_score

CLASSES = ["normal", "fault", "attack", "benign_disturbance"]


def scenario_table(ev: pd.DataFrame, labels: dict, split: str) -> pd.DataFrame:
    """One row per labelled scenario in `split`: detected, time to detect, predicted class, culprit correctness."""
    rows = []
    by_run = {rid: g for rid, g in ev.groupby("run_id")} if len(ev) else {}
    for rid, lab in labels.items():
        if lab["split"] != split:
            continue
        g = by_run.get(rid)
        for k, s in enumerate(lab["scenarios"]):
            m = g[g["scenario_idx"] == k].sort_values("t_on") if g is not None else pd.DataFrame()
            det = len(m) > 0
            first = m.iloc[0] if det else None
            targets = set(s["targets"])
            r = {"run_id": rid, "scenario_idx": k, "class": s["class"], "family": s["family"],
                 "level": s["attacker_level"] or "", "targets": "|".join(s["targets"]), "cycle": lab["cycle"],
                 "start": s["start"], "end": s["end"], "detected": det,
                 "ttd": float(first["t_on"] - s["start"]) if det else np.nan,
                 "pred": first["pred"] if det else "missed",
                 "any_attack_pred": bool((m["pred"] == "attack").any()) if det else False}
            if det and "top_suspect" in m and targets:
                tops = [str(x) for x in m["top_suspect"]]
                sets = [set(str(x).split("|")) for x in m["suspect_set"]]
                top3 = [set(str(x).split("|")) for x in m["suspects"]]
                r["culprit_top1"] = tops[0] in targets
                r["culprit_top3"] = bool(top3[0] & targets)
                r["culprit_set"] = bool(sets[0] & targets)
                r["culprit_set_size"] = len(sets[0])
            rows.append(r)
    return pd.DataFrame(rows)


def false_alarms_per_hour(ev: pd.DataFrame, labels: dict, split: str, kind: str = "normal") -> tuple[float, int, float]:
    runs = [rid for rid, lab in labels.items() if lab["split"] == split and lab["kind"] == kind]
    hours = sum(labels[r]["duration_s"] for r in runs) / 3600
    n = int(((ev["run_id"].isin(runs)) & (ev["truth"] == "normal")).sum()) if len(ev) else 0
    return (n / hours if hours else np.nan), n, hours


def detection_summary(sc: pd.DataFrame, ev: pd.DataFrame, labels: dict, split: str) -> dict:
    nb = sc[sc["class"] != "benign"]
    e = ev[ev["split"] == split] if len(ev) else ev
    fa, n_fa, h = false_alarms_per_hour(ev, labels, split, "normal")
    attack = nb[nb["class"] == "attack"]
    fault = nb[nb["class"] == "fault"]
    out = {
        "recall_all": nb["detected"].mean(), "recall_attack": attack["detected"].mean(),
        "recall_fault": fault["detected"].mean(),
        "event_precision": float((e["truth"] != "normal").mean()) if len(e) else np.nan,
        "fa_per_h_normal": fa, "fa_events_normal": n_fa, "normal_hours": h,
        "ttd_median_s": float(np.nanmedian(nb["ttd"])) if nb["detected"].any() else np.nan,
        "ttd_p95_s": float(np.nanpercentile(nb["ttd"].dropna(), 95)) if nb["detected"].any() else np.nan,
    }
    rp = out["recall_all"]
    pr = out["event_precision"]
    out["f1_detection"] = 2 * rp * pr / (rp + pr) if rp + pr > 0 else 0.0
    return out


def classification_summary(ev: pd.DataFrame, split: str) -> dict:
    e = ev[ev["split"] == split] if len(ev) else ev
    if not len(e):
        return {"macro_f1_4class": np.nan, "attack_vs_fault_macro_f1": np.nan, "n_events": 0}
    out = {"macro_f1_4class": f1_score(e["truth"], e["pred"], labels=CLASSES, average="macro", zero_division=0),
           "n_events": len(e)}
    af = e[e["truth"].isin(["fault", "attack"])]
    out["attack_vs_fault_macro_f1"] = f1_score(af["truth"], af["pred"], labels=["fault", "attack"],
                                               average="macro", zero_division=0) if len(af) else np.nan
    out["n_attack_fault_events"] = len(af)
    return out


def confusion(ev: pd.DataFrame, split: str) -> pd.DataFrame:
    e = ev[ev["split"] == split] if len(ev) else ev
    if len(e):
        cm = confusion_matrix(e["truth"], e["pred"], labels=CLASSES)
    else:
        cm = np.zeros((len(CLASSES), len(CLASSES)), dtype=int)
    return pd.DataFrame(cm, index=[f"true_{c}" for c in CLASSES], columns=[f"pred_{c}" for c in CLASSES])


def benign_summary(sc: pd.DataFrame, ev: pd.DataFrame, labels: dict, split: str) -> pd.DataFrame:
    """Per benign family: fraction of benign scenarios with any event classified `attack`, plus alarm rate."""
    b = sc[sc["class"] == "benign"]
    rows = []
    for fam, g in b.groupby("family"):
        runs = g["run_id"].unique()
        rows.append({"family": fam, "n_scenarios": len(g), "n_runs": len(runs),
                     "alarm_rate": g["detected"].mean(), "attack_classified_rate": g["any_attack_pred"].mean()})
    # benign-runs-level: share of benign runs with at least one attack-classified event anywhere
    br = [rid for rid, lab in labels.items() if lab["split"] == split and lab["kind"] == "benign"]
    e = ev[ev["run_id"].isin(br)] if len(ev) else ev
    rows.append({"family": "ALL (run level)", "n_scenarios": len(b), "n_runs": len(br),
                 "alarm_rate": float(e["run_id"].nunique() / max(len(br), 1)) if len(e) else 0.0,
                 "attack_classified_rate": float(e.loc[e["pred"] == "attack", "run_id"].nunique() / max(len(br), 1))
                 if len(e) else 0.0})
    return pd.DataFrame(rows)


def per_family(sc: pd.DataFrame) -> pd.DataFrame:
    nb = sc[sc["class"] != "benign"].copy()
    nb["correct_class"] = nb["pred"] == nb["class"]
    agg = {"detected": "mean", "ttd": "median", "correct_class": "mean", "run_id": "count"}
    if "culprit_top1" in nb:
        agg.update({"culprit_top1": "mean", "culprit_top3": "mean", "culprit_set": "mean"})
    g = nb.groupby(["class", "family"]).agg(agg).rename(columns={"run_id": "n", "detected": "recall",
                                                                 "correct_class": "class_acc_all"})
    return g.reset_index()


def culprit_summary(sc: pd.DataFrame) -> dict:
    if "culprit_top1" not in sc:
        return {}
    d = sc[(sc["class"] != "benign") & sc["detected"] & sc["culprit_top1"].notna()]
    single = d[~d["targets"].str.contains(r"\|")]
    return {"culprit_top1_single": single["culprit_top1"].mean(), "culprit_top3_single": single["culprit_top3"].mean(),
            "culprit_set_single": single["culprit_set"].mean(), "n_single": len(single),
            "mean_set_size": single["culprit_set_size"].mean()}
