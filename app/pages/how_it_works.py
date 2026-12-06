"""How it works: pipeline, the seven physics checks, signals, attacker levels, glossary."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from ui.components import page_header, sidebar  # noqa: E402
from ui.content import ATTACKER_LEVELS, CHECKS_INFO, GLOSSARY, SIGNALS_INFO  # noqa: E402

page_header("How it works", "The pipeline in plain words, no maths needed.")
sidebar()

st.subheader("The pipeline")
st.graphviz_chart(r"""
digraph G { rankdir=TB; bgcolor="transparent"; nodesep=0.35; ranksep=0.45;
 node [shape=box style="rounded,filled" fillcolor="#17191c" color="#3a3d43" fontcolor="#e6e6e3" fontname="Helvetica" fontsize=13
       margin="0.18,0.08"];
 edge [color="#6b7078"];
 sim [label="1. Simulated car\n(driver, physics, sensors)"]; inj [label="2. Faults & attacks\ninjected"];
 can [label="3. CAN frames\n(counters, CRC, timing)"]; dec [label="4. Decode → 12 signals\n+ timing statistics"];
 phy [label="5a. 7 physics checks\n(how wrong, in σ)"]; tim [label="5b. Timing / counter /\nchecksum rules"];
 det [label="6. Event detector\n(CUSUM)"]; cul [label="7a. Culprit engine\n(fingerprints)"];
 cls [label="7b. Classifier\n(random forest)"];
 out [label="8. Verdict + suspect + confidence + explanation" fillcolor="#1f3a52" color="#7cc4ff" fontcolor="#e6e6e3"];
 {rank=same; sim; inj; can; dec;} {rank=same; phy; tim;} {rank=same; cul; cls;}
 sim->inj->can->dec; dec->phy; dec->tim; phy->det; tim->det; det->cul; det->cls; cul->cls; cls->out; }
""", width="stretch")

st.subheader("The seven physics checks")
st.caption("Each check compares a measured value with what physics predicts from other signals. A consistent car "
           "scores near 0σ; a broken or faked signal pushes the checks it takes part in far above 3σ.")
st.table(pd.DataFrame([{"Check": v[0], "Why it must hold": v[1], "Signals involved": v[2]}
                       for v in CHECKS_INFO.values()]).set_index("Check"))
st.markdown("**Why several checks?** One check only says *something* is wrong. Because every signal takes part in a "
            "different combination of checks, the *pattern* of which checks fire points to the culprit — like a "
            "fingerprint. Example: a bad rear-left wheel upsets *rear wheels left vs right* and *front vs rear axle*, "
            "but not *steering vs turning rate*.")

st.subheader("From disagreement to verdict")
c1, c2 = st.columns(2, gap="large")
c1.markdown("**Signs of an attack**\n- broken counters / checksums, or extra frames\n- a message that falls silent\n"
            "- values that repeat an earlier recording exactly\n- abrupt start, suspiciously clean values\n"
            "- a round fixed value such as exactly 0")
c2.markdown("**Signs of a sensor fault**\n- noisy or spiky values\n- slow drift\n- frozen value with healthy "
            "timing\n- value stuck at the sensor's minimum/maximum\n- counters and timing perfectly normal")
st.caption("No single sign decides; a random forest weighs ~50 such features. Its probability is shown as confidence.")

st.subheader("Attacker levels")
st.table(pd.DataFrame([{"Level": k, "Name": v[0], "What it can do": v[1]}
                       for k, v in ATTACKER_LEVELS.items()]).set_index("Level"))

st.subheader("Signals on the bus")
st.table(pd.DataFrame([{"Signal": k, "Meaning": v[0], "Unit": v[1]}
                       for k, v in SIGNALS_INFO.items()]).set_index("Signal"))

st.subheader("Glossary")
for term, meaning in GLOSSARY.items():
    st.markdown(f"**{term}** — {meaning}")
st.caption("Deeper detail: docs/design/04_vehicle_model_spec.md (physics), docs/design/06_detection_classification_"
           "design.md (detector), docs/design/05_threat_and_fault_model.md (attacks and faults).")
