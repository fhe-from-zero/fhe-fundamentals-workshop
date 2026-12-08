"""Encrypted logistic-regression prediction with OpenFHE (CKKS), split into a Client and a Server.

  Client (the university)   holds the secret key; encrypts student features; decrypts risk scores.
  Server (the AI service)   holds the model; receives ONLY files (context, public evaluation keys,
                            encrypted features); never sees a student's data or the secret key.

Packing: each student occupies a block of 8 slots (one slot per feature), so a whole class fits in
ONE ciphertext. The server multiplies by the (plaintext) weights, sums each block with 3 rotations,
adds the bias, and applies a polynomial approximation of the sigmoid (EvalLogistic).
"""
import json
import math
import os
import time
from pathlib import Path

from openfhe import (BINARY, CCParamsCKKSRNS, DeserializeCiphertext, DeserializeCryptoContext, GenCryptoContext,
                     PKESchemeFeature, SecurityLevel, SerializeToFile)

HERE = Path(__file__).parent
BLOCK = 8                        # slots per student: number of features rounded up to a power of two (set below)
BATCH = 2048                     # slots per ciphertext → up to 256 students (block of 8) in one ciphertext
DEPTH = 7                        # 1 (weights) + 5 (sigmoid polynomial, degree 27) + margin
SIGMOID_RANGE, SIGMOID_DEGREE = (-12.0, 12.0), 27


def load_model():
    return json.loads((HERE / "model.json").read_text())


def _block_for(n_features):
    b = 1
    while b < n_features:
        b *= 2
    return b


BLOCK = _block_for(len(load_model()["features"]))
ROTATIONS = [1 << i for i in range(BLOCK.bit_length() - 1)]      # 1, 2, 4 for a block of 8


def standardise(rows, model):
    """rows: list of feature lists → list of standardised feature lists (done by the client)."""
    return [[(v - m) / s for v, m, s in zip(r, model["mean"], model["std"])] for r in rows]


def plain_score(row_std, model):
    z = sum(w * x for w, x in zip(model["coef"], row_std)) + model["intercept"]
    return 1 / (1 + math.exp(-z))


def file_size(path):
    return os.path.getsize(path)


def run_server_process(wire_dir):
    """Start the server as a separate Python process that only sees the exchange folder."""
    import subprocess
    import sys
    r = subprocess.run([sys.executable, str(HERE / "server.py"), str(wire_dir)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-2000:])
    return json.loads(r.stdout.strip().splitlines()[-1])


class Client:
    """The university: owns the data and the secret key."""

    def __init__(self, wire_dir):
        self.wire = Path(wire_dir)
        self.wire.mkdir(parents=True, exist_ok=True)
        t0 = time.perf_counter()
        p = CCParamsCKKSRNS()
        p.SetMultiplicativeDepth(DEPTH)
        p.SetScalingModSize(50)
        p.SetFirstModSize(60)
        p.SetBatchSize(BATCH)
        p.SetSecurityLevel(SecurityLevel.HEStd_128_classic)
        self.cc = GenCryptoContext(p)
        for f in (PKESchemeFeature.PKE, PKESchemeFeature.KEYSWITCH, PKESchemeFeature.LEVELEDSHE,
                  PKESchemeFeature.ADVANCEDSHE):
            self.cc.Enable(f)
        self.keys = self.cc.KeyGen()
        self.cc.EvalMultKeyGen(self.keys.secretKey)
        self.cc.EvalRotateKeyGen(self.keys.secretKey, ROTATIONS)
        self.keygen_seconds = time.perf_counter() - t0
        self.ring_dim = self.cc.GetRingDimension()

    def publish(self):
        """Write what the server needs: crypto context and PUBLIC evaluation keys. Returns file sizes."""
        SerializeToFile(str(self.wire / "context.bin"), self.cc, BINARY)
        self.cc.SerializeEvalMultKey(str(self.wire / "mult.key"), BINARY)
        self.cc.SerializeEvalAutomorphismKey(str(self.wire / "rotation.key"), BINARY)
        return {f: file_size(self.wire / f) for f in ("context.bin", "mult.key", "rotation.key")}

    def encrypt_students(self, rows_std, name="query.ct"):
        if len(rows_std) * BLOCK > BATCH:
            raise ValueError(f"{len(rows_std)} students × {BLOCK} slots exceeds {BATCH} slots; raise BATCH or split the class")
        slots = [0.0] * BATCH
        for i, r in enumerate(rows_std):
            slots[i * BLOCK:i * BLOCK + len(r)] = r
        ct = self.cc.Encrypt(self.keys.publicKey, self.cc.MakeCKKSPackedPlaintext(slots))
        SerializeToFile(str(self.wire / name), ct, BINARY)
        return self.wire / name

    def decrypt_scores(self, n, name="result.ct"):
        ct, _ = DeserializeCiphertext(str(self.wire / name), BINARY)
        pt = self.cc.Decrypt(self.keys.secretKey, ct)
        pt.SetLength(n * BLOCK)
        vals = pt.GetRealPackedValue()
        return [vals[i * BLOCK] for i in range(n)]


class Server:
    """The AI service: owns the model; sees only files from the client. Run it via server.py (own process)."""

    def __init__(self, wire_dir, model):
        self.wire = Path(wire_dir)
        self.model = model
        assert not any("secret" in f for f in os.listdir(self.wire)), "the server must never hold a secret key"
        self.cc, _ = DeserializeCryptoContext(str(self.wire / "context.bin"), BINARY)
        self.cc.DeserializeEvalMultKey(str(self.wire / "mult.key"), BINARY)
        self.cc.DeserializeEvalAutomorphismKey(str(self.wire / "rotation.key"), BINARY)
        w = (model["coef"] + [0.0] * (BLOCK - len(model["coef"]))) * (BATCH // BLOCK)
        self.weights = self.cc.MakeCKKSPackedPlaintext(w)

    def predict(self, name="query.ct", out="result.ct"):
        t0 = time.perf_counter()
        ct, _ = DeserializeCiphertext(str(self.wire / name), BINARY)
        x = self.cc.EvalMult(ct, self.weights)                   # w_j · x_j in every slot
        for k in ROTATIONS:                                      # sum each block (rotate-and-add)
            x = self.cc.EvalAdd(x, self.cc.EvalRotate(x, k))
        x = self.cc.EvalAdd(x, self.model["intercept"])          # + bias → z = w·x + b
        y = self.cc.EvalLogistic(x, *SIGMOID_RANGE, SIGMOID_DEGREE)   # sigmoid(z) as a polynomial
        SerializeToFile(str(self.wire / out), y, BINARY)
        return time.perf_counter() - t0
