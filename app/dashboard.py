"""CAN-Guard dashboard entry point. SIMULATED DATA ONLY.

Run: `run.bat` (Windows), `python tasks.py dashboard`, or `streamlit run app/dashboard.py`.
Guide to every page and control: docs/guides/dashboard.md
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

st.set_page_config(page_title="CAN-Guard", page_icon="🛡️", layout="wide")

PAGES = Path(__file__).resolve().parent / "pages"
nav = st.navigation({
    "Start": [st.Page(PAGES / "start.py", title="Start here", icon="🏠", default=True)],
    "Explore": [
        st.Page(PAGES / "investigate.py", title="Investigate a drive", icon="🔎"),
        st.Page(PAGES / "live.py", title="Live CAN stream", icon="📡"),
        st.Page(PAGES / "benign.py", title="Benign look-alikes", icon="🛞"),
    ],
    "Understand": [
        st.Page(PAGES / "results.py", title="Results & limits", icon="📊"),
        st.Page(PAGES / "how_it_works.py", title="How it works", icon="⚙️"),
    ],
})
nav.run()
