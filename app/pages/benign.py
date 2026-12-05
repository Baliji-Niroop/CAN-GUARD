"""Benign look-alikes: real driving effects that disturb the physics but must NOT be called attacks."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st  # noqa: E402

from ui import charts  # noqa: E402
from ui.components import event_report, how_to_read, page_header, require_models, step  # noqa: E402
from ui.content import BENIGN_INFO, VERDICTS  # noqa: E402
from ui.data import analyse_spec, result_table  # noqa: E402

page_header("Benign look-alikes",
            "Hard braking, wheel spin or a new tyre make the physics look 'wrong' — but nobody is attacking. "
            "A useful detector must not cry wolf here. Pick an effect and see what CAN-Guard does.")
profile = require_models()

step(1, "Pick a driving effect")
fam = st.radio("Effect", list(BENIGN_INFO), format_func=lambda f: BENIGN_INFO[f][0], horizontal=True,
               help="Each option simulates one real, harmless driving effect.")
name, what, tell = BENIGN_INFO[fam]
c1, c2 = st.columns(2, gap="large")
c1.markdown(f"**What physically happens**  \n{what}")
c2.markdown(f"**Why it is not an attack**  \n{tell}")
seed = int(st.number_input("Seed", value=4242, step=1, min_value=0,
                           help="Different seeds give different drives (and different timings of the effect)."))

cyc = "highway" if fam == "abs_braking" else "arterial"
spec = {"run_id": f"benign_{fam}_{seed}", "split": "demo", "seed": seed, "cycle": cyc, "duration_s": 150.0,
        "kind": "benign", "family": fam, "scenarios": [], "benign_params": None, "benign_family": fam}
res = analyse_spec(profile, json.dumps(spec, sort_keys=True))

step(2, "What CAN-Guard said")
n_att = sum(v["verdict"] == "attack" for v in res.verdicts)
n_ben = sum(v["verdict"] in ("benign_disturbance", "normal") for v in res.verdicts)
if not res.labels["scenarios"]:
    st.warning("The effect did not occur in this simulated drive (e.g. speed never high enough for ABS). "
               "Try another seed.")
if n_att:
    st.error(f"❌ {n_att} of {len(res.verdicts)} event(s) were called a cyberattack — a false accusation.")
elif res.verdicts:
    n_flt = len(res.verdicts) - n_ben
    st.success(f"✅ No attack alarm. {len(res.verdicts)} event(s) raised, {n_ben} rated harmless"
               + (f", {n_flt} rated a possible sensor fault (worth a look, not a security incident)." if n_flt else "."))
else:
    st.success("✅ No events at all: the effect stayed within what the physics checks tolerate.")
st.plotly_chart(charts.timeline(res.verdicts, res.labels, res.duration), width="stretch",
                config={"displayModeBar": False}, key="ben_tl")
how_to_read("Grey = when the simulator applied the effect. Coloured = CAN-Guard events. For benign effects the goal "
            f"is: no {VERDICTS['attack']['icon']} red bars. Green ({VERDICTS['benign_disturbance']['label']}) or no "
            "bar at all is ideal.")

tbl = result_table("benign_lookalikes")
if tbl is not None and fam in tbl.index:
    r = tbl.loc[fam]
    st.caption(f"Across all unseen test drives with this effect: an event was raised in {r['alarm_rate']:.0%} of "
               f"cases and called an attack in {r['attack_classified_rate']:.0%}.")

if res.verdicts:
    step(3, "Why — explanation of one event")
    k = st.selectbox("Event", list(range(len(res.verdicts))),
                     format_func=lambda i: f"#{i + 1} · {res.verdicts[i]['t_on']:.1f} s · "
                     f"{VERDICTS[res.verdicts[i]['verdict']]['label']}", key=f"bev_{fam}_{seed}",
                     help="Choose which event to explain.")
    event_report(res, k, "ben")
