"""Test-only reference arithmetic on edwards25519 (RFC 8032 section 5.1).

ATTACK TOOLING FOR EV-001, NOT LIBRARY CODE. It is deliberately independent of
robottrust.crypto: it derives the small-order points from the group structure
instead of copying constants, so it can check Agent 07's hand-written check.
It is slow, not constant-time and must never be used to sign anything real.
"""

from __future__ import annotations

import hashlib
import secrets

P = 2**255 - 19
L = 2**252 + 27742317777372353535851937790883648493   # prime order of the main subgroup
D = (-121665 * pow(121666, P - 2, P)) % P
SQRT_M1 = pow(2, (P - 1) // 4, P)

IDENT = (0, 1, 1, 0)   # extended coordinates (X, Y, Z, T)


def _inv(x: int) -> int:
    return pow(x, P - 2, P)


def add(p1, p2):
    """RFC 8032 section 5.1.4 addition (complete for edwards25519)."""
    x1, y1, z1, t1 = p1
    x2, y2, z2, t2 = p2
    a = (y1 - x1) * (y2 - x2) % P
    b = (y1 + x1) * (y2 + x2) % P
    c = t1 * 2 * D * t2 % P
    d = z1 * 2 * z2 % P
    e, f, g, h = b - a, d - c, d + c, b + a
    return (e * f % P, g * h % P, f * g % P, e * h % P)


def neg(p1):
    x, y, z, t = p1
    return ((-x) % P, y, z, (-t) % P)


def mul(s: int, p1):
    q = IDENT
    while s > 0:
        if s & 1:
            q = add(q, p1)
        p1 = add(p1, p1)
        s >>= 1
    return q


def eq(p1, p2) -> bool:
    x1, y1, z1, _ = p1
    x2, y2, z2, _ = p2
    return (x1 * z2 - x2 * z1) % P == 0 and (y1 * z2 - y2 * z1) % P == 0


def recover_x(y: int, sign: int, *, lenient: bool = False):
    """RFC 8032 section 5.1.3 step 2-4. lenient=True reduces y mod p and allows
    x = 0 with sign = 1 (models a sloppy decoder, to enumerate aliases)."""
    if y >= P:
        if not lenient:
            return None
        y %= P
    x2 = (y * y - 1) * _inv(D * y * y + 1) % P
    if x2 == 0:
        if sign and not lenient:
            return None
        return 0
    x = pow(x2, (P + 3) // 8, P)
    if (x * x - x2) % P != 0:
        x = x * SQRT_M1 % P
    if (x * x - x2) % P != 0:
        return None
    if (x & 1) != sign:
        x = P - x
    return x


def decompress(b: bytes, *, lenient: bool = False):
    if len(b) != 32:
        return None
    n = int.from_bytes(b, "little")
    sign, y = n >> 255, n & ((1 << 255) - 1)
    x = recover_x(y, sign, lenient=lenient)
    if x is None:
        return None
    y %= P
    return (x, y, 1, x * y % P)


def compress(p1) -> bytes:
    x, y, z, _ = p1
    zi = _inv(z)
    x, y = x * zi % P, y * zi % P
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


_GY = 4 * _inv(5) % P
B = (recover_x(_GY, 0), _GY, 1, recover_x(_GY, 0) * _GY % P)


def order_divides(p1, n: int) -> bool:
    return eq(mul(n, p1), IDENT)


def torsion_points():
    """All 8 points of E[8], derived from the group structure (not from constants).

    [L]Q kills the prime-order part of any point Q, leaving its torsion part.
    Keep trying random points until the torsion part has order exactly 8; its
    multiples are then all of E[8] (E[8] is cyclic of order 8 on edwards25519).
    """
    while True:
        q = decompress(secrets.token_bytes(32))
        if q is None:
            continue
        t = mul(L, q)
        if not order_divides(t, 4):
            pts = [mul(i, t) for i in range(8)]
            return pts


def point_order(p1) -> int:
    for n in (1, 2, 4, 8):
        if order_divides(p1, n):
            return n
    if order_divides(p1, L):
        return L
    return 8 * L  # mixed order (some divisor of 8L that is not handled above)


def hram(r_bytes: bytes, a_bytes: bytes, msg: bytes) -> int:
    return int.from_bytes(hashlib.sha512(r_bytes + a_bytes + msg).digest(), "little") % L


def sign_with_scalar(a: int, a_bytes: bytes, msg: bytes, r: int | None = None) -> bytes:
    """Ed25519-shaped signature with an explicit secret scalar and ANY public A.
    Used only to model a key holder whose public key carries torsion."""
    r = secrets.randbelow(L) if r is None else r
    rb = compress(mul(r, B))
    k = hram(rb, a_bytes, msg)
    s = (r + k * a) % L
    return rb + s.to_bytes(32, "little")


def verify_ref(a_bytes: bytes, msg: bytes, sig: bytes, *, cofactored: bool) -> bool:
    """Reference RFC 8032 verify. cofactored=True: [8][S]B = [8]R + [8][k]A."""
    a = decompress(a_bytes)
    r = decompress(sig[:32])
    s = int.from_bytes(sig[32:], "little")
    if a is None or r is None or s >= L:
        return False
    k = hram(sig[:32], a_bytes, msg)
    lhs = mul(s, B)
    rhs = add(r, mul(k, a))
    if cofactored:
        lhs, rhs = mul(8, lhs), mul(8, rhs)
    return eq(lhs, rhs)
