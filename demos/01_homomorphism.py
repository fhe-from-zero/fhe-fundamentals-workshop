"""Demo 1 · Homomorphism: can we compute on data without decrypting it?

Two classic schemes already allow ONE operation on encrypted data:
  * textbook RSA  → multiplication passes through encryption
  * Paillier      → addition passes through encryption
Fully homomorphic encryption asks for BOTH, as many times as we like.

Toy key sizes for teaching only. Never use these parameters (or textbook RSA) for real security.
Run:  python demos/01_homomorphism.py        (press Enter to advance)
      python demos/01_homomorphism.py --auto (no pauses)
"""
import math
import secrets

from presenter import banner, step, note, takeaway, table, console, short, pause

banner(1, "Homomorphism", "Can a server compute on numbers it cannot read?")

# ------------------------------------------------------------------ RSA
step("Step 1 · Textbook RSA multiplies through encryption",
     "The server holds Enc(a) and Enc(b). Can it produce Enc(a × b) without the key?")

p, q, e = 61, 53, 17
n, phi = p * q, (p - 1) * (q - 1)
d = pow(e, -1, phi)
rsa_enc = lambda m: pow(m, e, n)
rsa_dec = lambda c: pow(c, d, n)
table("RSA keys (toy size)", ["", "value"], [
    ["public key (n, e)", f"({n}, {e})"],
    ["private key d", f"[secret]{d}[/secret]"],
    ["Enc(m)", "m^e mod n"],
])

a, b = 7, 3
ca, cb = rsa_enc(a), rsa_enc(b)
pause("encrypt 7 and 3")
table("What the server sees", ["plaintext (hidden)", "ciphertext"], [[a, f"[cipher]{ca}[/cipher]"], [b, f"[cipher]{cb}[/cipher]"]])
pause("server multiplies the two ciphertexts")
prod = (ca * cb) % n
console.print(f"  Server computes  [cipher]{ca}[/cipher] × [cipher]{cb}[/cipher] mod {n} = [cipher]{prod}[/cipher]   [muted](never sees 7 or 3)[/muted]")
console.print(f"  Owner decrypts   → [good]{rsa_dec(prod)}[/good]   = 7 × 3 ✓\n")
note("Why it works:  (a^e)·(b^e) = (a·b)^e.  Multiplication passes straight through the encryption.")

pause("now try addition")
s = (ca + cb) % n
console.print(f"  Server computes  [cipher]{ca}[/cipher] + [cipher]{cb}[/cipher] mod {n} = [cipher]{s}[/cipher]")
console.print(f"  Owner decrypts   → [bad]{rsa_dec(s)}[/bad]   ✗  not 10. RSA cannot add.\n")
console.print("  [warn]Also:[/warn] textbook RSA is deterministic. Enc(7) is always "
              f"[cipher]{rsa_enc(7)}[/cipher], so equal values are visible to anyone.")

# ------------------------------------------------------------------ Paillier
step("Step 2 · Paillier adds through encryption",
     "Can a server add encrypted marks, e.g. total the marks of two students, without seeing them?")


def random_prime(bits):
    while True:
        c = secrets.randbits(bits) | (1 << (bits - 1)) | 1
        if all(c % k for k in range(3, int(c ** 0.5) + 1, 2)):
            return c


P, Q = random_prime(16), random_prime(16)
while Q == P:
    Q = random_prime(16)
N, N2 = P * Q, (P * Q) ** 2
lam = math.lcm(P - 1, Q - 1)
g = N + 1
L = lambda x: (x - 1) // N
mu = pow(L(pow(g, lam, N2)), -1, N)


def pai_enc(m):
    while True:
        r = secrets.randbelow(N)
        if r and math.gcd(r, N) == 1:
            return (pow(g, m, N2) * pow(r, N, N2)) % N2


pai_dec = lambda c: (L(pow(c, lam, N2)) * mu) % N
table("Paillier keys (toy size)", ["", "value"], [
    ["public key n", N],
    ["private key (λ, μ)", f"[secret]({lam}, {mu})[/secret]"],
    ["Enc(m)", "g^m · r^n mod n²   (r is fresh randomness every time)"],
])

m1, m2 = 35, 18
c1, c2 = pai_enc(m1), pai_enc(m2)
pause("encrypt the marks 35 and 18")
table("What the server sees", ["mark (hidden)", "ciphertext"], [[m1, f"[cipher]{short(c1)}[/cipher]"], [m2, f"[cipher]{short(c2)}[/cipher]"]])
pause("server multiplies ciphertexts, which ADDS the marks")
csum = (c1 * c2) % N2
console.print(f"  Server: Enc(35) × Enc(18) mod n² = [cipher]{short(csum)}[/cipher]")
console.print(f"  Owner decrypts → [good]{pai_dec(csum)}[/good]   = 35 + 18 ✓")
c5 = pow(c1, 3, N2)
console.print(f"  Server: Enc(35)³ → owner decrypts [good]{pai_dec(c5)}[/good]  = 3 × 35 ✓   [muted](plaintext × ciphertext also works)[/muted]\n")

pause("encrypt 35 again")
console.print(f"  Enc(35) first time : [cipher]{short(c1)}[/cipher]")
console.print(f"  Enc(35) second time: [cipher]{short(pai_enc(35))}[/cipher]")
console.print("  [good]Different every time[/good] (probabilistic), so equal marks stay hidden.\n")

pause("try multiplying two encrypted marks")
console.print("  To get Enc(35 × 18) the server would need to multiply the [italic]hidden[/italic] values.")
console.print("  Paillier offers no operation for that: [bad]addition only.[/bad]")

# ------------------------------------------------------------------ Summary
step("Step 3 · What we really want")
table("Homomorphic properties", ["scheme", ("add", "center"), ("multiply", "center"), ("how many times", "center"), "since"], [
    ["Textbook RSA", "[bad]✗[/bad]", "[good]✓[/good]", "unlimited", "1977"],
    ["Paillier", "[good]✓[/good]", "[bad]✗[/bad]", "unlimited", "1999"],
    ["[accent]Fully Homomorphic[/accent]", "[good]✓[/good]", "[good]✓[/good]", "unlimited", "[accent]2009 (Gentry)[/accent]"],
])
takeaway("Add + multiply is enough to compute ANY function (any circuit).\n"
         "Getting both, without limit, took 30 years. Demo 2 shows why: noise.")
