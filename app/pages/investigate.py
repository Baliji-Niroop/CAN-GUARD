"""Investigate a recorded (simulated) drive: ground truth vs CAN-Guard, then a full explanation per event."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st  # noqa: E402

from ui import charts  # noqa: E402
from ui.components import badge, event_report, how_to_read, page_header, require_models, step  # noqa: E402
from ui.content import FAMILY_INFO, SIGNALS_INFO, VERDICTS  # noqa: E402
from ui.data import analyse_saved, run_index  # noqa: E402
from ui.interpret import signal_name, truth_check  # noqa: E402

page_header("Investigate a drive",
            "Pick one simulated drive. You'll see what the simulator really did, what CAN-Guard concluded, and the "
            "reasoning behind every verdict.")
profile = require_models()
idx = run_index(profile)

# ---------------- step 1: choose ----------------
step(1, "Choose a drive")
WHAT = {"attack": "🛑 Attack injected", "fault": "🔧 Fault injected", "benign": "🛞 Benign effect only",
        "normal": "⚪ Normal driving"}
c1, c2, c3 = st.columns([1.2, 1.3, 2])
with c1:
    split = st.radio("Which drives", ["test", "all"], horizontal=True,
                     format_func=lambda s: "Unseen (test) only" if s == "test" else "All",
                     help="'Unseen' drives were never used to train or tune the model, so they show honest "
                          "behaviour. 'All' also includes training drives (looks better than reality).")
sub = idx if split == "all" else idx[idx["split"] == "test"]
with c2:
    whats = [w for w in WHAT if w in set(sub["what"])]
    what = st.selectbox("What happened in the drive", whats, format_func=WHAT.get, key=f"what_{split}",
                        help="Ground truth from the simulator: did it inject an attack, a sensor fault, a benign "
                             "driving effect, or nothing at all?")
sub = sub[sub["what"] == what]
with c3:
    fams = sorted(f for f in sub["family"].unique() if f)
    fam = st.selectbox("Type", ["(any)"] + fams,
                       format_func=lambda f: f if f == "(any)" else f"{f.replace('_', ' ')} — "
                       f"{FAMILY_INFO.get(f, 'benign effect')}",
                       key=f"type_{split}_{what}",
                       help="The specific attack / fault / benign family. Hover over the list to read what each "
                            "one does.") if fams else "(any)"
if fam != "(any)":
    sub = sub[sub["family"] == fam]
if sub.empty:
    st.info("No drive matches these filters. Widen them (e.g. choose 'All').")
    st.stop()
run_id = st.selectbox(
    "Drive", sub["run_id"].tolist(),
    format_func=lambda r: (lambda x: f"{r} · {x.cycle.replace('_', ' ')} · {x.duration_s:.0f} s"
                           + (f" · target: {x.targets}" if x.targets else ""))(sub.set_index("run_id").loc[r]),
    key=f"drive_{split}_{what}_{fam}",
    help="Each drive is 2–5 minutes of simulated driving on one cycle (city stop-and-go, arterial road, highway or "
         "a WLTC-like mix).")

res = analyse_saved(profile, run_id)

# ---------------- step 2: truth vs verdicts ----------------
step(2, "What really happened vs what CAN-Guard said")
a, b = st.columns(2, gap="large")
with a:
    st.markdown("**Ground truth (from the simulator)**")
    if not res.labels["scenarios"]:
        st.markdown("Nothing was injected — a normal drive. Ideally CAN-Guard stays silent.")
    for s in res.labels["scenarios"]:
        tg = ", ".join(signal_name(t) for t in s["targets"][:3]) or "the whole vehicle"
        lvl = f", attacker level **{s['attacker_level']}**" if s.get("attacker_level") else ""
        st.markdown(f"- **{s['family'].replace('_', ' ')}** ({s['class']}{lvl}) on {tg}, "
                    f"{s['start']:.1f}–{s['end']:.1f} s  \n  <span class='cg-muted'>"
                    f"{FAMILY_INFO.get(s['family'], '')}</span>", unsafe_allow_html=True)
with b:
    st.markdown("**CAN-Guard's verdicts**")
    if not res.verdicts:
        st.markdown("No events: every physics check and timing rule stayed normal.")
    n_ok = 0
    for k, v in enumerate(res.verdicts):
        _, ok = truth_check(v, res.labels)
        n_ok += bool(ok)
        conf = f"{v['confidence']:.0%}"
        st.markdown(f"#{k + 1} · {v['t_on']:.1f}–{v['t_off']:.1f} s &nbsp; {badge(v['verdict'], conf)}"
                    f" &nbsp; {signal_name(v['culprit'])} {'✅' if ok else '❌'}", unsafe_allow_html=True)
    if res.verdicts:
        st.caption(f"{n_ok} of {len(res.verdicts)} events match the ground truth (✅ = verdict class correct).")
st.plotly_chart(charts.timeline(res.verdicts, res.labels, res.duration), width="stretch",
                config={"displayModeBar": False}, key="tl")
how_to_read("Top row: when CAN-Guard raised events, coloured by verdict. Bottom row: when the simulator actually "
            "injected something (grey). Good behaviour = coloured bars on top of grey bars, with the right colour, "
            "and nothing elsewhere. Hover a bar for details.")

# ---------------- step 3: explain ----------------
step(3, "Why — the full explanation of one event")
if not res.verdicts:
    st.info("No events to explain in this drive. Try a drive with an attack or a fault.")
    names = ["whl_spd_fl", "whl_spd_rl", "eng_rpm"]
else:
    k = st.selectbox("Event to explain", list(range(len(res.verdicts))),
                     format_func=lambda i: f"#{i + 1} · {res.verdicts[i]['t_on']:.1f} s · "
                     f"{VERDICTS[res.verdicts[i]['verdict']]['label']} · {signal_name(res.verdicts[i]['culprit'])}",
                     key=f"event_{profile}_{run_id}", help="Choose which detected event to explain in detail.")
    event_report(res, k, "inv")

with st.expander("📈 Look at any signal over the whole drive"):
    pick = st.multiselect("Signals (up to 3, same unit reads best)", list(SIGNALS_INFO),
                          default=["whl_spd_fl", "whl_spd_rl"], max_selections=3,
                          format_func=lambda s: f"{SIGNALS_INFO[s][0]} [{SIGNALS_INFO[s][1]}]",
                          help="Plot decoded CAN signals for the full drive. Grey bands = ground truth, coloured "
                               "bands = CAN-Guard events.")
    if pick:
        st.plotly_chart(charts.signals(res.grid, pick, res.verdicts, res.labels), width="stretch",
                        key="full_sig")
