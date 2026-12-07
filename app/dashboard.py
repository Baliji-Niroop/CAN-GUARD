"""CAN-Guard dashboard entry point. SIMULATED DATA ONLY.

Run: `run.bat` (Windows), `python tasks.py dashboard`, or `streamlit run app/dashboard.py`.
Two pages: investigate a simulated drive, and view the evaluation results.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

st.set_page_config(page_title="CAN-Guard", page_icon=":material/shield:", layout="wide")

PAGES = Path(__file__).resolve().parent / "pages"
nav = st.navigation([
    st.Page(PAGES / "investigate.py", title="Investigate a drive", icon=":material/search:", default=True),
    st.Page(PAGES / "results.py", title="Results", icon=":material/bar_chart:"),
])
nav.run()
