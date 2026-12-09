"""Shared look and small helpers for the FHE Lab web app."""
import streamlit as st

TEAL, SLATE, AMBER, RED, GREEN, VIOLET = "#0F766E", "#334155", "#D97706", "#B91C1C", "#15803D", "#6D28D9"

CSS = """<style>
.block-container {padding-top: 1.4rem; max-width: 1280px}
.card {border: 1px solid #CBD5E1; border-radius: 10px; padding: 16px 18px; background: #F8FAFC; height: 100%}
.card h4 {margin: 0 0 6px 0; color: #0F766E}
.problem {border-left: 5px solid #D97706; background: #FEF3C7; padding: 10px 14px; border-radius: 0 8px 8px 0; margin: 4px 0 14px 0}
.problem b {color: #B45309}
.cipher {font-family: ui-monospace, Menlo, monospace; font-size: 14px; color: #6D28D9; word-break: break-all}
.secret {font-family: ui-monospace, Menlo, monospace; color: #BE185D; font-weight: 700}
.mono {font-family: ui-monospace, Menlo, monospace}
.big {font-size: 38px; font-weight: 800; line-height: 1.1}
.lbl {color: #64748B; font-size: 14px}
.ok {color: #15803D; font-weight: 700} .bad {color: #B91C1C; font-weight: 700}
.takeaway {border: 2px solid #15803D; border-radius: 10px; padding: 12px 16px; background: #F0FDF4; font-weight: 600}
</style>"""


def setup(title, subtitle):
    st.markdown(CSS, unsafe_allow_html=True)
    st.title(title)
    st.caption(subtitle)


def problem(text):
    st.markdown(f"<div class='problem'><b>Problem:</b> {text}</div>", unsafe_allow_html=True)


def takeaway(text):
    st.markdown(f"<div class='takeaway'>✔ {text}</div>", unsafe_allow_html=True)


def short(n, keep=24):
    s = str(n)
    return s if len(s) <= keep + 4 else f"{s[:keep]}… ({len(s)} digits)"


def cipher(n, keep=24):
    return f"<span class='cipher'>{short(n, keep)}</span>"


def state(key, default):
    """Session-state value that survives reruns (each click reruns the page)."""
    if key not in st.session_state:
        st.session_state[key] = default() if callable(default) else default
    return st.session_state[key]
