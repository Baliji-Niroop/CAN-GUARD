"""Start here: what CAN-Guard does, how to read verdicts, where to go next."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st  # noqa: E402

from ui.components import page_header, sidebar  # noqa: E402
from ui.content import PAGES_HELP, VERDICTS  # noqa: E402
from ui.data import result_table  # noqa: E402

page_header("CAN-Guard — is this signal lying, or broken?",
            "A car's computers trust every number on the CAN bus. CAN-Guard checks those numbers against "
            "vehicle physics and tells you whether a strange value is an attack, a broken sensor, or just driving.")
sidebar()

st.subheader("The problem in 30 seconds")
c1, c2, c3 = st.columns(3, gap="medium")
with c1:
    st.markdown('<div class="cg-card"><h4>📨 No sender check</h4><span class="cg-muted">Any device on the CAN bus '
                '(an OBD dongle, a hacked radio) can send "speed = 0" and the brakes, engine and dashboard believe '
                'it.</span></div>', unsafe_allow_html=True)
with c2:
    st.markdown('<div class="cg-card"><h4>🔧 Sensors also break</h4><span class="cg-muted">A wheel-speed sensor '
                'freezes, a connector loosens, a wire picks up noise. On the bus it looks just as wrong.'
                '</span></div>', unsafe_allow_html=True)
with c3:
    st.markdown('<div class="cg-card"><h4>⚖️ Different responses</h4><span class="cg-muted">An attack needs a '
                'security response; a fault needs a workshop. CAN-Guard tells them apart and names the suspect '
                'signal.</span></div>', unsafe_allow_html=True)

st.subheader("The four verdicts")
st.caption("Every detected event gets exactly one of these. Colours always come with an icon and a label.")
cols = st.columns(4, gap="medium")
for col, m in zip(cols, VERDICTS.values(), strict=True):
    with col:
        st.markdown(f'<div class="cg-card" style="border-left:5px solid {m["color"]}"><h4>{m["icon"]} {m["label"]}'
                    f'</h4><span class="cg-muted">{m["meaning"]}<br><br><b>Action:</b> {m["action"]}</span></div>',
                    unsafe_allow_html=True)

st.subheader("How it decides (4 steps)")
s = st.columns(4, gap="medium")
steps = [("1 · Read the bus", "Decode the CAN frames into 12 signals: wheel speeds, RPM, gear, pedals, steering, "
                              "acceleration, yaw rate — plus counters, checksums and timing."),
         ("2 · Check physics", "Seven relations every real car obeys (e.g. RPM = wheel speed × gear ratio). "
                               "Each gives a 'how wrong' score in multiples of normal noise."),
         ("3 · Spot an event", "A CUSUM detector raises an event when a relation stays violated; thresholds allow at "
                               "most 1 false alarm per hour of normal driving."),
         ("4 · Explain it", "The pattern of violations names the suspect signal; a classifier looks at how the "
                            "error behaves (abrupt? frozen? noisy? broken counters?) and gives the verdict.")]
for col, (t, d) in zip(s, steps, strict=True):
    with col:
        st.markdown(f'<div class="cg-card"><h4>{t}</h4><span class="cg-muted">{d}</span></div>',
                    unsafe_allow_html=True)

st.subheader("Where to go next")
links = [("pages/investigate.py", "🔎", "Investigate a drive"), ("pages/live.py", "📡", "Live CAN stream"),
         ("pages/benign.py", "🛞", "Benign look-alikes"), ("pages/results.py", "📊", "Results & limits"),
         ("pages/how_it_works.py", "⚙️", "How it works")]
for path, icon, title in links:
    a, b = st.columns([1, 3])
    with a:
        st.page_link(path, label=title, icon=icon)
    with b:
        st.markdown(f'<span class="cg-muted">{PAGES_HELP[title]}</span>', unsafe_allow_html=True)

main = result_table("main_results")
if main is not None and "canguard_rf" in main.index:
    r = main.loc["canguard_rf"]
    st.subheader("Headline results (test drives the model never saw)")
    k = st.columns(4, gap="medium")
    tiles = [(f"{r['recall_all']:.0%}", "of injected faults & attacks detected"),
             (f"{r['fa_per_h_normal']:.2f}/h", "false alarms on normal driving (budget: 1/h)"),
             (f"{r['attack_vs_fault_macro_f1']:.2f}", "attack-vs-fault score (macro-F1, 1 = perfect)"),
             (f"{r['benign_attack_rate']:.1%}", "of benign effects wrongly called an attack")]
    for col, (val, lab) in zip(k, tiles, strict=True):
        with col:
            st.markdown(f'<div class="cg-card"><div class="cg-kpi">{val}</div><span class="cg-muted">{lab}</span>'
                        "</div>", unsafe_allow_html=True)
    st.caption("Read the weak spots too: see **Results & limits** (slow attacks, model mismatch, stealth attackers).")
