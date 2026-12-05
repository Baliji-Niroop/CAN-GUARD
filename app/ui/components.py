"""Reusable Streamlit components: styles, header, verdict badge, event report, sidebar, guards."""

from __future__ import annotations

import html

import streamlit as st

from canguard import SIMULATED_DATA_NOTICE
from ui import charts
from ui.content import CHECKS_INFO, SIGNAL_GROUPS, VERDICTS
from ui.data import available_profiles, current_profile
from ui.interpret import confidence_text, culprit_text, evidence, signal_name, truth_check

CSS = """
<style>
.block-container {padding-top: 2.2rem; max-width: 1200px;}
.cg-banner {background:#fff4e5; border:1px solid #f2c48d; color:#5c3b00; padding:.45rem .8rem; border-radius:8px;
            font-size:.86rem; margin-bottom:.6rem;}
.cg-badge {display:inline-block; padding:.18rem .6rem; border-radius:999px; font-weight:600; font-size:.9rem;
           border:1px solid; white-space:nowrap;}
.cg-card {border:1px solid #e3e6ea; border-radius:10px; padding:.9rem 1rem; background:#fff; height:100%;}
.cg-card h4 {margin:.1rem 0 .35rem 0; font-size:1rem;}
.cg-muted {color:#666; font-size:.88rem;}
.cg-step {font-size:.78rem; font-weight:700; color:#257de0; letter-spacing:.04em; text-transform:uppercase;}
.cg-kpi {font-size:1.9rem; font-weight:700; color:#191919; line-height:1.1;}
div[data-testid="stExpander"] details summary p {font-size:.92rem;}
</style>
"""


def page_header(title: str, purpose: str) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(f'<div class="cg-banner">⚠️ <b>{html.escape(SIMULATED_DATA_NOTICE)}</b> '
                "Defensive research demo — not validated on any real vehicle.</div>", unsafe_allow_html=True)
    st.title(title)
    st.markdown(f'<p class="cg-muted" style="font-size:1rem;margin-top:-.6rem">{purpose}</p>', unsafe_allow_html=True)


def badge(verdict: str, extra: str = "") -> str:
    m = VERDICTS[verdict]
    return (f'<span class="cg-badge" style="background:{m["tint"]};color:{m["color"]};border-color:{m["color"]}">'
            f'{m["icon"]} {m["label"]}{(" · " + html.escape(extra)) if extra else ""}</span>')


def how_to_read(text: str, title: str = "How to read this") -> None:
    with st.expander(f"ℹ️ {title}"):
        st.markdown(text)


def step(n: int, title: str) -> None:
    st.markdown(f'<div class="cg-step">Step {n}</div>', unsafe_allow_html=True)
    st.subheader(title)


def sidebar() -> str | None:
    """Model selector shown on every page. Returns the active profile."""
    profiles = available_profiles()
    with st.sidebar:
        st.markdown("### Settings")
        if not profiles:
            st.error("No trained models found.")
            return None
        names = {"full": "Full model (1800 drives)", "quick": "Quick demo model (61 drives)"}
        cur = current_profile()
        choice = st.selectbox("Model", profiles, index=profiles.index(cur), format_func=lambda p: names[p],
                              key="profile",
                              help="Which trained detector/classifier to use. 'Full' was trained on 1800 simulated "
                                   "drives and is the one the reported results come from. 'Quick' is a tiny model "
                                   "built by `make quick` for fast demos; its verdicts are much less reliable.")
        st.caption("New here? Open **Start here** for what the colours and verdicts mean.")
    return choice


def require_models() -> str:
    prof = sidebar()
    if prof is None:
        st.warning("No trained models yet. Run `run.bat` (Windows) or `python tasks.py quick` once; it simulates "
                   "drives and trains a small model in about 3 minutes. Then reload this page.")
        st.stop()
    return prof


def event_report(res, k: int, key: str) -> None:
    """Full interpretation of event k: verdict, evidence, culprit, confidence, action, ground truth, charts."""
    v, f = res.verdicts[k], res.features[k]
    meta = VERDICTS[v["verdict"]]
    st.markdown(f"#### Event #{k + 1} · {v['t_on']:.1f}–{v['t_off']:.1f} s &nbsp; {badge(v['verdict'])}",
                unsafe_allow_html=True)

    c1, c2 = st.columns([3, 2], gap="large")
    with c1:
        st.markdown(f"**In one sentence:** {signal_name(v['culprit'])} — {meta['meaning']}")
        st.markdown("**What CAN-Guard saw**")
        for finding, means in evidence(v, f):
            st.markdown(f"- {finding}  \n  <span class='cg-muted'>→ {means}</span>", unsafe_allow_html=True)
        st.markdown("**Which signal**  \n" + culprit_text(v))
        st.markdown("**How sure**  \n" + confidence_text(v["confidence"]))
        st.markdown(f"**What to do**  \n{meta['action']}")
        txt, ok = truth_check(v, res.labels)
        if ok is not None:
            (st.success if ok else st.error)(("✅ Correct. " if ok else "❌ Not correct. ") + txt)
    with c2:
        st.markdown("**Verdict probabilities**")
        st.plotly_chart(charts.probability_bars(v["probabilities"]), width="stretch",
                        config={"displayModeBar": False}, key=f"prob_{key}_{k}")
        st.markdown("**Most likely culprit**")
        st.plotly_chart(charts.suspect_bars(v["ranking"], v["culprit"]), width="stretch",
                        config={"displayModeBar": False}, key=f"sus_{key}_{k}")
        how_to_read("Each signal has a *fingerprint*: the set of physics checks that move when that signal is wrong, "
                    "and in which direction. The bar shows how well each fingerprint matches what was observed "
                    "(1 = perfect). The blue bar is the chosen culprit.", "What is the fingerprint match?")

    pad = max(8.0, (v["t_off"] - v["t_on"]) * 0.5)
    win = (max(0.0, v["t_on"] - pad), min(res.duration, v["t_off"] + pad))
    names = SIGNAL_GROUPS.get(v["culprit"], [v["culprit"]] if v["culprit"] in res.grid else ["whl_spd_rl"])
    st.markdown("**The signals around this event**")
    st.plotly_chart(charts.signals(res.grid, names, res.verdicts, res.labels, win, selected=k),
                    width="stretch", key=f"sig_{key}_{k}")
    st.markdown("**Which physics checks disagreed, and when**")
    st.plotly_chart(charts.residual_heatmap(res.grid, res.z, win), width="stretch", key=f"hm_{key}_{k}")
    how_to_read(
        "Each row is one physics relation (see *How it works*). Colour = how far that relation is from what "
        "physics predicts, in multiples of normal noise (σ). White/pale = consistent. Dark blue = strongly "
        "violated. Blank stretches mean the check does not apply at that moment (car stopped, clutch pressed, "
        "gear change, launch) — it is switched off, not 'fine'. A real fault or attack lights up the rows that "
        "involve the bad signal. Rows involved here: "
        + (", ".join(CHECKS_INFO[c][0] for c in v["checks"]) or "none (timing-only event)") + ".")
