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
@import url('https://fonts.googleapis.com/css2?family=Wix+Madefor+Display:wght@500;600;700&family=Instrument+Sans:wght@400;500;600&family=Spline+Sans+Mono:wght@400;500;600&display=swap');
:root {--bg:#F9F9F9; --card:#FFFFFF; --low:#F3F3F3; --line:#D4D4D8; --t1:#1A1C1C; --t2:#454747; --t3:#767777;
       --pri:#760009; --teal:#006A63; --steel:#003A5C;
       --disp:'Wix Madefor Display',sans-serif; --mono:'Spline Sans Mono',ui-monospace,monospace;}
html, body, .stApp, p, li, label, button, input, textarea, td, th, summary, a,
[data-baseweb="select"] div {font-family:'Instrument Sans',system-ui,sans-serif;}
[data-testid="stIconMaterial"], .material-symbols-rounded {font-family:'Material Symbols Rounded' !important;}
.block-container {padding:24px 24px 96px; max-width:1200px;}
header[data-testid="stHeader"] {background:transparent;}
h1, h2, h3, h4 {font-family:var(--disp) !important; color:var(--t1); padding:0 !important;}
h1 {font-size:2.25rem !important; font-weight:700 !important; line-height:1.17 !important; letter-spacing:-.5px !important;}
h2, h3 {font-size:1.375rem !important; font-weight:600 !important; letter-spacing:-.2px !important; margin-top:40px !important;}
h4 {font-size:1.125rem !important; font-weight:600 !important;}
p, li {color:var(--t1); line-height:1.5;}
[data-testid="stSidebar"] {background:var(--low); border-right:1px solid var(--line);}
[data-testid="stSidebarNav"]::before {content:"CAN-Guard"; display:block; font-family:var(--disp); font-weight:600;
    font-size:1.125rem; padding:8px 16px 16px;}
[data-testid="stSidebarNav"] a {border-radius:4px; padding:4px 12px; color:var(--t2); transition:background-color .12s;}
[data-testid="stSidebarNav"] a:hover {background:#E8E8E8;}
[data-testid="stSidebarNav"] a[aria-current="page"] {background:var(--card); color:var(--pri); font-weight:600;
    box-shadow:inset 0 0 0 1px var(--line);}
.cg-banner {display:flex; justify-content:space-between; gap:16px; align-items:center; background:#FFFBEB;
            color:#78350F; border:1px solid #FCD34D; border-radius:8px; font-size:.75rem; font-weight:600;
            padding:8px 16px; margin-bottom:32px;}
.cg-banner .m {font-family:var(--mono); font-weight:400; white-space:nowrap;}
.cg-eyebrow {font-family:var(--mono); font-size:.75rem; color:var(--t3); margin-bottom:8px;}
.cg-lead {color:var(--t2); font-size:1rem; line-height:1.5; max-width:760px; margin:8px 0 0;}
.cg-badge {display:inline-flex; align-items:center; gap:4px; padding:2px 10px 2px 6px; border-radius:9999px;
           font-weight:600; font-size:.75rem; white-space:nowrap; background:var(--tint); color:var(--c);
           border:1px solid var(--c);}
.cg-badge .material-symbols-rounded {font-size:16px; font-variation-settings:'FILL' 1;}
.cg-card {border:1px solid var(--line); border-radius:8px; padding:20px; background:var(--card); height:100%;}
.cg-card h4 {margin:0 0 8px !important; font-size:1rem !important;}
.cg-card .material-symbols-rounded {font-size:18px; vertical-align:-4px; margin-right:6px;}
.cg-muted {color:var(--t2); font-size:.875rem; line-height:1.45;}
.cg-step {font-family:var(--mono); font-size:.75rem; color:var(--t3); margin-top:40px;}
.cg-kpi {font-family:var(--mono); font-size:1.75rem; font-weight:600; color:var(--t1); line-height:1.2;
         font-variant-numeric:tabular-nums; margin:4px 0 8px;}
.cg-kpis {display:grid; grid-template-columns:repeat(4,1fr); gap:16px;}
.cg-kpis > div {padding:16px 20px; border:1px solid var(--line); border-radius:8px; background:var(--card);}
.cg-kpis .l {font-size:.75rem; font-weight:600; color:var(--t2);}
.cg-code {font-family:var(--mono); font-size:.75rem; color:var(--t3);}
div[data-testid="stExpander"] {border:1px solid var(--line); border-radius:8px; background:var(--card);}
div[data-testid="stExpander"] details summary p {font-size:.875rem; font-weight:500; color:var(--t2);}
.stButton > button, .stDownloadButton > button, [data-testid="stPageLink"] a {border-radius:8px;
    border:1px solid var(--line); background:var(--card); color:var(--t1); font-weight:600;
    transition:background-color .12s, border-color .12s;}
.stButton > button:hover {border-color:var(--pri); color:var(--pri); background:var(--card);}
.stButton > button[kind="primary"] {background:var(--pri); color:#fff; border-color:var(--pri);}
.stButton > button[kind="primary"]:hover {background:#991B1B; color:#fff;}
.stButton > button[kind="primary"] p, .stButton > button[kind="primary"] span {color:#fff !important;}
:focus-visible {outline:2px solid var(--steel) !important; outline-offset:2px;}
[data-testid="stAlert"] {border-radius:8px; border:1px solid var(--line);}
@media (max-width:900px) {.block-container {padding:16px;} .cg-kpis {grid-template-columns:1fr 1fr;}}
@media (prefers-reduced-motion:reduce) {* {transition:none !important;}}
</style>
"""


def page_header(title: str, purpose: str, eyebrow: str = "") -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(f'<div class="cg-banner"><span>{html.escape(SIMULATED_DATA_NOTICE)} Defensive research demo, not '
                'validated on any real vehicle.</span><span class="m">src/canguard/ &middot; 100 Hz</span></div>',
                unsafe_allow_html=True)
    if eyebrow:
        st.markdown(f'<div class="cg-eyebrow">{html.escape(eyebrow)}</div>', unsafe_allow_html=True)
    st.title(title)
    st.markdown(f'<p class="cg-lead">{html.escape(purpose)}</p>', unsafe_allow_html=True)


def badge(verdict: str, extra: str = "") -> str:
    m = VERDICTS[verdict]
    return (f'<span class="cg-badge" style="--c:{m["color"]};--tint:{m["tint"]}">'
            f'<span class="material-symbols-rounded" aria-hidden="true">{m["icon"]}</span>'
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
        names = {"full": "Full model", "quick": "Quick model (small, for demos)"}
        cur = current_profile()
        choice = st.selectbox("Model", profiles, label_visibility="collapsed", index=profiles.index(cur), format_func=lambda p: names[p],
                              key="profile",
                              help="Which trained detector/classifier to use. 'Full' is the one the reported results come from. 'Quick' is a tiny model "
                                   "built by `python tasks.py quick` for fast demos; its verdicts are much less reliable.")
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
