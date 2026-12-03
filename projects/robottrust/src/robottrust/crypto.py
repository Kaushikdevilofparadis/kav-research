"""Cryptographic building blocks. Every primitive comes from an established library:

- SHA-256 (FIPS 180-4) from Python's hashlib.
- Ed25519 (RFC 8032, pure, empty context) from pyca/cryptography.

Nothing in this file implements cryptography itself; it only wires library
calls together with the encodings fixed by manifest-spec.md.
"""

from __future__ import annotations

import hashlib
import os
import re

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

CHUNK_SIZE = 1024 * 1024  # read files 1 MiB at a time: memory stays flat for any file size
HEX64 = re.compile(r"[0-9a-f]{64}")  # used with fullmatch(): no ^/$ pitfalls


# ---------------------------------------------------------------- fingerprints

def sha256_fd(fd: int, limit: int | None = None) -> tuple[str, int]:
    """Stream SHA-256 over an already-open file descriptor.

    Returns (lowercase hex digest, number of bytes read). If `limit` is given we
    stop after limit+1 bytes: the caller only needs to know "more than limit",
    and this bounds work if an attacker grows the file while we read it.
    """
    h = hashlib.sha256()
    n = 0
    while True:
        want = CHUNK_SIZE if limit is None else min(CHUNK_SIZE, limit + 1 - n)
        if want <= 0:
            break
        chunk = os.read(fd, want)
        if not chunk:  # EOF
            break
        h.update(chunk)
        n += len(chunk)
    return h.hexdigest(), n


def sha256_file(path: str | os.PathLike) -> tuple[str, int]:
    """Convenience wrapper: open a file (no symlink following) and fingerprint it."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        return sha256_fd(fd)
    finally:
        os.close(fd)


# ---------------------------------------------------------------- key encodings

def public_key_raw(pub: Ed25519PublicKey) -> bytes:
    """The 32-byte RFC 8032 section 5.1.5 encoding of a public key."""
    return pub.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


def key_id(pub: Ed25519PublicKey | bytes) -> str:
    """spec section 1: key_id = lowercase_hex(SHA-256(raw 32-byte public key))."""
    raw = pub if isinstance(pub, bytes) else public_key_raw(pub)
    if len(raw) != 32:
        raise ValueError("Ed25519 public key must be 32 bytes")
    return hashlib.sha256(raw).hexdigest()


# --- Public-key encoding check (RFC 8032 section 5.1.3) -----------------------
# pyca/cryptography 50.0.1 accepts ANY 32 bytes as an Ed25519 public key, even
# bytes that are not a curve point, and low-order points such as the identity.
# With the identity key, one fixed signature (R = identity, S = 0) verifies for
# every message (Agent 04 review, F1). So before a key enters the trust root we
# check its ENCODING. This is validation arithmetic on public data, not a
# signing or verification primitive; it can only add rejections. It is a
# deliberate, reviewed exception to "no hand-rolled crypto" (see run summary).
_P = 2**255 - 19                                   # field prime
_D = (-121665 * pow(121666, _P - 2, _P)) % _P      # curve constant d
# y-coordinates of the 8 points of order 1, 2, 4 and 8. Any x sign is rejected.
_Y8 = int.from_bytes(bytes.fromhex(
    "26e8958fc2b227b045c3f489f2ef98f0d5dfac05d3c63339b13802886d53fc05"), "little")
_SMALL_ORDER_Y = {0, 1, _P - 1, _Y8, _P - _Y8}


def public_key_problem(raw: bytes) -> str | None:
    """Return why `raw` is not an acceptable trust-root key, or None if it is fine."""
    if len(raw) != 32:
        return "not 32 bytes"
    y = int.from_bytes(raw, "little") & ((1 << 255) - 1)   # top bit is the sign of x
    sign = raw[31] >> 7
    if y >= _P:
        return "non-canonical encoding (y >= p)"
    if y in _SMALL_ORDER_Y:
        return "low-order (small-subgroup) point"
    # Decodable iff x^2 = (y^2 - 1) / (d*y^2 + 1) has a square root mod p.
    x2 = (y * y - 1) * pow(_D * y * y + 1, _P - 2, _P) % _P
    if x2 == 0:
        return None if sign == 0 else "x = 0 with sign bit set"
    if pow(x2, (_P - 1) // 2, _P) != 1:                    # Euler's criterion
        return "not a point on edwards25519"
    return None


# Published-key denylist: HYGIENE, NOT A SECURITY CONTROL (RT-H001 v1.2, F-001).
# These public keys have private halves printed in RFC 8032, so anyone can sign as
# them. They are fine for testing the signature algorithm and never acceptable as
# trust anchors (EV-001 EV1-08). The list can never be complete: any key whose secret
# is published anywhere has the same problem. The real control is provisioning: only
# keys made by `robottrust keygen`, with key_id confirmed out of band.
_RFC8032_PUBLISHED = {
    # section 7.1 (pure Ed25519). TEST 1-3 cross-checked 2026-12-02 against the RFC's secrets.
    "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a": "RFC 8032 7.1 TEST 1",
    "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c": "RFC 8032 7.1 TEST 2",
    "fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025": "RFC 8032 7.1 TEST 3",
    "278117fc144c72340f67d0f2316e8386ceffbf2b2428c9c51fef7c597f1d426e": "RFC 8032 7.1 TEST 1024",
    "ec172b93ad5e563bf4932c70e1245034c35467ef2efd4d64ebf819683467e2bf": "RFC 8032 7.1 TEST SHA(abc)",
    # section 7.2 (Ed25519ctx vectors; the keys are ordinary Ed25519 keys). Derived from the
    # RFC's printed secrets with pyca/cryptography on 2026-12-02 (EV-004, F-001).
    "dfc9425e4f968f7f0c29f0259cf5f9aed6851c2bb4ad8bfb860cfee0ab248292": "RFC 8032 7.2 ctx foo/bar/foo2",
    "0f1d1274943b91415889152e893d80e93275a1fc0b65fd71b4b0dda10ad7d772": "RFC 8032 7.2 ctx foo3",
}


def _negated(pub_hex: str) -> str:
    """Encoding of -A (toggle the x-sign bit). Whoever knows a can sign as -A with
    scalar -a, so the denylist holds both encodings (EV-003 EV3-06). Not enough on its
    own: +-A plus any of the 8 small torsion points also signs under the same secret
    (mixed-order keys, EV1-03 / EV-005 EV5-03), and those are not detected yet."""
    raw = bytearray(bytes.fromhex(pub_hex))
    raw[31] ^= 0x80
    return raw.hex()


PUBLISHED_TEST_KEYS = frozenset(
    set(_RFC8032_PUBLISHED) | {_negated(h) for h in _RFC8032_PUBLISHED})


def public_key_from_hex(text: str) -> Ed25519PublicKey:
    """Parse the trust-root `public_key` field: 64 lowercase hex, a valid, non-low-order point.

    Remaining gap: mixed-order keys (prime-order point + small torsion) are not
    detected; that needs a scalar multiplication. Honestly generated keys never
    have torsion. Recorded as an open question.
    """
    if not isinstance(text, str) or not HEX64.fullmatch(text):
        raise ValueError("public_key must be 64 lowercase hex characters")
    raw = bytes.fromhex(text)
    why = public_key_problem(raw)
    if why:
        raise ValueError(f"unacceptable Ed25519 public key: {why}")
    return Ed25519PublicKey.from_public_bytes(raw)


# ---------------------------------------------------------------- key generation and storage

def generate_private_key() -> Ed25519PrivateKey:
    """Fresh Ed25519 key from the OS CSPRNG (inside pyca/cryptography / OpenSSL)."""
    return Ed25519PrivateKey.generate()


def write_private_key(key: Ed25519PrivateKey, path: str | os.PathLike) -> None:
    """Write the private key as unencrypted PKCS#8 PEM with mode 0600.

    The spec does not fix a private-key file format (finding F1); PKCS#8 is the
    standard container that pyca reads and writes. Safety properties:
    - O_CREAT|O_EXCL: never overwrite an existing key, never follow a planted symlink.
    - mode 0600 at creation, then fchmod to 0600 so the umask cannot loosen it.
    """
    data = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        os.fchmod(fd, 0o600)
        view = memoryview(data)
        while view:  # os.write may write fewer bytes than asked
            view = view[os.write(fd, view):]
        os.fsync(fd)
    finally:
        os.close(fd)


def load_private_key(path: str | os.PathLike) -> Ed25519PrivateKey:
    """Read a PKCS#8 PEM private key and insist that it is Ed25519."""
    with open(path, "rb") as f:
        key = serialization.load_pem_private_key(f.read(), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError("not an Ed25519 private key")
    return key


# ---------------------------------------------------------------- sign / verify

def sign(key: Ed25519PrivateKey, message: bytes) -> bytes:
    """Pure Ed25519 signature (64 bytes, R||S). Deterministic per RFC 8032."""
    return key.sign(message)


def verify(pub: Ed25519PublicKey, signature: bytes, message: bytes) -> bool:
    """True only if the signature is valid. pyca rejects S >= L (tested)."""
    try:
        pub.verify(signature, message)
    except InvalidSignature:
        return False
    return True
