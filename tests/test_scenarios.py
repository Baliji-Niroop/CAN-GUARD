"""Phase 5: injector determinism, protocol tell-tales per attacker level, fault semantics, labels and manifest."""

import hashlib

import numpy as np
import pandas as pd
import pytest

from canguard.can_layer.receiver import decode_frames, resample, timing_stats
from canguard.scenarios.benign import BENIGN_FAMILIES
from canguard.scenarios.labeler import (
    ATTACK_FAMILIES,
    FAULT_FAMILIES,
    build_run,
    manifest_rows,
    plan_dataset,
)


def _spec(kind, family, scen=None, benign=None, cycle="arterial", seed=62000, duration=120.0):
    s = {"run_id": f"t_{family}_{seed}", "split": "test", "seed": seed, "cycle": cycle, "duration_s": duration,
         "kind": kind, "family": family, "scenarios": scen or [], "benign_params": None}
    if benign:
        s["benign_family"] = benign
    return s


def _sha(df):
    return hashlib.sha256(pd.util.hash_pandas_object(df, index=False).to_numpy().tobytes()).hexdigest()


def _timing(br):
    return timing_stats(decode_frames(br.frames), br.spec["duration_s"])


def test_plan_is_deterministic_and_balanced():
    a, b = plan_dataset("full"), plan_dataset("full")
    assert a == b
    fams = [s["family"] for s in a if s["kind"] != "normal"]
    for f in (*ATTACK_FAMILIES, *FAULT_FAMILIES, *BENIGN_FAMILIES):
        assert 60 <= fams.count(f) <= 70, f
    assert sum(s["kind"] == "normal" for s in a) == 300


def test_split_seeds_disjoint():
    specs = plan_dataset("full")
    by = {sp: {s["seed"] for s in specs if s["split"] == sp} for sp in ("train", "val", "test")}
    assert not (by["train"] & by["val"]) and not (by["train"] & by["test"]) and not (by["val"] & by["test"])
    assert min(by["test"]) >= 31000  # D-024


@pytest.mark.parametrize("idx", [300, 333, 512])
def test_build_run_deterministic(idx):
    spec = plan_dataset("full")[idx]
    assert _sha(build_run(spec).frames) == _sha(build_run(spec).frames)


def _attack(family, level, targets, params, start=50.0, end=70.0):
    return {"class": "attack", "family": family, "targets": targets, "start": start, "end": end,
            "attacker_level": level, "params": params}


def test_a1_injection_breaks_counters_a2_does_not():
    a1 = build_run(_spec("attack", "constant_offset",
                         [_attack("constant_offset", "A1", ["eng_rpm"], {"offset": 800.0, "bad_crc_prob": 0.7})]))
    a2 = build_run(_spec("attack", "constant_offset",
                         [_attack("constant_offset", "A2", ["eng_rpm"], {"offset": 800.0})]))
    t1, t2 = _timing(a1), _timing(a2)
    w = (t1.t >= 50) & (t1.t < 70)
    assert t1.loc[w, "EngineData_cnt_err"].sum() + t1.loc[w, "EngineData_crc_err"].sum() > 50
    assert t1.loc[w, "EngineData_rate"].mean() > 1.7
    assert t2["EngineData_cnt_err"].sum() == 0 and t2["EngineData_crc_err"].sum() == 0
    g2 = resample(decode_frames(a2.frames), 120.0)
    gw = (g2.t > 52) & (g2.t < 68)
    assert np.median(g2.loc[gw, "eng_rpm"] - a2.meas.loc[gw, "eng_rpm"]) == pytest.approx(800, abs=5)


def test_suspension_silences_message():
    br = build_run(_spec("attack", "suspension",
                         [_attack("suspension", "A2", ["steer_angle"], {"message": "Steering"})]))
    ts = _timing(br)
    w = (ts.t >= 51) & (ts.t < 69)
    assert ts.loc[w, "Steering_rate"].max() == 0
    assert ts.loc[w, "WheelSpeeds_rate"].min() > 0.5


def test_flooding_raises_rate():
    br = build_run(_spec("attack", "flooding",
                         [_attack("flooding", "A1", ["accel_x", "yaw_rate"], {"message": "Dynamics",
                                                                             "rate_multiplier": 5.0})]))
    ts = _timing(br)
    w = (ts.t >= 51) & (ts.t < 69)
    assert ts.loc[w, "Dynamics_rate"].mean() > 3.5


def test_a2_replay_reproduces_earlier_values():
    br = build_run(_spec("attack", "replay", [_attack("replay", "A2", ["steer_angle"],
                                                      {"message": "Steering", "lag_s": 30.0})]))
    g = resample(decode_frames(br.frames), 120.0)
    w = (g.t > 55) & (g.t < 65)
    lagged = br.meas["steer_angle"].to_numpy()[np.flatnonzero(w) - 3000]
    assert np.median(np.abs(g.loc[w, "steer_angle"].to_numpy() - lagged)) < 1.0


def test_fault_keeps_protocol_clean_and_stuck_value():
    sc = {"class": "fault", "family": "stuck_at", "targets": ["whl_spd_rl"], "start": 50.0, "end": 70.0,
          "attacker_level": None, "params": {"tiny_noise": False}}
    br = build_run(_spec("fault", "stuck_at", [sc]))
    ts = _timing(br)
    assert ts.filter(like="_cnt_err").to_numpy().sum() == 0
    assert ts.filter(like="_crc_err").to_numpy().sum() == 0
    w = (br.meas.t >= 50) & (br.meas.t < 70)
    assert br.meas.loc[w, "whl_spd_rl"].nunique() == 1


def test_coordinated_attack_keeps_wheels_consistent():
    sc = _attack("coordinated", "A3", ["whl_spd_fl", "whl_spd_fr", "whl_spd_rl", "whl_spd_rr", "eng_rpm",
                                       "accel_x", "yaw_rate"],
                 {"fake_speed_change_kph": -30.0, "fake_accel_mps2": 2.0}, 50.0, 80.0)
    br = build_run(_spec("attack", "coordinated", [sc], cycle="highway"))
    g = resample(decode_frames(br.frames), 120.0)
    w = (g.t > 62) & (g.t < 70)
    # spoofed speed is ~30 km/h below genuine, all four wheels agree
    assert (br.meas.loc[w, "whl_spd_rl"] - g.loc[w, "whl_spd_rl"]).median() > 20
    assert (g.loc[w, "whl_spd_fl"] - g.loc[w, "whl_spd_rl"]).abs().median() < 1.0
    assert _timing(br).filter(like="_cnt_err").to_numpy().sum() == 0


@pytest.mark.parametrize("fam", BENIGN_FAMILIES)
def test_benign_runs_have_labels(fam):
    br = build_run(_spec("benign", fam, benign=fam, cycle="arterial", seed=62100, duration=200.0))
    if fam in ("abs_braking",):  # may legitimately not trigger at arterial speeds
        return
    assert br.labels["scenarios"], fam
    assert all(s["class"] == "benign" for s in br.labels["scenarios"])


def test_manifest_rows_and_label_schema():
    spec = plan_dataset("quick")[20]
    br = build_run(spec)
    lab = br.labels
    for k in ("run_id", "seed", "cycle", "duration_s", "scenarios", "config_hash", "simulated"):
        assert k in lab
    rows = manifest_rows(lab)
    assert rows and all(r["run_id"] == lab["run_id"] for r in rows)
    for s in lab["scenarios"]:
        assert s["class"] in ("fault", "attack", "benign")
        assert s["start"] < s["end"]
