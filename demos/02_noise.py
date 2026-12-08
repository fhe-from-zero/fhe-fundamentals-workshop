"""Demo 2 · Noise: the idea that makes FHE secure, and the problem it creates.

Part A  Learning With Errors (LWE): without noise, a system of equations is solved instantly.
        Add a little noise and the same problem becomes hard. This is the problem behind
        the post-quantum standard ML-KEM (Kyber) AND behind today's FHE schemes.
Part B  Computing on noisy ciphertexts: additions grow the noise slowly, multiplications
        grow it explosively, until decryption returns garbage.

Toy sizes for teaching only. Not secure.
Run:  python demos/02_noise.py   (add --auto to play without pauses)
"""
import secrets

from presenter import banner, step, note, takeaway, table, console, bar, pause, short

banner(2, "Noise", "Why hiding data in noise is secure, and why noise is FHE's biggest problem")

q = 257          # a small prime modulus
n = 6            # length of the secret vector


def rand_vec(k):
    return [secrets.randbelow(q) for _ in range(k)]


def dot(a, s):
    return sum(x * y for x, y in zip(a, s)) % q


def solve_mod_q(rows, rhs):
    """Gaussian elimination modulo the prime q. Returns the solution vector or None."""
    m = [r[:] + [v] for r, v in zip(rows, rhs)]
    k = len(m[0]) - 1
    for col in range(k):
        piv = next((i for i in range(col, len(m)) if m[i][col] % q), None)
        if piv is None:
            return None
        m[col], m[piv] = m[piv], m[col]
        inv = pow(m[col][col], -1, q)
        m[col] = [(x * inv) % q for x in m[col]]
        for i in range(len(m)):
            if i != col and m[i][col]:
                f = m[i][col]
                m[i] = [(x - f * y) % q for x, y in zip(m[i], m[col])]
    return [m[i][k] for i in range(k)]


secret = rand_vec(n)

# ------------------------------------------------------------------ Part A
step("Step 1 · Equations without noise are easy",
     "An attacker sees pairs (a, b) with b = a · s mod q. Can they find the secret s?")
rows = [rand_vec(n) for _ in range(n)]
rhs = [dot(a, secret) for a in rows]
table(f"What the attacker sees (q = {q})", ["equation", "a (public)", "b = a·s mod q"],
      [[i + 1, a, b] for i, (a, b) in enumerate(zip(rows, rhs))])
pause("attacker runs Gaussian elimination")
found = solve_mod_q(rows, rhs)
console.print(f"  Recovered s = [bad]{found}[/bad]")
console.print(f"  Real secret = [secret]{secret}[/secret]   → [bad]broken instantly[/bad] (school algebra)\n")

step("Step 2 · Add a little noise and the same attack fails",
     "Now b = a · s + e mod q, where e is a small random error (between −3 and +3).")
errs = [secrets.randbelow(7) - 3 for _ in range(n)]
rhs_noisy = [(dot(a, secret) + e) % q for a, e in zip(rows, errs)]
table("What the attacker sees now", ["equation", "b (noisy)", "hidden error e"],
      [[i + 1, b, f"[muted]{e:+d}[/muted]"] for i, (b, e) in enumerate(zip(rhs_noisy, errs))])
pause("attacker runs the same algorithm")
found2 = solve_mod_q(rows, rhs_noisy)
console.print(f"  Recovered s = [warn]{found2}[/warn]")
console.print(f"  Real secret = [secret]{secret}[/secret]   → [good]{'wrong: the noise scrambles the answer' if found2 != secret else 'lucky guess'}[/good]\n")
note("This is the Learning With Errors (LWE) problem (Regev, 2005).\n"
     "With real sizes (hundreds of unknowns), no known algorithm, classical or quantum, solves it efficiently.\n"
     "ML-KEM (Kyber, NIST FIPS 203) uses a structured version of it: Module-LWE with q = 3329.\n"
     "Today's FHE schemes (BFV, BGV, CKKS) use Ring-LWE: same idea, same family.")

# ------------------------------------------------------------------ Part B-1: LWE encryption + addition
step("Step 3 · Encrypting with LWE: the noise rides along",
     "Encrypt a bit m as (a, b = a·s + e + m·⌊q/2⌋). Decrypt: b − a·s is near 0 → 0, near q/2 → 1.")


def lwe_enc(bit):
    a = rand_vec(n)
    e = secrets.randbelow(9) - 4                      # noise in [-4, 4]
    return a, (dot(a, secret) + e + bit * (q // 2)) % q, e


def centred(x):
    x %= q
    return x - q if x > q // 2 else x


def lwe_dec(a, b):
    v = centred(b - dot(a, secret))
    return 0 if abs(v) < q // 4 else 1


a0, b0, e0 = lwe_enc(1)
console.print(f"  Enc(1) = a: [cipher]{a0}[/cipher], b: [cipher]{b0}[/cipher]    decrypts to [good]{lwe_dec(a0, b0)}[/good]   [muted](hidden noise {e0:+d})[/muted]")
console.print(f"  Decryption works while |noise| < q/4 = {q // 4}.\n")

pause("add ciphertexts together (adds the bits, mod 2, and adds the noise)")
acc_a, acc_b, true_bit = [0] * n, 0, 0
rows_out, checkpoints, failed_at = [], {1, 5, 10, 25, 50, 100, 200, 400, 800}, None
for k in range(1, 5001):
    bit = secrets.randbelow(2)
    a, b, _ = lwe_enc(bit)
    acc_a = [(x + y) % q for x, y in zip(acc_a, a)]
    acc_b = (acc_b + b) % q
    true_bit ^= bit
    ok = lwe_dec(acc_a, acc_b) == true_bit
    if k in checkpoints or not ok:
        v = centred(acc_b - dot(acc_a, secret) - true_bit * (q // 2))
        rows_out.append([k, bar(abs(v), q // 4, 30), "[good]✓[/good]" if ok else "[bad]✗ wrong bit[/bad]"])
    if not ok:
        failed_at = k
        break
table("Adding encrypted bits", [("ciphertexts added", "right"), "noise vs budget (q/4)", "decrypts correctly?"], rows_out)
note(f"Each addition adds a little noise. After {failed_at} additions it crossed q/4 and the bit flipped."
     if failed_at else "Each addition adds a little noise; keep adding and it eventually crosses q/4.")

# ------------------------------------------------------------------ Part B-2: multiplication
step("Step 4 · Multiplication makes noise explode",
     "What happens when we MULTIPLY encrypted values again and again?")
console.print("  [muted]A tiny integer scheme (DGHV-style, 2010) makes this visible: c = m + t·r + p·k,"
              " secret key p, noise r.[/muted]\n")
t, p = 1000, secrets.randbits(64) | (1 << 63) | 1


def enc_int(m):
    return m + t * (secrets.randbelow(9) + 1) + p * secrets.randbits(128)


def cmod(x, mod):
    x %= mod
    return x - mod if x > mod // 2 else x


dec_int = lambda c: cmod(c, p) % t
budget_bits = (p // 2).bit_length()
c, noise, expect = enc_int(2), None, 2
noise = cmod(c, p)
rows_out = []
for k in range(1, 8):
    f = enc_int(2)
    c, noise, expect = c * f, noise * cmod(f, p), (expect * 2) % t
    bits = abs(noise).bit_length()
    got = dec_int(c)
    rows_out.append([f"× {k}", bar(bits, budget_bits, 30), got, expect, "[good]✓[/good]" if got == expect else "[bad]✗ garbage[/bad]"])
pause("multiply an encrypted 2 by itself seven times")
table("Multiplying encrypted 2s", ["step", "noise bits vs budget", ("decrypts to", "right"), ("expected", "right"), ""], rows_out)
note("Addition: noise grows a little (adds).  Multiplication: noise grows a lot (multiplies).\n"
     "Real FHE schemes manage this with a modulus chain ('levels') and, when levels run out,\n"
     "BOOTSTRAPPING: refreshing the noise without decrypting (Gentry, 2009). Demo 3 shows both.")
takeaway("Noise is what makes lattice cryptography secure, even against quantum computers.\n"
         "Managing that same noise is the central engineering problem of FHE.")
