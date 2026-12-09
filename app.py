"""FHE Lab: the whole workshop as one web app.

Run from the repository root:   streamlit run app.py
The same demos also run in the terminal (see README), so every result can be checked in VS Code.
"""
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent
for p in (ROOT / "web", ROOT / "case_study"):
    sys.path.insert(0, str(p))

st.set_page_config(page_title="FHE Lab · Computing on Encrypted Data", page_icon="🔐", layout="wide")

pages = [
    st.Page("web/home.py", title="Start here", icon="🏠", default=True),
    st.Page("web/p1_homomorphism.py", title="① Homomorphism", icon="🔁"),
    st.Page("web/p2_noise.py", title="② Noise and LWE", icon="📈"),
    st.Page("web/p3_openfhe.py", title="③ Real FHE (OpenFHE)", icon="🧮"),
    st.Page("web/p4_case_study.py", title="④ Case study: encrypted ML", icon="🎓"),
]
nav = st.navigation(pages)
with st.sidebar:
    st.markdown("**FHE Lab** · FHE Fundamentals Workshop")
    st.caption("Every page also exists as a terminal demo in `demos/` and `case_study/`.")
nav.run()
