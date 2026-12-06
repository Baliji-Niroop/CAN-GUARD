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
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500&family=IBM+Plex+Mono:wght@400;500&display=swap');
:root {--bg:#111214; --s1:#17191c; --s2:#1e2024; --line:rgba(230,230,227,.09); --t1:#e6e6e3; --t2:#a3a6ab;
       --t3:#74777d; --acc:#7cc4ff; --mono:'IBM Plex Mono',ui-monospace,monospace;}
html, body, .stApp, p, li, label, button, input, textarea, h1, h2, h3, h4, td, th, summary, a,
[data-baseweb="select"] div {font-family:'IBM Plex Sans',system-ui,sans-serif;}
[data-testid="stIconMaterial"], .material-symbols-rounded {font-family:'Material Symbols Rounded' !important;}
.block-container {padding:48px 48px 96px; max-width:1280px;}
header[data-testid="stHeader"] {background:transparent;}
h1, h2, h3, h4 {font-weight:500 !important; letter-spacing:0 !important; color:var(--t1);}
h1 {font-size:2rem !important; line-height:1.2 !important; padding:0 0 4px !important;}
h2, h3 {font-size:1.25rem !important; margin-top:40px !important; padding:0 !important;}
p, li {color:var(--t1); line-height:1.6;}
[data-testid="stSidebar"] {background:var(--s1); border-right:1px solid var(--line);}
[data-testid="stSidebarNav"] a {border-radius:8px; padding:4px 12px; color:var(--t2);}
[data-testid="stSidebarNav"] a[aria-current="page"] {background:var(--s2); color:var(--t1);
    box-shadow:inset 0 0 0 1px var(--line);}
[data-testid="stSidebarNav"] span[data-testid="stSidebarNavSeparator"] {display:none;}
.cg-banner {display:flex; gap:8px; align-items:center; color:var(--t3); font-size:.8125rem; font-family:var(--mono);
            padding:0 0 24px; border-bottom:1px solid var(--line); margin-bottom:32px;}
.cg-banner:before {content:""; width:6px; height:6px; border-radius:50%; background:#e0a458; flex:none;}
.cg-lead {color:var(--t2); font-size:1.0625rem; max-width:720px; margin:4px 0 0;}
.cg-badge {display:inline-flex; align-items:center; gap:8px; padding:2px 10px; border-radius:8px;
           font-weight:500; font-size:.875rem; white-space:nowrap; background:var(--tint); color:var(--t1);}
.cg-badge:before {content:""; width:8px; height:8px; border-radius:50%; background:var(--c);}
.cg-card {border:1px solid var(--line); border-radius:12px; padding:20px; background:var(--s1); height:100%;}
.cg-card h4 {margin:0 0 8px; font-size:1rem; font-weight:500;}
.cg-card .dot {display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:8px;}
.cg-muted {color:var(--t2); font-size:.9375rem; line-height:1.6;}
.cg-step {font-family:var(--mono); font-size:.8125rem; color:var(--t3); margin-top:40px;}
.cg-step + div h3, .cg-step + div h2 {margin-top:4px !important;}
.cg-kpi {font-family:var(--mono); font-size:2.25rem; font-weight:400; color:var(--t1); line-height:1.1;
         font-variant-numeric:tabular-nums; margin-bottom:8px;}
.cg-kpis {display:grid; grid-template-columns:repeat(4,1fr); border:1px solid var(--line); border-radius:12px;
          background:var(--s1); overflow:hidden;}
.cg-kpis > div {padding:24px; border-left:1px solid var(--line);}
.cg-kpis > div:first-child {border-left:0;}
.cg-kpis .lead {color:var(--acc);}
.cg-rows {border-top:1px solid var(--line);}
.cg-rows > div {display:grid; grid-template-columns:240px 1fr; gap:24px; padding:12px 0;
                border-bottom:1px solid var(--line);}
.cg-code {font-family:var(--mono); font-size:.8125rem; color:var(--t3);}
div[data-testid="stExpander"] {border:1px solid var(--line); border-radius:12px; background:transparent;}
div[data-testid="stExpander"] details summary p {font-size:.9375rem; color:var(--t2);}
.stButton > button, .stDownloadButton > button {border-radius:8px; border:1px solid var(--line); background:var(--s2);
    color:var(--t1); transition:background-color .15s, border-color .15s;}
.stButton > button:hover {border-color:rgba(230,230,227,.25); background:#25282c;}
.stButton > button[kind="primary"] {background:#ecebe8; color:#111214; border-color:#ecebe8;}
.stButton > button[kind="primary"]:hover {background:#fff;}
:focus-visible {outline:2px solid var(--acc) !important; outline-offset:2px;}
[data-testid="stAlert"] {border-radius:12px; background:var(--s1); border:1px solid var(--line);}
@media (max-width:900px) {.block-container {padding:32px 16px 64px;} .cg-kpis {grid-template-columns:1fr 1fr;}
    .cg-rows > div {grid-template-columns:1fr; gap:4px;}}
</style>
"""


def page_header(title: str, purpose: str) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(f'<div class="cg-banner">{html.escape(SIMULATED_DATA_NOTICE)} Defensive research demo, '
                "not validated on any real vehicle</div>", unsafe_allow_html=True)
    st.title(title)
    st.markdown(f'<p class="cg-lead">{purpose}</p>', unsafe_allow_html=True)


def badge(verdict: str, extra: str = "") -> str:
    m = VERDICTS[verdict]
    return (f'<span class="cg-badge" style="--c:{m["color"]};--tint:{m["tint"]}">'
            f'{m["label"]}{(" · " + html.escape(extra)) if extra else ""}</span>')


def how_to_read(text: str, title: str = "How to read this") -> None:
    with st.expander(title, icon=":material/info:"):
        st.markdown(text)


def step(n: int, title: str) -> None:
    st.markdown(f'<div class="cg-step">0{n}</div>', unsafe_allow_html=True)
    st.subheader(title)


def sidebar() -> str | None:
    """Model selector shown on every page. Returns the active profile."""
    profiles = available_profiles()
    with st.sidebar:
        st.markdown("**Model**")
        if not profiles:
            st.error("No trained models found.")
            return None
        names = {"full": "Full model, 1800 drives", "quick": "Quick model, 61 drives"}
        cur = current_profile()
        choice = st.selectbox("Model", profiles, label_visibility="collapsed", index=profiles.index(cur), format_func=lambda p: names[p],
                              key="profile",
                              help="Which trained detector/classifier to use. 'Full' was trained on 1800 simulated "
                                   "drives and is the one the reported results come from. 'Quick' is a tiny model "
                                   "built by `make quick` for fast demos; its verdicts are much less reliable.")
        st.caption("New here? Start with the overview page.")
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
        st.markdown(f"**Summary:** {signal_name(v['culprit'])} — {meta['meaning']}")
        st.markdown("**What CAN-Guard saw**")
        for finding, means in evidence(v, f):
            st.markdown(f"- {finding}  \n  <span class='cg-muted'>→ {means}</span>", unsafe_allow_html=True)
        st.markdown("**Which signal**  \n" + culprit_text(v))
        st.markdown("**How sure**  \n" + confidence_text(v["confidence"]))
        st.markdown(f"**What to do**  \n{meta['action']}")
        txt, ok = truth_check(v, res.labels)
        if ok is not None:
            (st.success if ok else st.error)(("Correct. " if ok else "Not correct. ") + txt)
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
