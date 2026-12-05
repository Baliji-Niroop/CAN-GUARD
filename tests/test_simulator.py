"""Phase 2: vehicle relations, analytical sanity cases, simulator consistency and benign disturbances."""

import numpy as np
import pytest

from canguard.simulator.cycles import CYCLES, generate_cycle
from canguard.simulator.sim import SIGNALS, BenignSpec, simulate
from canguard.simulator.vehicle import (
    delta_for_yaw,
    rpm_from_speed,
    speed_from_rpm,
    wheel_speeds,
    yaw_rate_ss,
)
from canguard.utils.config import load_vehicle_config

CFG = load_vehicle_config()
P = CFG.vehicle


def test_engine_to_wheel_reference_value():
    # 5th gear at 100 km/h -> ~2940 rpm (docs/design/04 §3.1)
    n = rpm_from_speed(100 / 3.6, 5, P)
    assert n == pytest.approx(2940, abs=10)


def test_engine_to_wheel_roundtrip_all_gears():
    for g in range(1, 6):
        v = 12.3
        assert speed_from_rpm(rpm_from_speed(v, g, P), g, P) == pytest.approx(v)


def test_neutral_has_no_relation():
    assert np.isnan(rpm_from_speed(10.0, 0, P))


def test_constant_speed_straight_line():
    fl, fr, rl, rr = wheel_speeds(20.0, 0.0, P)
    assert fl == fr == rl == rr == pytest.approx(20.0)


def test_steady_state_circle():
    v, radius = 10.0, 50.0
    yaw = v / radius
    fl, fr, rl, rr = wheel_speeds(v, yaw, P)
    assert rr - rl == pytest.approx(yaw * P.track_rear_m)
    assert fr - fl == pytest.approx(yaw * P.track_front_m, rel=0.02)  # first order on the front axle
    assert (fl + fr) / 2 > (rl + rr) / 2  # front axle travels a larger radius
    # delta = L/R + K_us * a_y / g
    delta = delta_for_yaw(v, yaw, P)
    assert delta == pytest.approx(P.wheelbase_m / radius + P.understeer_gradient * v**2 / (9.81 * radius))
    assert yaw_rate_ss(v, delta, P) == pytest.approx(yaw)


def test_positive_yaw_is_left_turn():
    fl, fr, rl, rr = wheel_speeds(10.0, 0.2, P)
    assert rr > rl and fr > fl  # right (outer) wheels faster in a left turn


@pytest.mark.parametrize("kind", CYCLES)
def test_cycle_generator_deterministic(kind):
    a = generate_cycle(kind, 200, 5)
    b = generate_cycle(kind, 200, 5)
    np.testing.assert_array_equal(a.v_target, b.v_target)
    assert [e.t_start for e in a.events] == [e.t_start for e in b.events]
    assert a.v_target.min() >= 0


def test_simulation_deterministic():
    a = simulate("city_stop_go", 3, CFG, 120)
    b = simulate("city_stop_go", 3, CFG, 120)
    for s in SIGNALS:
        np.testing.assert_array_equal(a.meas[s].to_numpy(), b.meas[s].to_numpy())


@pytest.mark.parametrize("kind", ["city_stop_go", "arterial", "highway", "wltc_like"])
def test_normal_runs_physically_consistent(kind):
    run = simulate(kind, 11, CFG, 200)
    tr, m = run.truth, run.meas
    cyc = generate_cycle(kind, 200, 11)
    # driver tracks target speed
    mv = cyc.v_target > 1
    assert np.sqrt(np.mean((tr.v[mv] - cyc.v_target[mv]) ** 2)) * 3.6 < 2.5
    # engine-to-wheel when clutch engaged
    eng = (tr["mode"] == 3) & (tr.v > 2)
    vd = (m.whl_spd_fl + m.whl_spd_fr)[eng] / 2 / 3.6
    rel = (m.eng_rpm[eng] - rpm_from_speed(vd, tr.gear[eng], P)) / np.maximum(rpm_from_speed(vd, tr.gear[eng], P), 1000)
    assert np.percentile(np.abs(rel), 99) < 0.04
    # yaw vs rear wheel difference
    moving = tr.v > 1
    lr = ((m.whl_spd_rr - m.whl_spd_rl) / 3.6 - np.radians(m.yaw_rate) * P.track_rear_m)[moving]
    assert np.percentile(np.abs(lr), 99) < 0.2
    # IMU acceleration vs true acceleration
    assert np.percentile(np.abs(m.accel_x - tr.a), 99) < 0.6
    # signal ranges
    assert m.eng_rpm.max() < P.redline_rpm and m.eng_rpm[tr.v > 0].min() > 500
    assert set(np.unique(m.gear)) <= {0, 1, 2, 3, 4, 5}
    assert m.throttle_pct.between(0, 100).all() and (m.brake_press >= 0).all()


def test_ground_truth_steady_state_yaw():
    """Truth yaw follows the steady-state formula after the lag settles (constant steering)."""
    run = simulate("city_stop_go", 4, CFG, 240)
    tr = run.truth
    yss = yaw_rate_ss(tr.v.to_numpy(), tr.delta.to_numpy(), P)
    steady = (np.abs(np.gradient(tr.delta.to_numpy(), 0.01)) < 1e-3) & (tr.v > 2)
    assert np.percentile(np.abs(tr.yaw[steady] - yss[steady]), 95) < 0.01


def test_tyre_radius_change_scales_wheel_speed_not_engine_relation():
    base = simulate("highway", 21, CFG, 120)
    big = simulate("highway", 21, CFG, 120, BenignSpec(tyre_radius_factor=1.05))
    eng = (big.truth["mode"] == 3) & (big.truth.v > 10)
    # reported wheel speed (nominal radius) is ~5% below true ground speed
    ratio = (big.truth.whl_spd_rl[eng] / 3.6) / big.truth.v[eng]
    assert np.median(ratio) == pytest.approx(1 / 1.05, rel=0.01)
    # engine relation still holds with reported wheel speeds (both count wheel rotation)
    vd = (big.truth.whl_spd_fl + big.truth.whl_spd_fr)[eng] / 2 / 3.6
    npred = rpm_from_speed(vd, big.truth.gear[eng], P)
    assert np.median(np.abs(big.truth.eng_rpm[eng] - npred) / npred) < 0.01
    assert len(base.truth) == len(big.truth)


def test_abs_event_dips_wheels():
    run = simulate("highway", 22, CFG, 120, BenignSpec(abs_events=[60.0]))
    assert run.windows["abs"], "ABS event should trigger at highway speed"
    t0, t1 = run.windows["abs"][0]
    w = (run.truth.t >= t0 + 0.2) & (run.truth.t <= t1)
    dip = run.truth.whl_spd_rl[w] / 3.6 / run.truth.v[w]
    assert dip.min() < 0.9
    assert run.truth.a[w].min() < -6.0


def test_low_mu_spins_driven_wheels():
    run = simulate("arterial", 23, CFG, 120, BenignSpec(low_mu_events=[(40.0, 4.0)]))
    w = (run.truth.t > 41) & (run.truth.t < 44)
    front = (run.truth.whl_spd_fl + run.truth.whl_spd_fr)[w] / 2
    rear = (run.truth.whl_spd_rl + run.truth.whl_spd_rr)[w] / 2
    assert (front / rear).max() > 1.08


def test_harsh_clutch_raises_rpm_above_prediction():
    run = simulate("city_stop_go", 24, CFG, 120, BenignSpec(harsh_clutch=True))
    assert run.windows["clutch_slip"]
    assert run.truth.eng_rpm.max() > 2500
