"""Case study dashboard on its own: streamlit run case_study/app.py
(The full FHE Lab, with the fundamentals pages too, is: streamlit run app.py)"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))
st.set_page_config(page_title="Encrypted ML prediction · FHE workshop", page_icon="🔐", layout="wide")
import dashboard  # noqa: E402

dashboard.render()
