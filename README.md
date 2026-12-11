# FHE Fundamentals Workshop

**Fully Homomorphic Encryption, from first principles to encrypted machine-learning prediction.**
Hands-on teaching material from a Faculty Development Programme session (December 2026). Everything here
runs in a few seconds, so you can replay the whole session at your own pace.

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/fhe-from-zero/fhe-fundamentals-workshop)

**Prefer a story first?** Watch [How to Compute on Data You Can't See](https://www.youtube.com/watch?v=wTuUbQYBKTI) (6 minutes): the same ideas as this workshop, told through an exam cell and a cloud service.

---

## Start in two minutes

**Option A · In your browser (nothing to install).**
Click **Open in GitHub Codespaces** above (a free GitHub account is enough). A ready environment with
OpenFHE and every library opens in VS Code in your browser. The first start takes a few minutes while the
environment is built; later starts are quick.

**Option B · With Docker.**
```bash
git clone https://github.com/fhe-from-zero/fhe-fundamentals-workshop.git
cd fhe-fundamentals-workshop
docker build -t fhe-workshop .
docker run -it --rm -p 8501:8501 fhe-workshop
```

**Option C · Your own Python.** Needs Python 3.12 on Linux, such as Ubuntu 24.04 (the OpenFHE wheel on PyPI targets it):
`pip install -r requirements.txt`. On Windows, this works inside WSL with Ubuntu 24.04 (`wsl --install -d Ubuntu-24.04`); open `http://localhost:8501` in your Windows browser.

Then open the **FHE Lab** web app, which has all four demos as interactive pages:

```bash
streamlit run app.py
```

In Codespaces it opens in a new browser tab (or use the **Ports** tab → port 8501). Every page also exists as a
terminal script, so each result can be verified step by step in VS Code:

| Web page (`streamlit run app.py`) | Terminal version | What it shows | Time |
|---|---|---|---|
| ① Homomorphism | `python demos/01_homomorphism.py` | Textbook RSA multiplies, Paillier adds, through encryption | < 1 s |
| ② Noise and LWE | `python demos/02_noise.py` | Learning With Errors: why noise means security, and why noise grows | < 1 s |
| ③ Real FHE (OpenFHE) | `python demos/03_openfhe_first_steps.py` | BFV integers, CKKS reals, levels, bootstrapping | ≈ 2 s |
| ④ Case study | `python case_study/run_case_study.py` | Encrypted ML prediction, client and server | ≈ 3 s |

Terminal demos pause between steps: press **Enter** to continue, or add `--auto` to play straight through.

---

## The session in one page

**The problem.** Encryption protects data at rest (disk) and in transit (network), but not *in use*:
to compute on data, a server normally has to decrypt it. AI and cloud services make that gap urgent.

1. **Homomorphism** (`demos/01`). Some schemes already let one operation pass through encryption:
   RSA multiplies, Paillier adds. Fully homomorphic encryption (Gentry, 2009) allows both, without limit,
   which is enough to compute any function.
2. **Noise** (`demos/02`). Modern FHE is built on the Learning With Errors problem: linear equations plus a
   little noise. That noise is what makes the post-quantum standard ML-KEM (Kyber) secure, and it is the same
   family of problems behind FHE. But noise grows with every operation, slowly for additions and explosively
   for multiplications, until decryption fails.
3. **Real FHE** (`demos/03`). OpenFHE's BFV (exact integers) and CKKS (approximate real numbers) pack thousands
   of values into one ciphertext, spend a budget of *levels* on multiplications, and restore that budget with
   *bootstrapping*, without ever decrypting.
4. **Case study: encrypted ML prediction** (`case_study/`). A university wants an AI service to flag students
   who may need academic support, without revealing student records. The university encrypts each student's
   features; the service (a separate process that only sees files) runs a logistic-regression model on the
   ciphertext; only the university decrypts the risk score. The encrypted pipeline gives the same flag as the
   plain model for every test student.

---

## What is in this repository

```
app.py          the FHE Lab web app (streamlit run app.py)
web/            the web pages for the fundamentals demos
demos/          the same three demos in the terminal (rich output, presenter-paced)
case_study/     model training, client/server FHE pipeline, terminal walkthrough, dashboard page
  data/         UCI Student Performance (mathematics) with its citation and licence
exercises/      six follow-up tasks for self-study or for your own students
slides/         the session deck
Dockerfile      Ubuntu 24.04 + Python 3.12 + OpenFHE + demo libraries
.devcontainer/  GitHub Codespaces setup (built from the same Dockerfile)
```

## How the case study works

| Party | Holds | Sends | Never learns |
|---|---|---|---|
| University (client) | student records, **secret key** | crypto context, public evaluation keys, encrypted features | the model's weights |
| AI service (server) | trained model | encrypted risk scores | any student's data or score |

The scheme is CKKS at 128-bit security. Each student's 8 standardised features occupy a block of 8 slots, so a
whole class fits in one ciphertext. The server multiplies by the model weights, sums each block with
rotate-and-add, adds the bias, and evaluates a degree-27 Chebyshev approximation of the sigmoid
(`EvalLogistic`). Scores differ from the plain model only in the fourth decimal place.

## Important notes

- **Teaching parameters.** Demos 1 and 2 use deliberately tiny, insecure keys so the numbers stay readable.
  Demo 3's bootstrapping step uses a small, non-secure ring dimension so it runs in about a second. The other
  OpenFHE examples and the case study use 128-bit secure parameters.
- **Not production code.** The case study shows the idea end to end; a real service would also need
  authenticated channels, key management, and protection against model-extraction queries.

## Credits

- **OpenFHE**, an open-source FHE library: https://openfhe.org
- **Dataset**: Cortez, P. (2008). *Student Performance* [Dataset]. UCI Machine Learning Repository.
  https://doi.org/10.24432/C5TG7T (CC BY 4.0). Paper: P. Cortez and A. Silva, *Using Data Mining to Predict
  Secondary School Student Performance*, FUBUTEC 2008.
- **Background**: C. Gentry, *Fully Homomorphic Encryption Using Ideal Lattices*, STOC 2009;
  O. Regev, *On Lattices, Learning with Errors, Random Linear Codes, and Cryptography*, STOC 2005;
  NIST FIPS 203, *Module-Lattice-Based Key-Encapsulation Mechanism Standard* (2024).

## Licence

Code and teaching material: [MIT](LICENSE) © 2026 FHE from Zero. The dataset keeps its own CC BY 4.0 licence.

*FHE from Zero: Fully Homomorphic Encryption explained from the ground up.*
