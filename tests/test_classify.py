"""Phase 6: end-to-end inference, features, rules, baselines, explanation, and leakage guards."""

import numpy as np
import pandas as pd
import pytest

from canguard.classify.baselines import timing_only_class
from canguard.classify.explain import explain
from canguard.classify.features import _replay_similarity
from canguard.classify.model import EventClassifier, feature_columns
from canguard.classify.rules import rules_class
from canguard.detect.analyze import analyze
from canguard.eval.matching import match_event, truth_of
from canguard.eval.runner import artifacts_dir, calibrate, fit_models, load_specs, process_spec
from canguard.scenarios.labeler import build_run, data_dir
from canguard.utils.config import load_yaml

QUICK = data_dir("quick").exists() and (data_dir("quick") / "manifest.csv").exists()
pytestmark = pytest.mark.skipif(not QUICK, reason="run `python -m canguard.pipeline --profile quick data` first")


@pytest.fixture(scope="module")
def calib():
    return calibrate("quick", load_specs("quick"), workers=2)


def _attack_spec():
    return {"run_id": "t_cls_1", "split": "test", "seed": 63000, "cycle": "highway", "duration_s": 120.0,
            "kind": "attack", "family": "constant_offset", "benign_params": None,
            "scenarios": [{"class": "attack", "family": "constant_offset", "targets": ["whl_spd_rl"],
                           "start": 60.0, "end": 80.0, "attacker_level": "A2", "params": {"offset": 15.0}}]}


def test_end_to_end_inference_outputs_verdict(calib):
    from canguard.infer import verdicts

    spec = _attack_spec()
    br = build_run(spec)
    an = analyze(br.frames, 120.0, calib)
    assert an.events, "spoof should be detected"
    hit = [e for e in an.events if e.t_on <= 82 and e.t_off >= 60]
    assert hit
    k = an.events.index(hit[0])
    assert an.suspects[k].top == "whl_spd_rl"
    # train a tiny model on quick events to exercise the verdict path
    res = [process_spec((s, "quick", calib, {"windows": False})) for s in load_specs("quick")[:25]]
    ev = pd.DataFrame([r for x in res for r in x["events"]])
    ev["split"] = "train"
    clf = EventClassifier("decision_tree", {"max_depth": 4}).fit(ev, None)
    out = verdicts(an, {"random_forest": clf})
    v = out[k]
    assert v["verdict"] in ("normal", "fault", "attack", "benign_disturbance")
    assert 0.0 <= v["confidence"] <= 1.0
    assert v["culprit"] == "whl_spd_rl"
    assert "Rear-left wheel speed" in v["explanation"]


def test_replay_similarity_detects_copy():
    rng = np.random.default_rng(0)
    x = np.cumsum(rng.normal(0, 1, 3000))
    y = x.copy()
    y[2000:2400] = x[500:900] + (x[1999] - x[499])
    assert _replay_similarity(y, 2000, 2399) > 0.95
    assert _replay_similarity(x, 2000, 2399) < 0.5


def test_rules_and_timing_rules():
    assert rules_class({"crc_errors": 3}) == "attack"
    assert rules_class({"suspect_flatness": 1.0, "exact_zero_frac": 0.0}) == "fault"
    assert rules_class({"brake_max": 100, "chk_wheel_axle": 1}) == "benign_disturbance"
    assert timing_only_class({"counter_errors": 1}) == "attack"
    assert timing_only_class({"gap_max": 10}) == "fault"


def test_explanation_template():
    txt = explain("whl_spd_rl", "fault", 0.87, {"suspect_flatness": 1.0, "duration": 4.2, "n_checks": 2,
                                                  "peak_z": 30})
    assert txt.startswith("Rear-left wheel speed looks like a sensor fault (stuck-at)")
    assert "counters and timing normal" in txt and "0.87" in txt


def test_matching_and_truth():
    scen = [{"class": "attack", "start": 10.0, "end": 20.0, "family": "x", "targets": []}]
    assert match_event(19.0, 21.0, scen, 2.0) == 0
    assert match_event(21.5, 22.0, scen, 2.0) == 0  # within grace
    assert match_event(30.0, 31.0, scen, 2.0) == -1
    assert match_event(22.0, 23.0, scen, 2.0) == -1  # touching the grace boundary is not an overlap
    assert truth_of(-1, scen) == "normal"


def test_no_leakage_splits_disjoint_and_models_trained_on_train_only():
    specs = load_specs("quick")
    ids = {sp: {s["run_id"] for s in specs if s["split"] == sp} for sp in ("train", "val", "test")}
    assert not (ids["train"] & ids["val"]) and not (ids["train"] & ids["test"]) and not (ids["val"] & ids["test"])
    # fit_models must only see train rows for fitting: poison val/test truth and check the tree is unchanged
    ev = pd.DataFrame({"split": ["train"] * 40 + ["val"] * 20 + ["test"] * 20,
                       "truth_family": [""] * 80,
                       "duration": np.r_[np.zeros(20), np.ones(20), np.zeros(10), np.ones(10), np.zeros(10), np.ones(10)],
                       "truth": ["fault"] * 20 + ["attack"] * 20 + ["fault"] * 10 + ["attack"] * 10
                       + ["attack"] * 10 + ["fault"] * 10})
    m = fit_models(ev, load_yaml("experiment"))
    assert feature_columns(ev) == ["duration"]
    pred, _ = m["decision_tree"].predict(pd.DataFrame({"duration": [0.0, 1.0], "seed": [1, 2]}))
    assert list(pred) == ["fault", "attack"]  # test rows (inverted labels) did not influence training


def test_feature_columns_ignore_unapproved_numeric_metadata():
    df = pd.DataFrame({"duration": [1.0], "seed": [7], "run_idx": [3]})
    assert feature_columns(df) == ["duration"]


def test_artifacts_written_by_quick_train():
    d = artifacts_dir("quick")
    if not (d / "models.joblib").exists():
        pytest.skip("quick train not run")
    import joblib

    models = joblib.load(d / "models.joblib")
    assert set(models) == {"decision_tree", "random_forest"}


def test_timing_alarms_are_causal():
    import pandas as pd

    from canguard.can_layer.messages import load_can_config
    from canguard.detect.detector import DetectorParams, timing_alarms

    cfg = load_can_config()
    nb = 20
    ts = {}
    for m in cfg.messages:
        ts[f"{m.name}_rate"] = np.ones(nb)
        ts[f"{m.name}_crc_err"] = np.zeros(nb)
        ts[f"{m.name}_cnt_err"] = np.zeros(nb)
        ts[f"{m.name}_gap"] = np.zeros(nb)
    name = cfg.messages[0].name
    ts[f"{name}_crc_err"][5] = 1  # bin 5 covers 0.5-0.6 s
    a = timing_alarms(pd.DataFrame(ts), nb * 10, DetectorParams(), cfg)[name].to_numpy()
    assert a.any() and np.flatnonzero(a)[0] >= 60  # alarm cannot precede the end of the bin


def test_feature_set_is_pinned():
    from canguard.classify.model import FEATURE_COLUMNS

    d = artifacts_dir("quick")
    if not (d / "events.parquet").exists():
        pytest.skip("quick train not run")
    assert tuple(feature_columns(pd.read_parquet(d / "events.parquet"))) == FEATURE_COLUMNS
