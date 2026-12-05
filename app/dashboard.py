"""CAN-Guard dashboard (Streamlit). SIMULATED DATA ONLY.

Modes: Replay (saved scenario run), Stream (live python-can virtual bus with a scenario you trigger),
Benign demo (look-alikes that must not raise attack alarms).
Run:  streamlit run app/dashboard.py   (or `make dashboard`)
"""

from __future__ import annotations

import json
import threading
import time

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from canguard import SIMULATED_DATA_NOTICE
from canguard.physics.checks import CHECKS
from canguard.scenarios.labeler import build_run, data_dir

CLASS_COLORS = {"attack": "#d62728", "fault": "#ff7f0e", "benign_disturbance": "#2ca02c", "normal": "#7f7f7f",
                "benign": "#2ca02c"}
PLOT_SIGNALS = ["whl_spd_fl", "whl_spd_fr", "whl_spd_rl", "whl_spd_rr", "eng_rpm", "gear", "throttle_pct",
                "brake_press", "steer_angle", "accel_x", "yaw_rate"]

st.set_page_config(page_title="CAN-Guard", layout="wide")
st.error(f"**{SIMULATED_DATA_NOTICE}** Defensive research demo; not validated on any real vehicle.")
st.title("CAN-Guard — is this signal lying, or broken?")


# ---------------------------------------------------------------- helpers
def available_profiles() -> list[str]:
    from canguard.eval.runner import artifacts_dir

    return [p for p in ("quick", "full") if (artifacts_dir(p) / "models.joblib").exists()]


@st.cache_resource(show_spinner="Loading models…")
def artifacts(profile: str):
    from canguard.infer import load_artifacts

    return load_artifacts(profile)


@st.cache_data(show_spinner=False)
def run_index(profile: str) -> pd.DataFrame:
    d = data_dir(profile) / "runs"
    rows = []
    for p in sorted(d.iterdir()):
        lab = json.loads((p / "labels.json").read_text(encoding="utf-8"))
        fams = ", ".join(sorted({s["family"] for s in lab["scenarios"]})) or "normal"
        rows.append({"run_id": lab["run_id"], "split": lab["split"], "kind": lab["kind"], "families": fams,
                     "cycle": lab["cycle"], "duration_s": lab["duration_s"]})
    return pd.DataFrame(rows)


@st.cache_data(show_spinner="Analysing run…")
def analyse_saved(profile: str, run_id: str):
    from canguard.eval.runner import frames_for
    from canguard.scenarios.labeler import load_spec

    spec = load_spec(profile, run_id)
    frames, labels = frames_for(spec, profile)
    return _analyse(profile, frames, spec["duration_s"]) + (labels,)


def _analyse(profile: str, frames: pd.DataFrame, duration: float):
    from canguard.detect.analyze import analyze
    from canguard.infer import verdicts

    calib, models = artifacts(profile)
    an = analyze(frames, duration, calib)
    v = verdicts(an, models)
    return an.grid, an.z, v


def signal_figure(grid: pd.DataFrame, signals: list[str], verdicts: list[dict], labels: dict | None) -> go.Figure:
    fig = go.Figure()
    for s in signals:
        fig.add_trace(go.Scattergl(x=grid["t"], y=grid[s], name=s, mode="lines", line={"width": 1}))
    if labels:
        for sc in labels["scenarios"]:
            fig.add_vrect(x0=sc["start"], x1=sc["end"], fillcolor=CLASS_COLORS.get(sc["class"], "#999"),
                          opacity=0.10, line_width=0, annotation_text=f"truth: {sc['family']}",
                          annotation_position="top left")
    for v in verdicts:
        fig.add_vrect(x0=v["t_on"], x1=max(v["t_off"], v["t_on"] + 0.3), fillcolor=CLASS_COLORS[v["verdict"]],
                      opacity=0.25, line_width=1)
    fig.update_layout(height=330, margin={"l": 10, "r": 10, "t": 30, "b": 10}, xaxis_title="time [s]",
                      title="Decoded signals (shaded: truth light, detections dark) — SIMULATED")
    return fig


def residual_heatmap(grid: pd.DataFrame, z: np.ndarray) -> go.Figure:
    step = 10  # 10 Hz for display
    zz = np.abs(np.nan_to_num(z[::step])).T
    fig = go.Figure(go.Heatmap(z=np.clip(zz, 0, 10), x=grid["t"].to_numpy()[::step], y=list(CHECKS),
                               colorscale="Inferno", zmin=0, zmax=10, colorbar={"title": "|z|"}))
    fig.update_layout(height=260, margin={"l": 10, "r": 10, "t": 30, "b": 10},
                      title="Physics residuals |z| (checks × time)")
    return fig


def timeline(verdicts: list[dict], duration: float) -> go.Figure:
    fig = go.Figure()
    for v in verdicts:
        fig.add_trace(go.Bar(x=[max(v["t_off"] - v["t_on"], 0.3)], y=["verdict"], base=[v["t_on"]], orientation="h",
                             marker_color=CLASS_COLORS[v["verdict"]], name=v["verdict"],
                             hovertext=v["explanation"], showlegend=False))
    fig.update_layout(height=120, xaxis={"range": [0, duration], "title": "time [s]"},
                      margin={"l": 10, "r": 10, "t": 25, "b": 10}, title="Verdict timeline")
    return fig


def culprit_chart(v: dict) -> go.Figure:
    names = [s for s, _ in v["ranking"]][::-1]
    vals = [x for _, x in v["ranking"]][::-1]
    fig = go.Figure(go.Bar(x=vals, y=names, orientation="h", marker_color="#3b6ea5"))
    fig.update_layout(height=230, margin={"l": 10, "r": 10, "t": 30, "b": 10}, xaxis={"range": [0, 1]},
                      title="Culprit ranking (signature-match score)")
    return fig


def show_verdicts(grid, z, verdicts, labels, duration, key: str):
    sigs = st.multiselect("Signals", PLOT_SIGNALS, default=["whl_spd_fl", "whl_spd_rl", "whl_spd_rr"], key=f"s{key}")
    st.plotly_chart(signal_figure(grid, sigs, verdicts, labels), use_container_width=True, key=f"sig{key}")
    st.plotly_chart(residual_heatmap(grid, z), use_container_width=True, key=f"hm{key}")
    st.plotly_chart(timeline(verdicts, duration), use_container_width=True, key=f"tl{key}")
    if not verdicts:
        st.success("No events detected: all physics checks and timing look normal.")
        return
    attack = [v for v in verdicts if v["verdict"] == "attack"]
    if attack:
        st.warning(f"{len(attack)} event(s) classified as **attack**.")
    opts = [f"{i}: {v['t_on']:.1f}–{v['t_off']:.1f} s · {v['verdict']} · {v['culprit']}" for i, v in enumerate(verdicts)]
    i = int(st.selectbox("Event", opts, key=f"e{key}").split(":")[0])
    v = verdicts[i]
    c1, c2 = st.columns([2, 1])
    with c1:
        st.markdown(f"### {v['verdict'].replace('_', ' ').title()}  ·  confidence {v['confidence']:.0%}")
        st.info(v["explanation"])
        st.caption(f"Checks in alarm: {', '.join(v['checks']) or '—'} · timing anomalies: "
                   f"{', '.join(v['messages']) or 'none'} · suspect set: {', '.join(v['suspect_set'])}")
        st.json({k: round(x, 3) for k, x in v["probabilities"].items()}, expanded=False)
    with c2:
        st.plotly_chart(culprit_chart(v), use_container_width=True, key=f"cul{key}")


# ---------------------------------------------------------------- UI
profiles = available_profiles()
if not profiles:
    st.warning("No trained artifacts found. Run `make quick` (or `python tasks.py quick`) first.")
    st.stop()
profile = st.sidebar.selectbox("Profile", profiles, index=0)
mode = st.sidebar.radio("Mode", ["Replay", "Stream (virtual CAN)", "Benign look-alike demo"])
st.sidebar.caption("Verdict colours: red = attack, orange = fault, green = benign, grey = noise")

if mode == "Replay":
    idx = run_index(profile)
    fam = st.sidebar.selectbox("Filter family", ["(all)"] + sorted(idx["families"].unique()))
    sub = idx if fam == "(all)" else idx[idx["families"] == fam]
    run_id = st.sidebar.selectbox("Run", sub["run_id"].tolist())
    grid, z, v, labels = analyse_saved(profile, run_id)
    st.subheader(f"Replay · {run_id} · {labels['cycle']} · {labels['duration_s']:.0f} s")
    with st.expander("Ground-truth labels (simulator)"):
        st.json(labels["scenarios"])
    show_verdicts(grid, z, v, labels, labels["duration_s"], "r")

elif mode == "Stream (virtual CAN)":
    from canguard.can_layer.bus import VIRTUAL, live_stream
    from canguard.can_layer.frames import DATA_COLS

    st.subheader("Live stream over python-can virtual bus")
    c = st.columns(4)
    cycle = c[0].selectbox("Cycle", ["city_stop_go", "arterial", "highway", "wltc_like"], index=2)
    seed = int(c[1].number_input("Seed", value=777, step=1))
    duration = float(c[2].slider("Duration [s]", 60, 180, 90))
    speed = float(c[3].select_slider("Replay speed", [1, 2, 5, 10, 20], value=10))
    c = st.columns(4)
    family = c[0].selectbox("Trigger scenario", ["none", "constant_offset (A2 attack)", "fixed_value (A1 attack)",
                                                 "stuck_at (fault)", "noise_increase (fault)", "coordinated (A3)"])
    target = c[1].selectbox("Target", ["whl_spd_rl", "whl_spd_fl", "eng_rpm", "steer_angle", "yaw_rate", "accel_x"])
    t_start = float(c[2].slider("Start [s]", 25, int(duration) - 15, 40))
    length = float(c[3].slider("Length [s]", 3, 30, 12))
    if st.button("Start stream", type="primary"):
        fam = family.split(" ")[0]
        scen = []
        if fam != "none":
            cls = "fault" if fam in ("stuck_at", "noise_increase") else "attack"
            lvl = {"fixed_value": "A1", "coordinated": "A3"}.get(fam, "A2" if cls == "attack" else None)
            prm = {"constant_offset": {"offset": 12.0 if target.startswith("whl") else 500.0},
                   "fixed_value": {"value": 0.0, "bad_crc_prob": 0.7}, "stuck_at": {"tiny_noise": False},
                   "noise_increase": {"sigma_x": 20.0, "onset_s": 1.0},
                   "coordinated": {"fake_speed_change_kph": -30.0, "fake_accel_mps2": 2.0}}[fam]
            tg = ["whl_spd_fl", "whl_spd_fr", "whl_spd_rl", "whl_spd_rr", "eng_rpm", "accel_x", "yaw_rate"] \
                if fam == "coordinated" else [target]
            scen = [{"class": cls, "family": fam, "targets": tg, "start": t_start, "end": t_start + length,
                     "attacker_level": lvl, "params": prm}]
        spec = {"run_id": f"stream_{seed}", "split": "demo", "seed": seed, "cycle": cycle, "duration_s": duration,
                "kind": "demo", "family": fam, "scenarios": scen, "benign_params": None}
        br = build_run(spec)
        import can

        chan = f"canguard-dash-{seed}"
        rx = can.Bus(interface=VIRTUAL, channel=chan, receive_own_messages=False)
        stop = threading.Event()
        th = threading.Thread(target=live_stream, args=(br.frames, chan, speed, stop), daemon=True)
        th.start()
        ph_status, ph_plot, ph_heat, ph_text = st.empty(), st.empty(), st.empty(), st.empty()
        rows, t_send = [], br.frames["t_send"].to_numpy()
        t_wall0, k = time.perf_counter(), 0
        try:
            while True:
                m = rx.recv(timeout=0.05)
                while m is not None:
                    rows.append((m.arbitration_id, *m.data))
                    m = rx.recv(timeout=0.0)
                elapsed_sim = (time.perf_counter() - t_wall0) * speed
                if (not th.is_alive() and len(rows) >= len(br.frames)) or elapsed_sim > duration + 2:
                    break
                if time.perf_counter() - t_wall0 > k * 1.0 and len(rows) > 500:
                    k += 1
                    n = len(rows)
                    ft = pd.DataFrame(rows, columns=["can_id", *DATA_COLS])
                    ft.insert(0, "t_send", t_send[:n])
                    ft.insert(1, "t_recv", br.frames["t_recv"].to_numpy()[:n])
                    ft["injected"] = False
                    ft = ft.astype({c: np.uint8 for c in DATA_COLS})
                    t_now = float(t_send[n - 1])
                    if t_now < 5:
                        continue
                    grid, z, v = _analyse(profile, ft, t_now)
                    ph_status.info(f"Simulated time {t_now:.0f} s · frames received {n} · events {len(v)}")
                    ph_plot.plotly_chart(signal_figure(grid, ["whl_spd_fl", "whl_spd_rl", target], v, None),
                                         use_container_width=True, key=f"live{k}")
                    ph_heat.plotly_chart(residual_heatmap(grid, z), use_container_width=True, key=f"lh{k}")
                    ph_text.markdown("\n\n".join(f"- **{x['t_on']:.1f} s** — {x['explanation']}" for x in v[-5:])
                                     or "_no events yet_")
        finally:
            stop.set()
            rx.shutdown()
        st.success("Stream finished. Ground truth: " + (json.dumps(scen) if scen else "no scenario (normal run)"))

else:
    st.subheader("Benign look-alikes: physics changes that are NOT attacks")
    fam = st.selectbox("Benign scenario", ["tyre_radius_change", "abs_braking", "speed_bump", "low_mu_spin",
                                           "clutch_slip", "frame_loss", "payload_change"])
    seed = int(st.number_input("Seed", value=4242, step=1))
    cyc = "highway" if fam == "abs_braking" else "arterial"
    spec = {"run_id": f"benign_{fam}_{seed}", "split": "demo", "seed": seed, "cycle": cyc, "duration_s": 150.0,
            "kind": "benign", "family": fam, "scenarios": [], "benign_params": None, "benign_family": fam}
    br = build_run(spec)
    grid, z, v = _analyse(profile, br.frames, 150.0)
    n_att = sum(x["verdict"] == "attack" for x in v)
    (st.error if n_att else st.success)(f"{len(v)} event(s), {n_att} classified as attack.")
    show_verdicts(grid, z, v, br.labels, 150.0, "b")
