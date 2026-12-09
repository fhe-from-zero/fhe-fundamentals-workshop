import streamlit as st

from common import setup, problem

setup("🔐 Computing on Encrypted Data", "FHE Lab · Fully Homomorphic Encryption from ground zero · OpenFHE")

problem("encryption protects data <b>at rest</b> (disk) and <b>in transit</b> (network), but not <b>in use</b>. "
        "To compute an average or run an AI model, a server normally has to decrypt the data first.")

st.markdown("#### The promise of fully homomorphic encryption")
st.latex(r"\mathrm{Dec}\big(\mathrm{Eval}(f,\ \mathrm{Enc}(x))\big) = f(x)")
st.write("The server computes **f** on ciphertexts it cannot read. Only the data owner, who holds the secret key, "
         "can read the answer.")

st.markdown("#### The path through this lab")
c = st.columns(4)
items = [
    ("① Homomorphism", "RSA multiplies, Paillier adds, through encryption. Can we have both?"),
    ("② Noise and LWE", "Noise makes lattice cryptography secure, and every operation makes it grow."),
    ("③ Real FHE", "OpenFHE: packing, the level budget, and bootstrapping."),
    ("④ Case study", "An AI service predicts which students need support, without seeing their data."),
]
for col, (h, t) in zip(c, items):
    col.markdown(f"<div class='card'><h4>{h}</h4>{t}</div>", unsafe_allow_html=True)

st.markdown("")
st.info("Use the pages in the left sidebar, in order. Every step is a button: press it and the result appears. "
        "Nothing here takes more than a couple of seconds.")
with st.expander("Verify everything in the terminal"):
    st.code("python demos/01_homomorphism.py\npython demos/02_noise.py\npython demos/03_openfhe_first_steps.py\n"
            "python case_study/run_case_study.py", language="bash")
    st.caption("Same schemes, same parameters. Add --auto to play a terminal demo without pauses.")
st.caption("Material: github.com/fhe-from-zero/fhe-fundamentals-workshop · MIT licence · "
           "Toy parameters in pages ① and ② are deliberately insecure, for readability.")
