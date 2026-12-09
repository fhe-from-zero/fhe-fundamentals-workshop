"""Demo 3 · Real FHE with OpenFHE: integers (BFV), real numbers (CKKS), levels and bootstrapping.

Step 1  BFV  : exact arithmetic on a packed vector of integers (marks of a class)
Step 2  CKKS : approximate arithmetic on real numbers, and the 'levels' budget
Step 3  CKKS bootstrapping: refreshing levels without decrypting

Steps 1-2 use 128-bit secure parameters. Step 3 uses small, NON-secure parameters so it runs in about a second.
Run:  python demos/03_openfhe_first_steps.py   (add --auto to play without pauses)
"""
import os
import tempfile

from openfhe import (CCParamsBFVRNS, CCParamsCKKSRNS, GenCryptoContext, PKESchemeFeature, SecurityLevel,
                     ScalingTechnique, SecretKeyDist, SerializeToFile, BINARY)

from presenter import banner, step, note, takeaway, table, console, pause, timed

banner(3, "Real FHE with OpenFHE", "The same ideas in a production library: packing, levels, bootstrapping")


def size_of(obj):
    with tempfile.NamedTemporaryFile(delete=False) as f:
        path = f.name
    SerializeToFile(path, obj, BINARY)
    n = os.path.getsize(path)
    os.remove(path)
    return f"{n / 1024 / 1024:.2f} MB" if n > 1024 * 1024 else f"{n / 1024:.0f} KB"


def enable(cc, *extra):
    for f in [PKESchemeFeature.PKE, PKESchemeFeature.KEYSWITCH, PKESchemeFeature.LEVELEDSHE, *extra]:
        cc.Enable(f)


marks = [35, 72, 40, 18, 88, 55, 39, 61]

# ------------------------------------------------------------------ BFV
step("Step 1 · BFV: exact integer arithmetic on a whole class at once",
     "Encrypt the marks of 8 students, add grace marks, scale them, and multiply two encrypted vectors.")
with timed("Building BFV context and keys (128-bit security)"):
    p = CCParamsBFVRNS()
    p.SetPlaintextModulus(65537)
    p.SetMultiplicativeDepth(2)
    p.SetSecurityLevel(SecurityLevel.HEStd_128_classic)
    cc = GenCryptoContext(p)
    enable(cc)
    keys = cc.KeyGen()
    cc.EvalMultKeyGen(keys.secretKey)
    cc.EvalRotateKeyGen(keys.secretKey, [1])
table("Parameters chosen by OpenFHE", ["", "value"], [
    ["ring dimension N", cc.GetRingDimension()],
    ["slots (values per ciphertext)", cc.GetRingDimension()],
    ["plaintext modulus t", 65537],
    ["security", "128-bit (HomomorphicEncryption.org standard)"],
])

ct = cc.Encrypt(keys.publicKey, cc.MakePackedPlaintext(marks))
console.print(f"  8 marks → [cipher]one ciphertext of {size_of(ct)}[/cipher]   [muted](the marks themselves: 8 bytes)[/muted]\n")


def show(c, n=len(marks)):
    pt = cc.Decrypt(keys.secretKey, c)
    pt.SetLength(n)
    return pt.GetPackedValue()


pause("compute on the encrypted vector")
rows = []
with timed("Five homomorphic operations"):
    plus5 = cc.EvalAdd(ct, cc.MakePackedPlaintext([5] * len(marks)))
    times2 = cc.EvalMult(ct, cc.MakePackedPlaintext([2] * len(marks)))
    squared = cc.EvalMult(ct, ct)
    rotated = cc.EvalRotate(ct, 1)
rows = [["marks (encrypted)", marks, "–"],
        ["+5 grace marks", show(plus5), "ct + plaintext"],
        ["× 2", show(times2), "ct × plaintext"],
        ["marks × marks", show(squared), "ct × ct"],
        ["rotate by 1 slot", show(rotated), "rotation (key switching)"]]
table("Results after decryption (exact)", ["operation", "decrypted vector", "kind"], rows)
note("One operation acts on every slot at once (SIMD packing). Rotations move data between slots.")

# ------------------------------------------------------------------ CKKS levels
step("Step 2 · CKKS: real numbers, and the 'levels' budget",
     "Compute the class average and variance on encrypted data. How many multiplications can we afford?")
DEPTH = 4
with timed("Building CKKS context and keys (128-bit security)"):
    p = CCParamsCKKSRNS()
    p.SetMultiplicativeDepth(DEPTH)
    p.SetScalingModSize(50)
    p.SetFirstModSize(60)
    p.SetBatchSize(8)
    p.SetScalingTechnique(ScalingTechnique.FIXEDMANUAL)   # rescale explicitly: one level per multiplication
    p.SetSecurityLevel(SecurityLevel.HEStd_128_classic)
    ck = GenCryptoContext(p)
    enable(ck, PKESchemeFeature.ADVANCEDSHE)
    kk = ck.KeyGen()
    ck.EvalMultKeyGen(kk.secretKey)
    ck.EvalSumKeyGen(kk.secretKey)


def dec1(c, n=1):
    pt = ck.Decrypt(kk.secretKey, c)
    pt.SetLength(n)
    return pt.GetRealPackedValue()


left = lambda c: DEPTH - c.GetLevel()
x = ck.Encrypt(kk.publicKey, ck.MakeCKKSPackedPlaintext([float(m) for m in marks]))
mul = lambda a, b: ck.Rescale(ck.EvalMult(a, b))      # multiply, then drop one level
s = ck.EvalSum(x, 8)                                      # rotations + additions: no level used
avg = mul(s, 1 / len(marks))                              # 1 level
sq = mul(x, x)                                            # 1 level
var = ck.EvalSub(mul(ck.EvalSum(sq, 8), 1 / len(marks)), mul(avg, avg))   # 2 levels in total
mean = sum(marks) / len(marks)
pvar = sum(m * m for m in marks) / len(marks) - mean ** 2
table("Encrypted statistics", ["", ("encrypted result", "right"), ("plain result", "right"), ("levels left", "right")], [
    ["fresh ciphertext", "", "", f"{left(x)} of {DEPTH}"],
    ["average", f"{dec1(avg)[0]:.10f}", f"{mean:.10f}", left(avg)],
    ["variance", f"{dec1(var)[0]:.10f}", f"{pvar:.10f}", left(var)],
])
note("CKKS results are approximate, like floating point: tiny errors in the last digits.\n"
     "That trade-off makes CKKS the scheme of choice for statistics and machine learning.")

pause("keep multiplying until the budget runs out")
c, k, rows = var, 0, []
try:
    while k < 8:
        c = mul(c, 1.0001)
        k += 1
        rows.append([f"extra multiplication {k}", left(c), "[good]ok[/good]"])
except Exception:
    rows.append([f"extra multiplication {k + 1}", 0, "[bad]refused: out of levels[/bad]"])
table("Spending the level budget", ["", ("levels left", "right"), "status"], rows)
note("Each multiplication consumes one level (one prime of the modulus chain).\n"
     "With no levels left, the circuit cannot continue unless we BOOTSTRAP.")

# ------------------------------------------------------------------ Bootstrapping
step("Step 3 · Bootstrapping: refuel without decrypting",
     "Can the server restore the level budget without ever seeing the data?")
console.print("  [warn]Small, non-secure parameters here (ring dimension 4,096) so it runs in about a second.[/warn]\n")
with timed("Building a bootstrapping-capable CKKS context and keys"):
    p = CCParamsCKKSRNS()
    p.SetSecretKeyDist(SecretKeyDist.UNIFORM_TERNARY)
    p.SetSecurityLevel(SecurityLevel.HEStd_NotSet)
    p.SetRingDim(1 << 12)
    p.SetScalingTechnique(ScalingTechnique.FLEXIBLEAUTO)
    p.SetScalingModSize(59)
    p.SetFirstModSize(60)
    BDEPTH = 30                     # bootstrapping uses about 19 levels; about 10 remain for computation
    p.SetMultiplicativeDepth(BDEPTH)
    bc = GenCryptoContext(p)
    enable(bc, PKESchemeFeature.ADVANCEDSHE, PKESchemeFeature.FHE)
    bc.EvalBootstrapSetup([3, 3], [0, 0], 8)
    bk = bc.KeyGen()
    bc.EvalMultKeyGen(bk.secretKey)
    bc.EvalBootstrapKeyGen(bk.secretKey, 8)

vals = [m / 100 for m in marks]
z = bc.Encrypt(bk.publicKey, bc.MakeCKKSPackedPlaintext(vals, 1, BDEPTH - 3, None, 8))
blev = lambda c: BDEPTH - 1 - c.GetLevel()
before = blev(z)
with timed("EvalBootstrap"):
    zb = bc.EvalBootstrap(z)
pt = bc.Decrypt(bk.secretKey, zb)
pt.SetLength(len(marks))
after_vals = [round(v * 100, 2) for v in pt.GetRealPackedValue()]
table("Bootstrapping", ["", ("levels left", "right"), "values (×100)"], [
    ["before", before, marks],
    ["after EvalBootstrap", blev(zb), after_vals],
])
note("Same values, fresh level budget. The server used only public evaluation keys.\n"
     "At real 128-bit security (ring dimension 65,536), one bootstrap takes seconds\n"
     "and its keys take gigabytes. That cost is why bootstrapping is an active research area.")
takeaway("Packing, levels and bootstrapping are the three ideas behind every modern FHE application.\n"
         "Next: a complete case study, encrypted ML prediction.")
