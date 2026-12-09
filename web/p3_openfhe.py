import os
import tempfile
import time

import plotly.graph_objects as go
import streamlit as st
from openfhe import (BINARY, CCParamsBFVRNS, CCParamsCKKSRNS, GenCryptoContext, PKESchemeFeature, ScalingTechnique,
                     SecretKeyDist, SecurityLevel, SerializeToFile)

from common import setup, problem, takeaway, state, TEAL, RED, GREEN, SLATE

setup("③ Real FHE with OpenFHE",
      "Packing, the level budget, and bootstrapping in a production library  ·  terminal version: demos/03_openfhe_first_steps.py")


def enable(cc, *extra):
    for f in [PKESchemeFeature.PKE, PKESchemeFeature.KEYSWITCH, PKESchemeFeature.LEVELEDSHE, *extra]:
        cc.Enable(f)


def size_of(obj):
    fd, path = tempfile.mkstemp()
    os.close(fd)
    SerializeToFile(path, obj, BINARY)
    n = os.path.getsize(path)
    os.remove(path)
    return f"{n / 1024 / 1024:.2f} MB" if n > 1024 * 1024 else f"{n / 1024:.0f} KB"


@st.cache_resource(show_spinner="Creating BFV keys (128-bit security)…")
def bfv():
    p = CCParamsBFVRNS()
    p.SetPlaintextModulus(65537)
    p.SetMultiplicativeDepth(2)
    p.SetSecurityLevel(SecurityLevel.HEStd_128_classic)
    cc = GenCryptoContext(p)
    enable(cc, PKESchemeFeature.ADVANCEDSHE)
    k = cc.KeyGen()
    cc.EvalMultKeyGen(k.secretKey)
    cc.EvalRotateKeyGen(k.secretKey, [1])
    cc.EvalSumKeyGen(k.secretKey)
    return cc, k


CK_DEPTH = 4


@st.cache_resource(show_spinner="Creating CKKS keys (128-bit security)…")
def ckks():
    p = CCParamsCKKSRNS()
    p.SetMultiplicativeDepth(CK_DEPTH)
    p.SetScalingModSize(50)
    p.SetFirstModSize(60)
    p.SetBatchSize(8)
    p.SetScalingTechnique(ScalingTechnique.FIXEDMANUAL)
    p.SetSecurityLevel(SecurityLevel.HEStd_128_classic)
    cc = GenCryptoContext(p)
    enable(cc, PKESchemeFeature.ADVANCEDSHE)
    k = cc.KeyGen()
    cc.EvalMultKeyGen(k.secretKey)
    cc.EvalSumKeyGen(k.secretKey)
    return cc, k


B_DEPTH = 30      # bootstrapping itself uses about 19 levels; about 10 remain for computation
B_CAP = 10


@st.cache_resource(show_spinner="Creating bootstrapping keys (small, non-secure ring)…")
def boot():
    p = CCParamsCKKSRNS()
    p.SetSecretKeyDist(SecretKeyDist.UNIFORM_TERNARY)
    p.SetSecurityLevel(SecurityLevel.HEStd_NotSet)
    p.SetRingDim(1 << 12)
    p.SetScalingTechnique(ScalingTechnique.FLEXIBLEAUTO)
    p.SetScalingModSize(59)
    p.SetFirstModSize(60)
    p.SetMultiplicativeDepth(B_DEPTH)
    cc = GenCryptoContext(p)
    enable(cc, PKESchemeFeature.ADVANCEDSHE, PKESchemeFeature.FHE)
    cc.EvalBootstrapSetup([3, 3], [0, 0], 8)
    k = cc.KeyGen()
    cc.EvalMultKeyGen(k.secretKey)
    cc.EvalBootstrapKeyGen(k.secretKey, 8)
    return cc, k


def gauge(left, total, refilled=False):
    cells = "".join(
        f"<div style='flex:1;height:34px;border-radius:6px;background:{(GREEN if refilled else TEAL) if i < left else '#E2E8F0'}'></div>"
        for i in range(total))
    st.markdown(f"<div style='display:flex;gap:6px;margin:6px 0'>{cells}</div>"
                f"<div class='lbl'>{left} of {total} levels left</div>", unsafe_allow_html=True)


tab1, tab2, tab3 = st.tabs(["BFV · exact integers", "CKKS · real numbers and levels", "Bootstrapping"])

# ------------------------------------------------------------------ BFV
with tab1:
    problem("encrypt the marks of a whole class into ONE ciphertext, then compute on all of them at once.")
    cc, k = bfv()
    txt = st.text_input("Marks (comma-separated)", "35, 72, 40, 18, 88, 55, 39, 61")
    try:
        marks = [int(x) for x in txt.replace(" ", "").split(",") if x != ""][:16]
    except ValueError:
        marks = [35, 72, 40, 18, 88, 55, 39, 61]
        st.warning("Please enter whole numbers separated by commas.")
    n = len(marks)
    a, b, c = st.columns(3)
    a.metric("ring dimension N", f"{cc.GetRingDimension():,}")
    b.metric("values per ciphertext", f"{cc.GetRingDimension():,}")
    c.metric("security", "128-bit")
    ct = cc.Encrypt(k.publicKey, cc.MakePackedPlaintext(marks))
    st.markdown(f"{n} marks → **one ciphertext of {size_of(ct)}** (the marks themselves: {n} bytes)")

    def show(x, m=n):
        pt = cc.Decrypt(k.secretKey, x)
        pt.SetLength(m)
        return pt.GetPackedValue()

    ops = state("bfv_ops", list)
    cols = st.columns(5)
    labels = ["+5 grace marks", "× 2", "marks × marks", "rotate by 1", "sum of all"]
    for col, lab in zip(cols, labels):
        if col.button(lab, use_container_width=True):
            t0 = time.perf_counter()
            if lab.startswith("+5"):
                r, kind = cc.EvalAdd(ct, cc.MakePackedPlaintext([5] * n)), "ct + plaintext"
            elif lab.startswith("×"):
                r, kind = cc.EvalMult(ct, cc.MakePackedPlaintext([2] * n)), "ct × plaintext"
            elif lab.startswith("marks"):
                r, kind = cc.EvalMult(ct, ct), "ct × ct"
            elif lab.startswith("rotate"):
                r, kind = cc.EvalRotate(ct, 1), "rotation (key switching)"
            else:
                r, kind = cc.EvalSum(ct, 16), "rotations + additions"
            ms = (time.perf_counter() - t0) * 1000
            vals = show(r, 1) if lab.startswith("sum") else show(r)
            ops.insert(0, {"operation": lab, "decrypted result": str(vals), "kind": kind, "time": f"{ms:.0f} ms"})
    st.dataframe([{"operation": "marks (encrypted)", "decrypted result": str(marks), "kind": "–", "time": "–"}] + ops,
                 hide_index=True, use_container_width=True)
    if st.button("Clear results", key="bfv_clear"):
        st.session_state.bfv_ops = []
        st.rerun()
    st.caption("Exact results: BFV computes on integers modulo t = 65,537. One operation acts on every slot at once.")

# ------------------------------------------------------------------ CKKS levels
with tab2:
    problem("compute the class average and variance on encrypted real numbers. How many multiplications can we afford?")
    ck, kk = ckks()
    marks = [35.0, 72.0, 40.0, 18.0, 88.0, 55.0, 39.0, 61.0]
    mul = lambda x, y: ck.Rescale(ck.EvalMult(x, y))
    left = lambda x: CK_DEPTH - x.GetLevel()
    cs = state("ckks_state", lambda: None)
    b1, b2, b3 = st.columns(3)
    if b1.button("🔒 Encrypt marks and compute statistics", type="primary", use_container_width=True) or cs is None:
        x = ck.Encrypt(kk.publicKey, ck.MakeCKKSPackedPlaintext(marks))
        s = ck.EvalSum(x, 8)
        avg = mul(s, 1 / 8)
        var = ck.EvalSub(mul(ck.EvalSum(mul(x, x), 8), 1 / 8), mul(avg, avg))
        cs = st.session_state.ckks_state = {"x": x, "avg": avg, "var": var, "cur": var, "extra": 0, "refused": False}
    if b2.button("✖ Multiply once more", use_container_width=True, disabled=cs["refused"]):
        try:
            cs["cur"] = mul(cs["cur"], 1.0001)
            cs["extra"] += 1
        except Exception:
            cs["refused"] = True

    def dec(x):
        pt = ck.Decrypt(kk.secretKey, x)
        pt.SetLength(1)
        return pt.GetRealPackedValue()[0]

    mean = sum(marks) / 8
    var_p = sum(m * m for m in marks) / 8 - mean ** 2
    st.dataframe([
        {"": "fresh ciphertext", "encrypted result": "", "plain result": "", "levels left": f"{left(cs['x'])} of {CK_DEPTH}"},
        {"": "average", "encrypted result": f"{dec(cs['avg']):.10f}", "plain result": f"{mean:.10f}", "levels left": str(left(cs["avg"]))},
        {"": "variance", "encrypted result": f"{dec(cs['var']):.10f}", "plain result": f"{var_p:.10f}", "levels left": str(left(cs["var"]))},
    ], hide_index=True, use_container_width=True)
    st.markdown("**Level budget of the current ciphertext**")
    gauge(left(cs["cur"]), CK_DEPTH)
    if cs["refused"]:
        st.error("OpenFHE refuses: **out of levels**. No more multiplications without bootstrapping.")
    elif cs["extra"]:
        st.success(f"{cs['extra']} extra multiplication(s) done.")
    st.caption("CKKS is approximate, like floating point: look at the last decimals. "
               "Each multiplication drops one prime of the modulus chain (one level).")

# ------------------------------------------------------------------ bootstrapping
with tab3:
    problem("the level budget is spent. Can the server restore it without ever seeing the data?")
    st.warning("Small, **non-secure** parameters here (ring dimension 4,096) so bootstrapping takes about a second. "
               "At 128-bit security (ring 65,536) one bootstrap takes seconds and its keys take gigabytes.")
    bc, bk = boot()
    vals = [0.35, 0.72, 0.40, 0.18, 0.88, 0.55, 0.39, 0.61]
    blev = lambda x: B_DEPTH - 1 - x.GetLevel()
    bs = state("boot_state", lambda: None)
    if bs is None or st.button("🔒 Encrypt a nearly exhausted ciphertext"):
        z = bc.Encrypt(bk.publicKey, bc.MakeCKKSPackedPlaintext(vals, 1, B_DEPTH - 3, None, 8))
        bs = st.session_state.boot_state = {"z": z, "after": None, "secs": None}
    st.markdown(f"**Before:** {blev(bs['z'])} levels left for computation")
    gauge(blev(bs["z"]), B_CAP)
    if st.button("⛽ Bootstrap (EvalBootstrap)", type="primary"):
        with st.spinner("Bootstrapping on encrypted data…"):
            t0 = time.perf_counter()
            bs["after"] = bc.EvalBootstrap(bs["z"])
            bs["secs"] = time.perf_counter() - t0
    if bs["after"] is not None:
        pt = bc.Decrypt(bk.secretKey, bs["after"])
        pt.SetLength(8)
        st.markdown(f"**After:** {blev(bs['after'])} levels left for computation  ·  took {bs['secs']:.2f} s")
        gauge(blev(bs["after"]), B_CAP, refilled=True)
        st.dataframe({"original (×100)": [round(v * 100) for v in vals],
                      "after bootstrapping (×100)": [round(v * 100, 2) for v in pt.GetRealPackedValue()]},
                     hide_index=True)
        takeaway("Same values, fresh level budget. The server used only public evaluation keys.")
        st.caption(f"The modulus chain has {B_DEPTH} levels; the bootstrapping procedure itself consumes about 19 of them, "
                   "leaving the rest for your computation until the next bootstrap.")
