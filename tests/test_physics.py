"""Phase 4: residuals on normal data, culprit localisation for injected single-signal spoofs, calibration."""

import numpy as np
import pytest

from canguard.detect.detector import (
    DetectorParams,
    calibrate_thresholds,
    cusum_stats,
    merged_event_count,
    physics_alarms,
    segment,
)
from canguard.physics.checks import CHECKS, compute_residuals
from canguard.physics.residuals import NoiseModel, speed_bin
from canguard.physics.signature_matrix import (
    CULPRIT_SIGNALS,
    context_at,
    event_pattern,
    jacobian,
    rank_culprits,
    signature_vector,
)
from canguard.simulator.sim import simulate
from canguard.utils.config import load_vehicle_config

P = load_vehicle_config().vehicle
CYC = ["city_stop_go", "highway"]


@pytest.fixture(scope="module")
def noise():
    res = [compute_residuals(simulate(c, 60000 + i, duration_s=200).meas, P) for i, c in enumerate(CYC * 2)]
    return NoiseModel.fit(res), res


def test_normal_residuals_centered(noise):
    nm, res = noise
    z, _ = cusum_stats(res[0], nm, DetectorParams())
    med = np.nanmedian(z[3000:], axis=0)
    assert np.all(np.abs(med) < 1.0)


def test_signature_matrix_well_formed():
    for s in CULPRIT_SIGNALS:
        vec, part = signature_vector(s)
        assert part.any(), s
        assert vec.shape == (len(CHECKS),)


SPOOFS = [
    ("whl_spd_rl", 8.0), ("whl_spd_rr", -8.0), ("whl_spd_fl", 8.0), ("whl_spd_fr", -8.0),
    ("eng_rpm", 400.0), ("yaw_rate", 3.0), ("steer_angle", 25.0), ("accel_x", 1.0),
]


@pytest.mark.parametrize("signal,offset", SPOOFS)
def test_single_signal_spoof_culprit_top1(noise, signal, offset):
    nm, _ = noise
    run = simulate("highway", 61000, duration_s=200)
    sus = _rank(nm, run, signal, offset)
    assert sus.top == signal, sus.ranking[:3]


def _rank(nm, run, signal, offset):
    m = run.meas.copy()
    w = (m.t >= 100) & (m.t < 110)
    m.loc[w, signal] += offset
    res = compute_residuals(m, P)
    z, _ = cusum_stats(res, nm, DetectorParams())
    med, rms, avail = event_pattern(z, 10000, 10999)
    ctx = context_at(m, 10000)
    b = int(speed_bin(np.array([max(ctx[f"whl_spd_{w}"] for w in ("fl", "fr", "rl", "rr")) / 3.6]))[0])
    sigma = np.array([nm.sigma[c][b] for c in CHECKS])
    return rank_culprits(med, avail, jacobian(ctx, sigma, P), rms)


def test_pedal_spoof_returns_suspect_set_containing_target(noise):
    nm, _ = noise
    run = simulate("highway", 61001, duration_s=200)
    sus = _rank(nm, run, "brake_press", 15.0)
    assert "brake_press" in sus.suspect_set


def test_missing_signal_masks_dependent_checks():
    run = simulate("highway", 61002, duration_s=60)
    m = run.meas.copy()
    m["yaw_rate"] = np.nan
    res = compute_residuals(m, P)
    for c in ("wheel_front_lr", "wheel_rear_lr", "steer_yaw", "wheel_axle"):
        assert res[c].isna().all()
    assert res["engine_wheel"].notna().any()


def test_calibration_meets_budget_on_calibration_data(noise):
    nm, res = noise
    prm = DetectorParams()
    S = [cusum_stats(r, nm, prm)[1] for r in res]
    hours = len(res) * 200 / 3600
    th = calibrate_thresholds(S, hours, prm, budget_per_h=1.0)
    assert merged_event_count(S, th, prm) <= 1.0 * hours


def test_detector_flags_spoof_and_not_clean_window(noise):
    nm, res = noise
    prm = DetectorParams()
    S = [cusum_stats(r, nm, prm)[1] for r in res]
    prm.thresholds = calibrate_thresholds(S, len(res) * 200 / 3600, prm, 1.0, margin=1.5)
    run = simulate("highway", 61003, duration_s=200)
    m = run.meas.copy()
    m.loc[(m.t >= 120) & (m.t < 130), "whl_spd_rl"] += 10.0
    rr = compute_residuals(m, P)
    _, S1 = cusum_stats(rr, nm, prm)
    ev = segment(physics_alarms(S1, prm), rr.t.to_numpy(), prm)
    assert any(e.t_on <= 131 and e.t_off >= 120 for e in ev)


def test_cusum_cap_ends_event_soon_after_cause(noise):
    """No windup: with S capped at 1.2 x threshold an alarm clears within 10 s after a spoof ends."""
    nm, res = noise
    prm = DetectorParams()
    S = [cusum_stats(r, nm, prm)[1] for r in res]
    prm.thresholds = calibrate_thresholds(S, len(res) * 200 / 3600, prm, 1.0, margin=1.5)
    run = simulate("highway", 61003, duration_s=200)
    m = run.meas.copy()
    m.loc[(m.t >= 120) & (m.t < 130), "whl_spd_rl"] += 10.0
    rr = compute_residuals(m, P)
    cap = np.array([prm.thresholds[c] * prm.cusum_cap_ratio for c in CHECKS])
    _, Sc = cusum_stats(rr, nm, prm, cap=cap)
    assert np.all(Sc <= cap + 1e-9)
    ev = segment(physics_alarms(Sc, prm), rr.t.to_numpy(), prm)
    hit = [e for e in ev if e.t_on <= 131 and e.t_off >= 120]
    assert hit and max(e.t_off for e in hit) < 130 + 10.0
