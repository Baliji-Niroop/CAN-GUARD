"""Live CAN stream: simulate a drive, optionally inject a scenario, replay its frames over python-can's virtual bus
and analyse what has been received so far, once per second."""

import json
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from canguard.can_layer.bus import VIRTUAL, live_stream  # noqa: E402
from canguard.can_layer.frames import DATA_COLS  # noqa: E402
from canguard.scenarios.labeler import build_run  # noqa: E402
from ui import charts  # noqa: E402
from ui.components import badge, event_report, how_to_read, page_header, require_models, step  # noqa: E402
from ui.content import SIGNALS_INFO  # noqa: E402
from ui.data import analyse_frames  # noqa: E402
from ui.interpret import signal_name  # noqa: E402

page_header("Live CAN stream",
            "Watch CAN-Guard work in real time. A drive is simulated, its CAN frames are sent over a virtual CAN bus "
            "(python-can), and the detector analyses everything received so far, every second.")
profile = require_models()

SCEN = {
    "none": ("Nothing (normal drive)", None),
    "constant_offset": ("🛑 Attack A2 — constant offset", "attack"),
    "fixed_value": ("🛑 Attack A1 — fixed value (naive injector)", "attack"),
    "coordinated": ("🛑 Attack A3 — coordinated fake slow-down", "attack"),
    "stuck_at": ("🔧 Fault — sensor stuck", "fault"),
    "noise_increase": ("🔧 Fault — sensor becomes noisy", "fault"),
}

step(1, "Set up the drive")
c = st.columns(4)
cycle = c[0].selectbox("Driving cycle", ["highway", "arterial", "city_stop_go", "wltc_like"],
                       format_func=lambda x: x.replace("_", " "),
                       help="Speed profile of the simulated drive. Highway = steady 70–110 km/h; arterial = moderate "
                            "speeds with lane changes; city = Indian stop-and-go; wltc like = a mix of all.")
seed = int(c[1].number_input("Seed", value=777, step=1, min_value=0,
                             help="Random seed. Same seed = exactly the same drive, so results are reproducible."))
duration = float(c[2].slider("Drive length [s]", 60, 180, 90, step=10,
                             help="Simulated duration of the drive."))
speed = float(c[3].select_slider("Playback speed", [1, 2, 5, 10, 20], value=10,
                                 help="×10 = 10 simulated seconds per real second. ×1 is true real time."))
c = st.columns(4)
fam = c[0].selectbox("Inject", list(SCEN), format_func=lambda x: SCEN[x][0],
                     help="Optionally inject an attack or a fault, to see whether CAN-Guard detects and classifies "
                          "it. A3 fakes wheel speeds, RPM, acceleration and yaw together.")
target = c[1].selectbox("Target signal", ["whl_spd_rl", "whl_spd_fl", "eng_rpm", "steer_angle", "yaw_rate", "accel_x"],
                        format_func=lambda s: SIGNALS_INFO[s][0], disabled=fam in ("none", "coordinated"),
                        help="Which signal the attack/fault affects (A3 always uses its fixed set of signals).")
t0 = float(c[2].slider("Starts at [s]", 25, int(duration) - 15, 40,
                       help="The detector learns per-drive sensor offsets during the first 20 s, so injections start "
                            "after 25 s.", disabled=fam == "none"))
length = float(c[3].slider("Lasts [s]", 3, 30, 12, help="How long the injection lasts.", disabled=fam == "none"))


def make_spec() -> dict:
    scen = []
    if fam != "none":
        cls = SCEN[fam][1]
        lvl = {"fixed_value": "A1", "coordinated": "A3"}.get(fam, "A2" if cls == "attack" else None)
        prm = {"constant_offset": {"offset": 12.0 if target.startswith("whl") else
                                   {"eng_rpm": 500.0, "steer_angle": 60.0, "yaw_rate": 8.0, "accel_x": 1.5}[target]},
               "fixed_value": {"value": 0.0, "bad_crc_prob": 0.7}, "stuck_at": {"tiny_noise": False},
               "noise_increase": {"sigma_x": 20.0, "onset_s": 1.0},
               "coordinated": {"fake_speed_change_kph": -30.0, "fake_accel_mps2": 2.0}}[fam]
        tg = ["whl_spd_fl", "whl_spd_fr", "whl_spd_rl", "whl_spd_rr", "eng_rpm", "accel_x", "yaw_rate"] \
            if fam == "coordinated" else [target]
        scen = [{"class": cls, "family": fam, "targets": tg, "start": t0, "end": t0 + length,
                 "attacker_level": lvl, "params": prm}]
    return {"run_id": f"live_{seed}", "split": "demo", "seed": seed, "cycle": cycle, "duration_s": duration,
            "kind": "demo", "family": fam, "scenarios": scen, "benign_params": None}


step(2, "Stream it")
st.markdown(f"Real-time length at ×{speed:g}: about **{duration / speed:.0f} s**.")
go = st.button("▶ Start stream", type="primary", help="Simulate the drive and send its frames over the virtual bus.")
how_to_read("While streaming, the chart shows the decoded signals received so far and the coloured bands are events "
            "CAN-Guard has raised. Detection needs a little evidence, so a verdict can appear ~0.2–2 s after the "
            "injection starts. Afterwards the full explanation of every event is shown below.", "What am I looking at?")

if go:
    import can

    spec = make_spec()
    br = build_run(spec)
    chan = f"canguard-live-{seed}-{time.time_ns()}"
    rx = can.Bus(interface=VIRTUAL, channel=chan, receive_own_messages=False)
    stop = threading.Event()
    th = threading.Thread(target=live_stream, args=(br.frames, chan, speed, stop), daemon=True)
    th.start()
    prog, status, chart, events_box = st.progress(0.0), st.empty(), st.empty(), st.empty()
    rows, t_send, t_recv = [], br.frames["t_send"].to_numpy(), br.frames["t_recv"].to_numpy()
    wall0, tick = time.perf_counter(), 0

    def frame_table(n: int) -> pd.DataFrame:
        ft = pd.DataFrame(rows[:n], columns=["can_id", *DATA_COLS])
        ft.insert(0, "t_send", t_send[:n])
        ft.insert(1, "t_recv", t_recv[:n])
        ft["injected"] = False
        return ft.astype({c: np.uint8 for c in DATA_COLS})

    try:
        while True:
            m = rx.recv(timeout=0.05)
            while m is not None:
                rows.append((m.arbitration_id, *m.data))
                m = rx.recv(timeout=0.0)
            done = (not th.is_alive() and len(rows) >= len(br.frames)) or \
                (time.perf_counter() - wall0) * speed > duration + 3
            if time.perf_counter() - wall0 >= tick or done:
                tick += 1
                n = len(rows)
                t_now = float(t_send[n - 1]) if n else 0.0
                prog.progress(min(1.0, t_now / duration), text=f"Simulated time {t_now:.0f} / {duration:.0f} s · "
                                                               f"{n:,} frames received over the virtual bus")
                if t_now > 5:
                    r = analyse_frames(profile, frame_table(n), t_now, None)
                    names = [target] if fam not in ("none", "coordinated") else ["whl_spd_rl"]
                    chart.plotly_chart(charts.signals(r.grid, names + ["whl_spd_fl"] * (names[0] != "whl_spd_fl"),
                                                      r.verdicts, None), width="stretch", key=f"live{tick}")
                    events_box.markdown("\n\n".join(
                        f"{badge(v['verdict'])} at {v['t_on']:.1f} s — {signal_name(v['culprit'])}"
                        for v in r.verdicts[-6:]) or "_No events yet._", unsafe_allow_html=True)
            if done:
                break
    finally:
        stop.set()
        rx.shutdown()
    final = analyse_frames(profile, frame_table(len(rows)), duration, br.labels)
    st.session_state["live_result"] = final
    st.session_state["live_spec"] = json.dumps(spec)
    status.success(f"Stream finished: {len(rows):,} frames received, {len(final.verdicts)} event(s).")

if "live_result" in st.session_state:
    res = st.session_state["live_result"]
    step(3, "Result and explanation")
    st.plotly_chart(charts.timeline(res.verdicts, res.labels, res.duration), width="stretch",
                    config={"displayModeBar": False}, key="live_tl")
    if res.verdicts:
        k = st.selectbox("Event to explain", list(range(len(res.verdicts))),
                         format_func=lambda i: f"#{i + 1} · {res.verdicts[i]['t_on']:.1f} s",
                         help="Choose which event of the last stream to explain.")
        event_report(res, k, "live")
    else:
        st.info("No events were raised in the last stream." + (" Nothing was injected, so that is the correct "
                                                               "outcome." if not res.labels["scenarios"] else ""))
