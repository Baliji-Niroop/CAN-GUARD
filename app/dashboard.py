"""CAN-Guard dashboard entry point. SIMULATED DATA ONLY.

Run: `run.bat` (Windows), `python tasks.py dashboard`, or `streamlit run app/dashboard.py`.
Guide to every page and control: docs/guides/dashboard.md
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

st.set_page_config(page_title="CAN-Guard", page_icon=":material/shield:", layout="wide")

PAGES = Path(__file__).resolve().parent / "pages"
nav = st.navigation({
    "CAN-Guard": [st.Page(PAGES / "start.py", title="Overview", icon=":material/home:", default=True)],
    "Explore": [
        st.Page(PAGES / "investigate.py", title="Investigate a drive", icon=":material/search:"),
        st.Page(PAGES / "live.py", title="Live CAN stream", icon=":material/sensors:"),
        st.Page(PAGES / "benign.py", title="Benign look-alikes", icon=":material/tire_repair:"),
    ],
    "Understand": [
        st.Page(PAGES / "results.py", title="Results and limits", icon=":material/bar_chart:"),
        st.Page(PAGES / "how_it_works.py", title="How it works", icon=":material/settings:"),
    ],
})
nav.run()
