"""The case-study dashboard as a page body. Used by the FHE Lab app (app.py) and by case_study/app.py."""
import csv
import sys
import tempfile
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import fhe_core as F  # noqa: E402

TEAL, SLATE, AMBER, RED, GREEN = "#0F766E", "#334155", "#D97706", "#B91C1C", "#15803D"
DASH_CSS = """<style>
.block-container {padding-top: 1.6rem; max-width: 1280px}
.card {border: 1px solid #CBD5E1; border-radius: 10px; padding: 16px 18px; background: #F8FAFC; height: 100%}
.card h4 {margin: 0 0 6px 0; color: #0F766E}
.mono {font-family: ui-monospace, Menlo, monospace; font-size: 12.5px; color: #475569; word-break: break-all}
.big {font-size: 40px; font-weight: 700; line-height: 1.1}
.lbl {color: #64748B; font-size: 14px}
</style>"""



@st.cache_data
def load():
    model = F.load_model()
    rows = list(csv.DictReader(open(HERE / "data" / "test_students.csv")))
    return model, rows


@st.cache_resource
def client():
    return F.Client(tempfile.mkdtemp(prefix="fhe_exchange_"))


def mb(b):
    return f"{b / 1024 / 1024:.1f} MB" if b > 1024 * 1024 else f"{b / 1024:.0f} KB"


def render():
    st.markdown(DASH_CSS, unsafe_allow_html=True)
    model, rows = load()
    feats = list(model["features"])
    cl = client()
    sizes = cl.publish()

    st.title("🔐 Encrypted ML prediction")
    st.caption("FHE Fundamentals Workshop · An AI service scores students it cannot see · OpenFHE (CKKS), 128-bit security")
    t1, t2, t3, t4, t5 = st.tabs(["① The problem", "② The model", "③ One student, encrypted", "④ Whole class", "⑤ The cost"])

    # ------------------------------------------------------------------ 1
    with t1:
        st.subheader("Who holds what, and who must not learn what")
        a, b, c = st.columns([5, 3, 5])
        a.markdown("""<div class="card"><h4>🏫 University (client)</h4>
        Holds student records and the <b>secret key</b>.<br><br>Wants: early warning for students who need support.<br>
        Must not learn: the service's model.</div>""", unsafe_allow_html=True)
        b.markdown("""<div style="text-align:center;padding-top:30px;font-size:15px;color:#334155">
        encrypted features ➜<br><br>⬅ encrypted risk score<br><br><span style="color:#64748B">files only</span></div>""",
                   unsafe_allow_html=True)
        c.markdown("""<div class="card"><h4>🤖 AI service (server)</h4>
        Holds a trained <b>prediction model</b>.<br><br>Computes on ciphertexts with public evaluation keys.<br>
        Must not learn: any student's data or result.</div>""", unsafe_allow_html=True)
        st.markdown("")
        st.info("**Fully homomorphic encryption** lets the service run its model on encrypted data. "
                "Only the university can decrypt the answer.")

    # ------------------------------------------------------------------ 2
    with t2:
        m = model["metrics"]
        st.subheader("Logistic regression, trained in plaintext by the service")
        cols = st.columns(4)
        for col, (lbl, val) in zip(cols, [("test students", m["test_students"]), ("accuracy", f"{m['accuracy']:.1%}"),
                                         ("precision", f"{m['precision']:.1%}"), ("recall", f"{m['recall']:.1%}")]):
            col.metric(lbl, val)
        w = model["coef"]
        order = sorted(range(len(w)), key=lambda i: w[i])
        fig = go.Figure(go.Bar(x=[w[i] for i in order], y=[f"{feats[i]} · {model['features'][feats[i]]}" for i in order],
                               orientation="h", marker_color=[RED if w[i] > 0 else TEAL for i in order]))
        fig.update_layout(height=360, margin=dict(l=10, r=10, t=30, b=10), title="Weights (positive = raises risk)",
                          plot_bgcolor="white", xaxis=dict(gridcolor="#E2E8F0", zerolinecolor=SLATE))
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Prediction = sigmoid(w · x + b), with features standardised. "
                   "Data: UCI Student Performance (mathematics), Cortez 2008, CC BY 4.0.")

    # ------------------------------------------------------------------ 3
    with t3:
        ids = [r["student_id"] for r in rows]
        left, right = st.columns([4, 6])
        with left:
            sid = st.selectbox("Choose a test student", ids, index=0, format_func=lambda s: f"Student #{s}")
            r = rows[ids.index(sid)]
            st.markdown("**Edit the record** (stays on the university side):")
            vals = {}
            vals["G1"] = st.slider("First-term grade (0–20)", 0, 20, int(float(r["G1"])))
            vals["failures"] = st.slider("Past class failures", 0, 3, int(float(r["failures"])))
            vals["absences"] = st.slider("Absences", 0, 75, int(float(r["absences"])))
            vals["studytime"] = st.slider("Weekly study time (1 = <2 h … 4 = >10 h)", 1, 4, int(float(r["studytime"])))
            vals["goout"] = st.slider("Going out with friends (1–5)", 1, 5, int(float(r["goout"])))
            vals["freetime"] = st.slider("Free time (1–5)", 1, 5, int(float(r["freetime"])))
            vals["higher"] = int(st.toggle("Wants higher education", value=float(r["higher"]) == 1))
            vals["schoolsup"] = int(st.toggle("Receives extra school support", value=float(r["schoolsup"]) == 1))
            go_btn = st.button("🔒 Encrypt and send to the service", type="primary", use_container_width=True)
        with right:
            if go_btn:
                x = [float(vals[f]) for f in feats]
                xs = F.standardise([x], model)[0]
                with st.status("Running the encrypted pipeline…", expanded=True) as status:
                    st.write("**1 · University encrypts** the 8 features into one ciphertext.")
                    q = cl.encrypt_students([xs])
                    head = q.read_bytes()[200:296].hex(" ")
                    st.markdown(f"What the service receives ({mb(q.stat().st_size)}):<div class='mono'>{head} …</div>",
                                unsafe_allow_html=True)
                    st.write("**2 · Service** (a separate process) computes w·x + b and the sigmoid on the ciphertext.")
                    log = F.run_server_process(cl.wire)
                    st.write(f"Files received: `{', '.join(log['files_received'])}` · secret key present: "
                             f"**{log['secret_key_present']}** · compute: **{log['compute_seconds']:.2f} s**")
                    st.write("**3 · University decrypts** the risk score.")
                    enc = cl.decrypt_scores(1)[0]
                    status.update(label="Done: prediction computed on encrypted data", state="complete")
                plain = F.plain_score(xs, model)
                flag = enc >= 0.5
                c1, c2 = st.columns(2)
                c1.markdown(f"<div class='lbl'>Encrypted pipeline</div><div class='big' style='color:{RED if flag else GREEN}'>"
                            f"{enc:.3f}</div><div class='lbl'>{'⚠️ needs support' if flag else '✅ on track'}</div>",
                            unsafe_allow_html=True)
                c2.markdown(f"<div class='lbl'>Plain model (check)</div><div class='big' style='color:{SLATE}'>{plain:.3f}</div>"
                            f"<div class='lbl'>difference {abs(enc - plain):.5f}</div>", unsafe_allow_html=True)
                fig = go.Figure(go.Indicator(mode="gauge+number", value=enc * 100, number={"suffix": "%"},
                                             gauge={"axis": {"range": [0, 100]}, "bar": {"color": RED if flag else GREEN},
                                                    "threshold": {"line": {"color": SLATE, "width": 3}, "value": 50}},
                                             title={"text": "Risk score (decrypted)"}))
                fig.update_layout(height=260, margin=dict(l=20, r=20, t=50, b=10))
                st.plotly_chart(fig, use_container_width=True)
                st.caption(f"Actual outcome for student #{sid}: final grade {r['G3']} / 20 "
                           f"({'at risk' if r['at_risk_actual'] == '1' else 'passed'}).")
            else:
                st.info("Choose a student, change anything you like (try absences or the first-term grade), "
                        "then press **Encrypt and send**.")

    # ------------------------------------------------------------------ 4
    with t4:
        st.subheader(f"All {len(rows)} test students in ONE ciphertext")
        st.write(f"Each student takes 8 slots; {len(rows)} × 8 = {len(rows) * 8} of {F.BATCH} slots. "
                 "One encrypted computation scores everyone.")
        if st.button("🔒 Score the whole class", type="primary"):
            X = [[float(r[f]) for f in feats] for r in rows]
            Xs = F.standardise(X, model)
            with st.spinner("Encrypting, scoring in a separate process, decrypting…"):
                cl.encrypt_students(Xs)
                log = F.run_server_process(cl.wire)
                enc = cl.decrypt_scores(len(rows))
            plain = [F.plain_score(x, model) for x in Xs]
            agree = sum((a >= 0.5) == (b >= 0.5) for a, b in zip(enc, plain))
            acc = sum((a >= 0.5) == (r["at_risk_actual"] == "1") for a, r in zip(enc, rows)) / len(rows)
            cols = st.columns(4)
            cols[0].metric("same flag as plain model", f"{agree} / {len(rows)}")
            cols[1].metric("largest score difference", f"{max(abs(a - b) for a, b in zip(enc, plain)):.5f}")
            cols[2].metric("accuracy (encrypted)", f"{acc:.1%}")
            cols[3].metric("server compute time", f"{log['compute_seconds']:.2f} s")
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=plain, y=enc, mode="markers", marker=dict(size=9, color=TEAL, opacity=0.8),
                                     name="students", hovertemplate="plain %{x:.4f}<br>encrypted %{y:.4f}"))
            fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", line=dict(color=AMBER, dash="dash"), name="perfect agreement"))
            fig.update_layout(height=420, xaxis_title="plain model score", yaxis_title="encrypted pipeline score",
                              plot_bgcolor="white", margin=dict(l=10, r=10, t=20, b=10),
                              xaxis=dict(gridcolor="#E2E8F0"), yaxis=dict(gridcolor="#E2E8F0"))
            st.plotly_chart(fig, use_container_width=True)
            st.caption("Every point sits on the diagonal: the encrypted pipeline reproduces the plain model. "
                       "Small differences come from the polynomial approximation of the sigmoid.")

    # ------------------------------------------------------------------ 5
    with t5:
        st.subheader("What privacy costs")
        q = cl.wire / "query.ct"
        items = [("the 8 features (plain)", 64), ("encrypted query", q.stat().st_size if q.exists() else 0),
                 ("multiplication key", sizes["mult.key"]), ("rotation keys", sizes["rotation.key"])]
        items = [i for i in items if i[1]]
        fig = go.Figure(go.Bar(x=[i[1] for i in items], y=[i[0] for i in items], orientation="h",
                               marker_color=[SLATE, TEAL, RED, RED][:len(items)],
                               text=[mb(i[1]) if i[1] > 1024 else f"{i[1]} B" for i in items], textposition="outside"))
        fig.update_layout(height=320, xaxis_type="log", xaxis_title="bytes (log scale)", plot_bgcolor="white",
                          margin=dict(l=10, r=40, t=20, b=10), xaxis=dict(gridcolor="#E2E8F0"))
        st.plotly_chart(fig, use_container_width=True)
        a, b, c = st.columns(3)
        a.metric("ring dimension", f"{cl.ring_dim:,}")
        b.metric("key generation", f"{cl.keygen_seconds:.2f} s")
        c.metric("security level", "128-bit")
        st.caption("Keys are created once and reused for many queries. Deep computations need bootstrapping, "
                   "which costs far more: the main target of current FHE research.")
