import secrets

import plotly.graph_objects as go
import streamlit as st

import toycrypto as T
from common import setup, problem, takeaway, state, TEAL, AMBER, RED, GREEN, SLATE

setup("② Noise and Learning With Errors",
      "Why hiding data in noise is secure, and why noise is FHE's biggest problem  ·  terminal version: demos/02_noise.py")

tab1, tab2, tab3 = st.tabs(["Equations with and without noise", "Adding encrypted bits", "Multiplying encrypted numbers"])
q = T.LWE_Q

# ------------------------------------------------------------------ equations
with tab1:
    problem(f"an attacker sees pairs (a, b) with b = a · s mod q (q = {q}). Can they find the secret s?")
    if st.button("🎲 New secret and new equations"):
        for k in ("lwe_secret", "lwe_rows", "lwe_errs", "lwe_step"):
            st.session_state.pop(k, None)
    secret = state("lwe_secret", lambda: T.rand_vec(T.LWE_N))
    rows = state("lwe_rows", lambda: [T.rand_vec(T.LWE_N) for _ in range(T.LWE_N)])
    errs = state("lwe_errs", lambda: [secrets.randbelow(7) - 3 for _ in range(T.LWE_N)])
    clean = [T.dot(a, secret) for a in rows]
    noisy = [(c + e) % q for c, e in zip(clean, errs)]
    left, right = st.columns(2)
    with left:
        st.markdown("**Without noise** · b = a·s mod q")
        st.dataframe({"a (public)": [str(a) for a in rows], "b": clean}, hide_index=True, use_container_width=True)
        if st.button("⚔ Attack: Gaussian elimination", key="atk1", use_container_width=True):
            st.session_state.lwe_step = max(st.session_state.get("lwe_step", 0), 1)
        if st.session_state.get("lwe_step", 0) >= 1:
            found = T.solve_mod_q(rows, clean)
            st.markdown(f"Recovered s = <span class='bad'>{found}</span><br>Real secret = "
                        f"<span class='secret'>{secret}</span><br><span class='bad'>Broken instantly</span> (school algebra).",
                        unsafe_allow_html=True)
    with right:
        st.markdown("**With a little noise** · b = a·s + e mod q, e ∈ [−3, 3]")
        st.dataframe({"b (noisy)": noisy, "hidden error e": [f"{e:+d}" for e in errs]}, hide_index=True, use_container_width=True)
        if st.button("⚔ Same attack on noisy equations", key="atk2", use_container_width=True):
            st.session_state.lwe_step = 2
        if st.session_state.get("lwe_step", 0) >= 2:
            found = T.solve_mod_q(rows, noisy)
            st.markdown(f"Recovered s = <span style='color:#B45309;font-weight:700'>{found}</span><br>Real secret = "
                        f"<span class='secret'>{secret}</span><br><span class='ok'>"
                        f"{'Wrong: the noise scrambles the answer' if found != secret else 'Lucky (try again)'}</span>",
                        unsafe_allow_html=True)
    st.info("This is **Learning With Errors** (Regev, 2005). At real sizes no known algorithm, classical or quantum, "
            "solves it efficiently. **ML-KEM (Kyber, FIPS 203)** uses Module-LWE with q = 3329; "
            "**BFV, BGV and CKKS** use Ring-LWE: the same family.")

# ------------------------------------------------------------------ adding bits
with tab2:
    problem("encrypt a bit m as (a, b = a·s + e + m·⌊q/2⌋). Each addition of ciphertexts also adds their noise. "
            "When does decryption break?")
    sec = state("add_secret", lambda: T.rand_vec(T.LWE_N))
    hist = state("add_hist", lambda: {"a": [0] * T.LWE_N, "b": 0, "bit": 0, "k": 0, "xs": [], "ys": [], "fail": None})

    def add_one():
        bit = secrets.randbelow(2)
        a, b = T.lwe_enc(sec, bit)
        hist["a"] = [(x + y) % q for x, y in zip(hist["a"], a)]
        hist["b"] = (hist["b"] + b) % q
        hist["bit"] ^= bit
        hist["k"] += 1
        v = abs(T.centred(hist["b"] - T.dot(hist["a"], sec) - hist["bit"] * (q // 2)))
        hist["xs"].append(hist["k"]); hist["ys"].append(v)
        if T.lwe_dec(sec, hist["a"], hist["b"]) != hist["bit"] and hist["fail"] is None:
            hist["fail"] = hist["k"]

    c1, c2, c3 = st.columns(3)
    if c1.button("➕ Add 1 ciphertext", use_container_width=True):
        add_one()
    if c2.button("➕ Add 25 ciphertexts", use_container_width=True):
        for _ in range(25):
            add_one()
    if c3.button("⏩ Add until it breaks", use_container_width=True, type="primary"):
        while hist["fail"] is None and hist["k"] < 5000:
            add_one()
    if st.button("↺ Start again"):
        st.session_state.pop("add_hist", None); st.session_state.pop("add_secret", None); st.rerun()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hist["xs"], y=hist["ys"], mode="lines", line=dict(color=TEAL, width=2), name="|noise|"))
    fig.add_hline(y=q // 4, line=dict(color=RED, dash="dash"), annotation_text="budget q/4: decryption fails above",
                  annotation_position="top left")
    if hist["fail"]:
        fig.add_vline(x=hist["fail"], line=dict(color=AMBER), annotation_text=f"bit flipped at {hist['fail']}")
    fig.update_layout(height=360, xaxis_title="ciphertexts added", yaxis_title="accumulated noise", plot_bgcolor="white",
                      margin=dict(l=10, r=10, t=30, b=10), showlegend=False,
                      xaxis=dict(gridcolor="#E2E8F0"), yaxis=dict(gridcolor="#E2E8F0", range=[0, max(q // 4 + 20, max(hist["ys"] or [0]) + 10)]))
    st.plotly_chart(fig, use_container_width=True)
    k = hist["k"]
    if hist["fail"]:
        st.error(f"After {hist['fail']} additions the noise crossed q/4 = {q // 4} and the decrypted bit flipped.")
    elif k:
        st.success(f"{k} ciphertexts added; decryption still correct.")

# ------------------------------------------------------------------ multiplying
with tab3:
    problem("what happens when we MULTIPLY encrypted values again and again?")
    st.caption("A tiny integer scheme (DGHV-style, 2010) makes it visible: c = m + t·r + p·k, secret key p (64-bit), noise r.")
    mul = state("mul_state", lambda: None)
    if mul is None or st.button("↺ Start again with a fresh key"):
        p = T.int_keygen()
        c0 = T.int_enc(p, 2)
        mul = st.session_state.mul_state = {"p": p, "c": c0, "noise": T.cmod(c0, p), "exp": 2, "rows": []}
    budget = (mul["p"] // 2).bit_length()
    if st.button("✖ Multiply by another encrypted 2", type="primary", disabled=len(mul["rows"]) >= 8):
        f = T.int_enc(mul["p"], 2)
        mul["c"] *= f
        mul["noise"] *= T.cmod(f, mul["p"])
        mul["exp"] = mul["exp"] * 2 % T.INT_T
        bits = abs(mul["noise"]).bit_length()
        got = T.int_dec(mul["p"], mul["c"])
        mul["rows"].append((len(mul["rows"]) + 1, bits, got, mul["exp"]))
    if mul["rows"]:
        xs = [f"× {r[0]}" for r in mul["rows"]]
        ys = [r[1] for r in mul["rows"]]
        fig = go.Figure(go.Bar(x=xs, y=ys, marker_color=[GREEN if r[2] == r[3] else RED for r in mul["rows"]],
                               text=[f"{r[2]} {'✓' if r[2] == r[3] else '✗'}" for r in mul["rows"]], textposition="outside"))
        fig.add_hline(y=budget, line=dict(color=RED, dash="dash"), annotation_text=f"noise budget ({budget} bits)", annotation_position="top left")
        fig.update_layout(height=380, yaxis_title="noise (bits)", plot_bgcolor="white", margin=dict(l=10, r=10, t=30, b=10),
                          yaxis=dict(gridcolor="#E2E8F0", range=[0, max(budget + 25, max(ys) + 15)]))
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe({"step": xs, "decrypts to": [r[2] for r in mul["rows"]], "expected": [r[3] for r in mul["rows"]],
                      "correct?": ["✓" if r[2] == r[3] else "✗ garbage" for r in mul["rows"]]}, hide_index=True)
    else:
        st.info("🗳 Before clicking: how many multiplications will survive?")
    takeaway("Addition grows noise a little; multiplication grows it a lot. Real FHE manages this with "
             "a level budget and bootstrapping (page ③).")
