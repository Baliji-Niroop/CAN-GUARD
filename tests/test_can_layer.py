"""Phase 3: DBC, codec bit-exactness vs cantools, CRC, round trip, periods/jitter, batch vs virtual-bus stream."""

import numpy as np
import pandas as pd
import pytest

from canguard.can_layer.bus import cantools_decode, roundtrip_virtual_bus
from canguard.can_layer.codec import crc8_scalar, decode, encode
from canguard.can_layer.frames import DATA_COLS, schedule_frames
from canguard.can_layer.messages import build_database, load_can_config, write_dbc
from canguard.can_layer.receiver import decode_frames, resample, timing_stats, unknown_id_counts
from canguard.simulator.sim import SIGNALS, simulate

CFG = load_can_config()
DB = build_database(CFG)


@pytest.fixture(scope="module")
def run():
    return simulate("city_stop_go", 5, duration_s=60)


def _random_values(msg, rng, n):
    vals = {}
    for s in msg.signals:
        lo, hi = s.min, s.max
        vals[s.name] = np.round(rng.uniform(lo, hi, n) / s.factor) * s.factor
    return vals


def test_crc8_known_vector():
    # CRC-8/SAE-J1850 check value for "123456789" is 0x4B (init 0xFF, xorout 0xFF, poly 0x1D)
    from canguard.can_layer.codec import crc8_table

    tbl = crc8_table(0x1D)
    c = 0xFF
    for b in b"123456789":
        c = int(tbl[c ^ b])
    assert c ^ 0xFF == 0x4B


@pytest.mark.parametrize("name", [m.name for m in CFG.messages])
def test_encoder_bit_exact_with_cantools(name):
    msg = CFG.by_name(name)
    rng = np.random.default_rng(1)
    n = 200
    vals = _random_values(msg, rng, n)
    counter = rng.integers(0, 16, n)
    data = encode(msg, vals, counter, CFG)
    dbm = DB.get_message_by_name(name)
    for i in range(n):
        sig = {k: float(v[i]) for k, v in vals.items()}
        sig[f"{name}_counter"] = int(counter[i])
        sig[f"{name}_crc"] = 0
        ref = bytearray(dbm.encode(sig, scaling=True, strict=False))
        ref[7] = crc8_scalar(bytes(ref[:7]), msg.id, CFG)
        assert bytes(data[i]) == bytes(ref)


@pytest.mark.parametrize("name", [m.name for m in CFG.messages])
def test_encode_decode_roundtrip_within_quantisation(name):
    msg = CFG.by_name(name)
    rng = np.random.default_rng(2)
    vals = {s.name: rng.uniform(s.min, s.max, 500) for s in msg.signals}
    data = encode(msg, vals, np.arange(500) % 16, CFG)
    dec = decode(msg, data, CFG)
    for s in msg.signals:
        assert np.max(np.abs(dec[s.name] - vals[s.name])) <= s.factor / 2 + 1e-9
    assert dec["crc_ok"].all()
    np.testing.assert_array_equal(dec["counter"], np.arange(500) % 16)


def test_crc_detects_corruption():
    msg = CFG.by_name("EngineData")
    data = encode(msg, {"eng_rpm": np.array([2000.0]), "gear": np.array([3]), "clutch_sw": np.array([0])},
                  np.array([5]), CFG)
    bad = data.copy()
    bad[0, 1] ^= 0x10
    assert decode(msg, data, CFG)["crc_ok"][0]
    assert not decode(msg, bad, CFG)["crc_ok"][0]


def test_dbc_file_parses(tmp_path):
    import cantools

    p = write_dbc(CFG, tmp_path / "x.dbc")
    db = cantools.database.load_file(str(p))
    assert {m.frame_id for m in db.messages} == {0x0A0, 0x0C0, 0x110, 0x120, 0x130}


def test_signals_to_frames_to_signals(run):
    rng = np.random.default_rng(3)
    ft = schedule_frames(run.meas, rng)
    dec = decode_frames(ft)
    grid = resample(dec, 60.0)
    # compare at frame send times: decoded value equals the sampled value within quantisation
    for msg in CFG.messages:
        d = dec[msg.name]
        idx = np.minimum((d["t_send"].to_numpy() / 0.01).astype(int), len(run.meas) - 1)
        for s in msg.signals:
            truth = np.clip(run.meas[s.name].to_numpy()[idx], s.min, s.max)
            assert np.max(np.abs(d[s.name].to_numpy() - truth)) <= s.factor / 2 + 1e-6, s.name
    assert set(SIGNALS) <= set(grid.columns)
    # resampled grid tracks the source within quantisation + one period of hold
    err = np.abs(grid["eng_rpm"] - run.meas["eng_rpm"])
    assert np.median(err) < 15


def test_periods_and_jitter_match_config(run):
    ft = schedule_frames(run.meas, np.random.default_rng(4))
    for msg in CFG.messages:
        ts = ft.loc[ft.can_id == msg.id, "t_send"].to_numpy()
        d = np.diff(ts)
        assert np.median(d) == pytest.approx(msg.period_s, rel=0.02)
        # jitter std of inter-arrival ~ sqrt(2) * jitter
        assert np.std(d) == pytest.approx(np.sqrt(2) * msg.jitter_ms / 1000, rel=0.25)
        assert len(ts) == pytest.approx(60.0 / msg.period_s, rel=0.02)


def test_counters_continuous_and_crc_valid_on_clean_traffic(run):
    ft = schedule_frames(run.meas, np.random.default_rng(5))
    ts = timing_stats(decode_frames(ft), 60.0)
    for msg in CFG.messages:
        assert ts[f"{msg.name}_crc_err"].sum() == 0
        assert ts[f"{msg.name}_cnt_err"].sum() == 0
        assert ts[f"{msg.name}_rate"].iloc[1:-1].between(0.4, 1.6).all()


def test_unknown_can_ids_are_counted_in_timing_bins(run):
    ft = schedule_frames(run.meas[run.meas.t < 0.4].reset_index(drop=True), np.random.default_rng(8))
    unknown = pd.DataFrame({"can_id": [0x7FF], "t_recv": [0.25]})
    ft = pd.concat([ft, unknown], ignore_index=True)
    counts = unknown_id_counts(ft, 0.4, CFG)
    np.testing.assert_array_equal(counts, [0, 0, 1, 0])
    from canguard.detect.detector import DetectorParams, timing_alarms

    timing = timing_stats(decode_frames(ft), 0.4, CFG, unknown_counts=counts)
    alarm = timing_alarms(timing, 40, DetectorParams(), CFG)["UnknownID"].to_numpy()
    assert alarm.any() and np.flatnonzero(alarm)[0] >= 30


def test_batch_and_virtual_bus_paths_equivalent(run):
    short = run.meas[run.meas.t < 3.0].reset_index(drop=True)
    ft = schedule_frames(short, np.random.default_rng(6))
    ft_bus = roundtrip_virtual_bus(ft)
    pd.testing.assert_frame_equal(ft[DATA_COLS + ["can_id"]], ft_bus[DATA_COLS + ["can_id"]])
    batch = decode_frames(ft)
    stream = cantools_decode(ft_bus)
    for msg in CFG.messages:
        for s in msg.signals:
            np.testing.assert_allclose(batch[msg.name][s.name].to_numpy(), stream[msg.name][s.name].to_numpy(),
                                       atol=1e-9)


def test_scheduler_deterministic(run):
    a = schedule_frames(run.meas, np.random.default_rng(7))
    b = schedule_frames(run.meas, np.random.default_rng(7))
    pd.testing.assert_frame_equal(a, b)
