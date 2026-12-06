"""Overview: what CAN-Guard does, how to read verdicts, headline numbers, where to go next."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st  # noqa: E402

from ui.components import page_header, sidebar  # noqa: E402
from ui.content import PAGES_HELP, VERDICTS  # noqa: E402
from ui.data import result_table  # noqa: E402

page_header("Is this signal lying, or broken?",
            "Cars trust every number on the CAN bus. CAN-Guard checks those numbers against vehicle physics and "
            "labels each odd event as an attack, a sensor fault or ordinary driving, naming the suspect signal.")
sidebar()

main = result_table("main_results")
if main is not None and "canguard_rf" in main.index:
    r = main.loc["canguard_rf"]
    tiles = [(f"{r['recall_all']:.0%}", "Faults and attacks detected", True),
             (f"{r['fa_per_h_normal']:.2f}/h", "False alarms on normal driving, budget 1/h", False),
             (f"{r['attack_vs_fault_macro_f1']:.2f}", "Attack vs fault, macro-F1", False),
             (f"{r['benign_attack_rate']:.1%}", "Benign effects called an attack", False)]
    cells = "".join(f'<div><div class="cg-kpi{" lead" if lead else ""}">{v}</div>'
                    f'<span class="cg-muted">{lab}</span></div>' for v, lab, lead in tiles)
    st.markdown(f'<div class="cg-kpis">{cells}</div>', unsafe_allow_html=True)
    st.caption("Simulated test drives the model never saw. Weak spots are on the Results and limits page.")

st.subheader("The problem")
c1, c2, c3 = st.columns(3, gap="medium")
for col, (t, d) in zip((c1, c2, c3), [
        ("No sender check", "Any device on the bus, such as an OBD dongle or a compromised radio, can send speed = 0 "
                            "and the brakes, engine and dashboard believe it."),
        ("Sensors also break", "A wheel-speed sensor freezes, a connector loosens, a wire picks up noise. "
                               "On the bus it looks just as wrong."),
        ("Different responses", "An attack needs a security response, a fault needs a workshop. CAN-Guard tells "
                                "them apart and names the suspect signal.")], strict=True):
    col.markdown(f'<div class="cg-card"><h4>{t}</h4><span class="cg-muted">{d}</span></div>',
                 unsafe_allow_html=True)

st.subheader("The four verdicts")
cols = st.columns(4, gap="medium")
for col, m in zip(cols, VERDICTS.values(), strict=True):
    col.markdown(f'<div class="cg-card"><h4><span class="dot" style="background:{m["color"]}"></span>{m["label"]}'
                 f'</h4><span class="cg-muted">{m["meaning"]}<br><br>{m["action"]}</span></div>',
                 unsafe_allow_html=True)

st.subheader("How it decides")
s = st.columns(4, gap="medium")
steps = [("Read the bus", "Decode CAN frames into 12 signals: wheel speeds, RPM, gear, pedals, steering, "
                          "acceleration, yaw rate. Counters, checksums and timing are kept too."),
         ("Check physics", "Seven relations every real car obeys, such as RPM = wheel speed × gear ratio. "
                           "Each gives a score in multiples of normal noise."),
         ("Spot an event", "A CUSUM detector raises an event when a relation stays violated. Thresholds allow at "
                           "most one false alarm per hour of normal driving."),
         ("Explain it", "The pattern of violations names the suspect signal. A classifier looks at how the error "
                        "behaves and gives the verdict.")]
for i, (col, (t, d)) in enumerate(zip(s, steps, strict=True), 1):
    col.markdown(f'<div class="cg-card"><div class="cg-code">0{i}</div><h4>{t}</h4>'
                 f'<span class="cg-muted">{d}</span></div>', unsafe_allow_html=True)

st.subheader("Where to go next")
links = [("pages/investigate.py", "search", "Investigate a drive"), ("pages/live.py", "sensors", "Live CAN stream"),
         ("pages/benign.py", "tire_repair", "Benign look-alikes"), ("pages/results.py", "bar_chart", "Results and limits"),
         ("pages/how_it_works.py", "settings", "How it works")]
rows = []
for path, icon, title in links:
    a, b = st.columns([1, 3])
    a.page_link(path, label=title, icon=f":material/{icon}:")
    b.markdown(f'<span class="cg-muted">{PAGES_HELP[title.replace("Results and limits", "Results & limits")]}</span>',
               unsafe_allow_html=True)
