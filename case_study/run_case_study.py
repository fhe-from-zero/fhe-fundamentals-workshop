"""Case study in the terminal: encrypted ML prediction, step by step (also a fallback for the dashboard).

Run:  python case_study/run_case_study.py   (add --auto to play without pauses)
"""
import csv
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "demos"))
sys.path.insert(0, str(HERE))
import fhe_core as F  # noqa: E402
from presenter import banner, step, note, takeaway, table, console, pause, timed  # noqa: E402

banner(4, "Case study: encrypted ML prediction", "An AI service flags students who need support, without seeing their data")
model = F.load_model()
feats = list(model["features"])
rows = list(csv.DictReader(open(HERE / "data" / "test_students.csv")))
X = [[float(r[f]) for f in feats] for r in rows]
Xs = F.standardise(X, model)
mb = lambda b: f"{b / 1024 / 1024:.1f} MB" if b > 1024 * 1024 else f"{b / 1024:.0f} KB"

step("Step 1 · The problem",
     "A university wants an AI service to flag students who may need academic support. Records are confidential.")
table("Who holds what", ["party", "holds", "must not learn"], [
    ["University (client)", "student records, secret key", "the service's model"],
    ["AI service (server)", "trained model", "any student's data or result"],
])

step("Step 2 · The model (trained in plaintext by the service, on its own data)")
m = model["metrics"]
table("Logistic regression on UCI Student Performance (mathematics)", ["", ("value", "right")], [
    ["features", ", ".join(feats)],
    ["held-out test students", m["test_students"]],
    ["accuracy", f"{m['accuracy']:.1%}"],
    ["recall (at-risk students found)", f"{m['recall']:.1%}"],
])

step("Step 3 · University: create keys and publish only PUBLIC material")
wire = tempfile.mkdtemp(prefix="exchange_")
with timed("Key generation (CKKS, 128-bit security)"):
    client = F.Client(wire)
sizes = client.publish()
table(f"Files sent to the service (ring dimension {client.ring_dim})", ["file", ("size", "right"), "purpose"], [
    ["context.bin", mb(sizes["context.bin"]), "scheme parameters"],
    ["mult.key", mb(sizes["mult.key"]), "lets the server multiply ciphertexts"],
    ["rotation.key", mb(sizes["rotation.key"]), "lets the server rotate slots (sum features)"],
    ["[secret]secret key[/secret]", "—", "[secret]never leaves the university[/secret]"],
])

step("Step 4 · Encrypt ONE student and ask for a prediction",
     "Student #{} : {}".format(rows[0]["student_id"], ", ".join(f"{f}={r:g}" for f, r in zip(feats, X[0]))))
q = client.encrypt_students([Xs[0]])
console.print(f"  The service receives [cipher]{q.name}[/cipher]: {mb(q.stat().st_size)} of numbers that look random.")
pause("send to the service (a separate process)")
with timed("Service computes w·x + b and sigmoid on the ciphertext"):
    log = F.run_server_process(wire)
console.print(f"  Service log: files received {log['files_received']}, secret key present: [good]{log['secret_key_present']}[/good]")
enc = client.decrypt_scores(1)[0]
plain = F.plain_score(Xs[0], model)
table("University decrypts the risk score", ["", ("risk score", "right"), "flag"], [
    ["encrypted pipeline", f"{enc:.5f}", "needs support" if enc >= 0.5 else "on track"],
    ["plain model (for comparison)", f"{plain:.5f}", "needs support" if plain >= 0.5 else "on track"],
    ["actual outcome (G3)", rows[0]["G3"], "at risk" if rows[0]["at_risk_actual"] == "1" else "passed"],
])

step("Step 5 · The whole test class in ONE ciphertext",
     f"Pack {len(rows)} students × 8 features into one ciphertext and score them all at once.")
client.encrypt_students(Xs)
with timed(f"Service scores {len(rows)} students"):
    log = F.run_server_process(wire)
enc = client.decrypt_scores(len(rows))
plain = [F.plain_score(x, model) for x in Xs]
agree = sum((a >= 0.5) == (b >= 0.5) for a, b in zip(enc, plain))
acc_e = sum((a >= 0.5) == (r["at_risk_actual"] == "1") for a, r in zip(enc, rows)) / len(rows)
table("Encrypted vs plain", ["", ("value", "right")], [
    ["same flag as plain model", f"{agree} / {len(rows)}"],
    ["largest score difference", f"{max(abs(a - b) for a, b in zip(enc, plain)):.5f}"],
    ["accuracy (encrypted)", f"{acc_e:.1%}"],
    ["server compute time", f"{log['compute_seconds']:.2f} s"],
    ["encrypted result size", mb(log["result_bytes"])],
])
note("The sigmoid is not a polynomial, so the service evaluates a degree-27 polynomial approximation\n"
     "(Chebyshev series). That is why scores differ in the 4th decimal place, and never change a flag here.")
takeaway("The service delivered its model's predictions without seeing any student data,\n"
         "and the university got the same answers as the plain model.")
