"""Audit fix: metrics module tests on hand-computed toy data."""

import numpy as np
import pandas as pd
import pytest

from canguard.eval import metrics as M

LABELS = {
    "r_norm": {"split": "test", "kind": "normal", "cycle": "highway", "duration_s": 3600.0, "scenarios": []},
    "r_att": {"split": "test", "kind": "attack", "cycle": "highway", "duration_s": 100.0, "scenarios": [
        {"class": "attack", "family": "step", "targets": ["whl_spd_rl"], "start": 30.0, "end": 40.0,
         "attacker_level": "A2"}]},
    "r_flt": {"split": "test", "kind": "fault", "cycle": "city", "duration_s": 100.0, "scenarios": [
        {"class": "fault", "family": "stuck_at", "targets": ["eng_rpm"], "start": 50.0, "end": 60.0,
         "attacker_level": None}]},
    "r_ben": {"split": "test", "kind": "benign", "cycle": "city", "duration_s": 100.0, "scenarios": [
        {"class": "benign", "family": "abs_braking", "targets": [], "start": 20.0, "end": 22.0,
         "attacker_level": None}]},
    "r_val": {"split": "val", "kind": "normal", "cycle": "city", "duration_s": 100.0, "scenarios": []},
}
EV = pd.DataFrame([
    # run, split, t_on, t_off, scenario_idx, truth, pred, top, set, top3
    ("r_norm", "test", 100.0, 101.0, -1, "normal", "fault", "eng_rpm", "eng_rpm", "eng_rpm"),
    ("r_att", "test", 31.0, 35.0, 0, "attack", "attack", "whl_spd_rl", "whl_spd_rl", "whl_spd_rl|whl_spd_rr"),
    ("r_att", "test", 36.0, 38.0, 0, "attack", "fault", "whl_spd_rr", "whl_spd_rr", "whl_spd_rr"),
    ("r_ben", "test", 20.5, 21.0, 0, "benign_disturbance", "attack", "accel_x", "accel_x", "accel_x"),
    ("r_val", "val", 10.0, 11.0, -1, "normal", "attack", "eng_rpm", "eng_rpm", "eng_rpm"),
], columns=["run_id", "split", "t_on", "t_off", "scenario_idx", "truth", "pred", "top_suspect", "suspect_set",
            "suspects"])


def test_scenario_table_detection_ttd_and_culprit():
    sc = M.scenario_table(EV, LABELS, "test").set_index("run_id")
    assert bool(sc.loc["r_att", "detected"]) and sc.loc["r_att", "ttd"] == pytest.approx(1.0)
    assert sc.loc["r_att", "pred"] == "attack"  # earliest matched event decides
    assert sc.loc["r_att", "culprit_top1"]
    assert not bool(sc.loc["r_flt", "detected"]) and sc.loc["r_flt", "pred"] == "missed"
    assert bool(sc.loc["r_ben", "any_attack_pred"])
    assert "r_val" not in sc.index


def test_false_alarms_per_hour_counts_only_normal_runs_of_split():
    rate, n, hours = M.false_alarms_per_hour(EV, LABELS, "test")
    assert (n, hours, rate) == (1, 1.0, 1.0)


def test_detection_summary_values():
    sc = M.scenario_table(EV, LABELS, "test")
    d = M.detection_summary(sc, EV, LABELS, "test")
    assert d["recall_all"] == pytest.approx(0.5)  # attack detected, fault missed (benign excluded)
    assert d["recall_attack"] == 1.0 and d["recall_fault"] == 0.0
    assert d["event_precision"] == pytest.approx(3 / 4)


def test_classification_summary_and_confusion():
    c = M.classification_summary(EV, "test")
    assert c["n_events"] == 4 and c["n_attack_fault_events"] == 2
    cm = M.confusion(EV, "test")
    assert cm.loc["true_attack", "pred_attack"] == 1 and cm.loc["true_attack", "pred_fault"] == 1
    assert cm.to_numpy().sum() == 4


def test_benign_summary_and_culprit_summary():
    sc = M.scenario_table(EV, LABELS, "test")
    b = M.benign_summary(sc, EV, LABELS, "test").set_index("family")
    assert b.loc["abs_braking", "attack_classified_rate"] == 1.0
    cs = M.culprit_summary(sc)
    assert cs["n_single"] == 1 and cs["culprit_top1_single"] == 1.0
    pf = M.per_family(sc)
    assert set(pf["family"]) == {"step", "stuck_at"}
    assert np.isclose(pf.set_index("family").loc["step", "recall"], 1.0)


def test_empty_event_table_gives_empty_summaries():
    ev = pd.DataFrame([])
    assert M.classification_summary(ev, "test")["n_events"] == 0
    assert (M.confusion(ev, "test").to_numpy() == 0).all()
