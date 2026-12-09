import streamlit as st

import toycrypto as T
from common import setup, problem, takeaway, cipher, state, short

setup("① Homomorphism", "Can a server compute on numbers it cannot read?  ·  terminal version: demos/01_homomorphism.py")

tab1, tab2, tab3 = st.tabs(["RSA multiplies", "Paillier adds", "What we really want"])

# ------------------------------------------------------------------ RSA
with tab1:
    problem("the server holds Enc(a) and Enc(b). Can it produce Enc(a × b) without the key?")
    k1, k2, k3 = st.columns(3)
    k1.metric("public key n", T.RSA_N)
    k2.metric("public exponent e", T.RSA_E)
    k3.markdown(f"<div class='lbl'>private key d</div><div class='big secret'>{T.RSA_D}</div>", unsafe_allow_html=True)
    st.caption("Enc(m) = mᵉ mod n.  Toy primes 61 and 53; real RSA uses primes of hundreds of digits.")

    a_col, b_col = st.columns(2)
    a = a_col.number_input("a (secret)", 1, 56, 7, key="rsa_a")
    b = b_col.number_input("b (secret)", 1, 56, 3, key="rsa_b")
    ca, cb = T.rsa_enc(a), T.rsa_enc(b)
    st.markdown(f"**What the server sees:** Enc({a}) = {cipher(ca)}   ·   Enc({b}) = {cipher(cb)}", unsafe_allow_html=True)

    m1, m2 = st.columns(2)
    if m1.button("✖ Server multiplies the ciphertexts", use_container_width=True):
        prod = (ca * cb) % T.RSA_N
        st.session_state.rsa_out = ("mul", prod)
    if m2.button("➕ Server adds the ciphertexts", use_container_width=True):
        st.session_state.rsa_out = ("add", (ca + cb) % T.RSA_N)
    out = st.session_state.get("rsa_out")
    if out:
        kind, c = out
        d = T.rsa_dec(c)
        want = a * b if kind == "mul" else a + b
        good = d == want % T.RSA_N
        sym = "×" if kind == "mul" else "+"
        st.markdown(f"Server result: {cipher(c)}  →  owner decrypts **{d}**  "
                    f"(expected {a} {sym} {b} = {want})  <span class='{'ok' if good else 'bad'}'>{'✓' if good else '✗ RSA cannot add'}</span>",
                    unsafe_allow_html=True)
        if kind == "mul":
            st.latex(r"a^{e}\cdot b^{e} = (a\cdot b)^{e} \pmod n")
    st.warning(f"Textbook RSA is **deterministic**: Enc({a}) is always {T.rsa_enc(a)}. Anyone can spot equal values.")

# ------------------------------------------------------------------ Paillier
with tab2:
    problem("can a server total the marks of two students without seeing either mark?")
    key = state("pai_key", T.paillier_keygen)
    k1, k2 = st.columns(2)
    k1.metric("public key n", key["n"])
    k2.markdown(f"<div class='lbl'>private key (λ, μ)</div><div class='big secret' style='font-size:26px'>({key['lam']}, {key['mu']})</div>",
                unsafe_allow_html=True)
    st.caption("Enc(m) = gᵐ · rⁿ mod n², with fresh randomness r every time.")

    a_col, b_col, k_col = st.columns(3)
    m1 = a_col.number_input("mark of student 1", 0, 100, 35, key="pai_m1")
    m2 = b_col.number_input("mark of student 2", 0, 100, 18, key="pai_m2")
    kk = k_col.number_input("scale factor k (plain)", 1, 10, 3, key="pai_k")
    if st.button("🔒 Encrypt both marks", type="primary"):
        st.session_state.pai_ct = (m1, m2, T.paillier_enc(key, m1), T.paillier_enc(key, m2))
        st.session_state.pop("pai_out", None)
    ct = st.session_state.get("pai_ct")
    if ct and ct[:2] == (m1, m2):
        _, _, c1, c2 = ct
        st.markdown(f"**What the server sees:** {cipher(c1)}   ·   {cipher(c2)}", unsafe_allow_html=True)
        b1, b2, b3 = st.columns(3)
        if b1.button("➕ Server: Enc(a) · Enc(b)", use_container_width=True):
            st.session_state.pai_out = ("add", (c1 * c2) % key["n2"])
        if b2.button(f"✖ Server: Enc(a)^{kk}", use_container_width=True):
            st.session_state.pai_out = ("scale", pow(c1, kk, key["n2"]))
        if b3.button("🔁 Encrypt mark 1 again", use_container_width=True):
            st.session_state.pai_out = ("again", T.paillier_enc(key, m1))
        out = st.session_state.get("pai_out")
        if out:
            kind, c = out
            if kind == "add":
                st.markdown(f"Server result {cipher(c)} → owner decrypts **{T.paillier_dec(key, c)}** = {m1} + {m2} "
                            "<span class='ok'>✓ added without seeing either mark</span>", unsafe_allow_html=True)
            elif kind == "scale":
                st.markdown(f"Server result {cipher(c)} → owner decrypts **{T.paillier_dec(key, c)}** = {kk} × {m1} "
                            "<span class='ok'>✓ plain × encrypted works</span>", unsafe_allow_html=True)
            else:
                st.markdown(f"First Enc({m1}): {cipher(c1)}<br>Again Enc({m1}): {cipher(c)}<br>"
                            "<span class='ok'>Different every time</span> (probabilistic), so equal marks stay hidden.",
                            unsafe_allow_html=True)
        st.error("There is no Paillier operation that turns Enc(a) and Enc(b) into Enc(a × b): **addition only**.")
    else:
        st.info("Press **Encrypt both marks** to send them to the server.")

# ------------------------------------------------------------------ summary
with tab3:
    st.table({"scheme": ["Textbook RSA", "Paillier", "Fully Homomorphic"],
              "add": ["✗", "✓", "✓"], "multiply": ["✓", "✗", "✓"],
              "how many times": ["unlimited", "unlimited", "unlimited"], "since": ["1977", "1999", "2009 (Gentry)"]})
    st.write("With bits and arithmetic modulo 2, **XOR = a + b** and **AND = a × b**. Together with the constant 1 "
             "they build any circuit, so addition and multiplication are enough to compute anything.")
    takeaway("Getting both operations, without limit, took 30 years. Page ② shows why: noise.")
