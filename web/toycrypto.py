"""Tiny, deliberately insecure schemes used by the web pages (same ideas as demos/01 and demos/02)."""
import math
import secrets

# ------------------------------------------------------------------ textbook RSA (fixed toy key)
RSA_P, RSA_Q, RSA_E = 61, 53, 17
RSA_N = RSA_P * RSA_Q
RSA_D = pow(RSA_E, -1, (RSA_P - 1) * (RSA_Q - 1))
rsa_enc = lambda m: pow(m, RSA_E, RSA_N)
rsa_dec = lambda c: pow(c, RSA_D, RSA_N)


# ------------------------------------------------------------------ Paillier (fresh toy key per session)
def _prime(bits):
    while True:
        c = secrets.randbits(bits) | (1 << (bits - 1)) | 1
        if all(c % k for k in range(3, int(c ** 0.5) + 1, 2)):
            return c


def paillier_keygen(bits=16):
    p = _prime(bits)
    q = _prime(bits)
    while q == p:
        q = _prime(bits)
    n = p * q
    lam = math.lcm(p - 1, q - 1)
    n2 = n * n
    mu = pow((pow(n + 1, lam, n2) - 1) // n, -1, n)
    return {"n": n, "n2": n2, "lam": lam, "mu": mu}


def paillier_enc(k, m):
    n, n2 = k["n"], k["n2"]
    while True:
        r = secrets.randbelow(n)
        if r and math.gcd(r, n) == 1:
            return (pow(n + 1, m, n2) * pow(r, n, n2)) % n2


def paillier_dec(k, c):
    return (((pow(c, k["lam"], k["n2"]) - 1) // k["n"]) * k["mu"]) % k["n"]


# ------------------------------------------------------------------ LWE (small prime modulus)
LWE_Q, LWE_N = 257, 6


def rand_vec(k, q=LWE_Q):
    return [secrets.randbelow(q) for _ in range(k)]


def dot(a, s, q=LWE_Q):
    return sum(x * y for x, y in zip(a, s)) % q


def centred(x, q=LWE_Q):
    x %= q
    return x - q if x > q // 2 else x


def solve_mod_q(rows, rhs, q=LWE_Q):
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


def lwe_enc(secret, bit):
    a = rand_vec(LWE_N)
    e = secrets.randbelow(9) - 4
    return a, (dot(a, secret) + e + bit * (LWE_Q // 2)) % LWE_Q


def lwe_dec(secret, a, b):
    return 0 if abs(centred(b - dot(a, secret))) < LWE_Q // 4 else 1


# ------------------------------------------------------------------ integer toy scheme (DGHV-style) for multiplication
INT_T = 1000


def int_keygen(bits=64):
    return secrets.randbits(bits) | (1 << (bits - 1)) | 1


def int_enc(p, m):
    return m + INT_T * (secrets.randbelow(9) + 1) + p * secrets.randbits(128)


def cmod(x, mod):
    x %= mod
    return x - mod if x > mod // 2 else x


def int_dec(p, c):
    return cmod(c, p) % INT_T
