"""EV-001 priority 1: Agent 07's hand-written Ed25519 public-key check.

Findings exercised here (see evaluations/EV-001-security-robottrust-v0.1.md):
  EV1-01  the check is correct for every small-order / non-canonical encoding (passing tests)
  EV1-02  the check is load-bearing for ALL 8 small-order points, not just the identity
  EV1-03  mixed-order keys pass the check (xfail, strict); no outsider forgery observed;
          key holder can create cross-implementation verdict divergence
Keys are generated in memory only. No private key is written anywhere.
"""

from __future__ import annotations

import json
import secrets

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

import _ed25519_ref as E
from conftest import CREATED, Release
from robottrust import crypto
from robottrust.canonical import SIGNING_PREFIX, canonical_bytes

TORSION = E.torsion_points()                       # derived, not copied
TORSION_ENC = {E.compress(t): E.point_order(t) for t in TORSION}


def pyca_verifies(a_bytes: bytes, msg: bytes, sig: bytes) -> bool:
    try:
        Ed25519PublicKey.from_public_bytes(a_bytes).verify(sig, msg)
        return True
    except Exception:
        return False


def all_aliases(point) -> set[bytes]:
    """Every 32-byte string that a lenient decoder maps to `point`:
    y and y+p (if < 2^255), each with sign bit 0 and 1."""
    x, y = E.compress(point), None
    n = int.from_bytes(x, "little") & ((1 << 255) - 1)
    out = set()
    for yy in (n, n + E.P):
        if yy >= 1 << 255:
            continue
        for sign in (0, 1):
            enc = (yy | (sign << 255)).to_bytes(32, "little")
            dec = E.decompress(enc, lenient=True)
            if dec is not None and E.eq(dec, point):
                out.add(enc)
    return out


# ------------------------------------------------------------- EV1-01: arithmetic is right

def test_ev1_01_torsion_derivation_matches_known_structure():
    assert len(TORSION_ENC) == 8
    assert sorted(TORSION_ENC.values()) == [1, 2, 4, 4, 8, 8, 8, 8]


def test_ev1_01_every_small_order_encoding_and_alias_is_rejected():
    aliases = set().union(*(all_aliases(t) for t in TORSION))
    # 8 canonical + identity/order-2 with sign bit + y=p (y=0 alias) and y=p+1 (y=1 alias)
    assert len(aliases) >= 8
    for enc in aliases:
        assert crypto.public_key_problem(enc) is not None, enc.hex()


def test_ev1_01_every_y_ge_p_encoding_is_rejected():
    for y in range(E.P, 1 << 255):                  # 19 values
        for sign in (0, 1):
            enc = (y | (sign << 255)).to_bytes(32, "little")
            assert crypto.public_key_problem(enc) == "non-canonical encoding (y >= p)"


def test_ev1_01_check_agrees_with_reference_decoder_on_random_encodings():
    """For random 32-byte strings: accepted by the check <=> strictly decodable and
    not small-order. Roughly half of random strings are on the curve."""
    accepted = 0
    for _ in range(3000):
        enc = secrets.token_bytes(32)
        pt = E.decompress(enc)
        expect_ok = pt is not None and E.point_order(pt) not in (1, 2, 4, 8)
        assert (crypto.public_key_problem(enc) is None) == expect_ok, enc.hex()
        accepted += expect_ok
    assert 1200 < accepted < 1800  # sanity: the sample really exercised both branches


def test_ev1_01_honest_keys_are_prime_order_and_accepted():
    for _ in range(50):
        a = crypto.public_key_raw(crypto.generate_private_key().public_key())
        assert crypto.public_key_problem(a) is None
        assert E.order_divides(E.decompress(a), E.L)


# ------------------------------------------------------------- EV1-02: check is load-bearing

def _forge_release_under(release: Release, a_bytes: bytes, max_tries: int = 400) -> bool:
    """Outsider with NO private key: grind release_version until a fixed forgery
    (R = identity, S = 0) verifies under pyca, then install it. Works iff
    [k]A = identity, i.e. ord(A) divides k: probability 1/ord(A) per try."""
    kid = crypto.key_id(a_bytes)
    value = json.loads(release.manifest_bytes)
    value["publisher_key_id"] = kid
    forged_sig = E.compress(E.IDENT) + bytes(32)
    for i in range(max_tries):
        value["release_version"] = f"9.9.{i}"
        data = canonical_bytes(value)
        if pyca_verifies(a_bytes, SIGNING_PREFIX + data, forged_sig):
            release.manifest.write_bytes(data)
            release.sig.write_bytes(f"ed25519 {kid} {forged_sig.hex()}\n".encode())
            release.trust_root.write_text(json.dumps({
                "schema": "kav.robottrust.trustroot/1",
                "keys": [{"key_id": kid, "label": "misconfigured", "public_key": a_bytes.hex()}]}))
            return True
    return False


@pytest.mark.parametrize("enc", sorted(TORSION_ENC), ids=lambda b: f"order{TORSION_ENC[b]}-{b.hex()[:6]}")
def test_ev1_02_every_small_order_key_gives_universal_forgery_without_the_check(tmp_path, enc, monkeypatch):
    rel = Release(tmp_path)
    # attacker-chosen artifact content, re-hashed into an unsigned manifest
    (rel.root / "config/params.yaml").write_bytes(b"rate: 9999\n")
    value = json.loads(rel.manifest_bytes)
    import hashlib
    value["artifacts"][0]["sha256"] = hashlib.sha256(b"rate: 9999\n").hexdigest()
    value["artifacts"][0]["size"] = 11
    rel.manifest_bytes = canonical_bytes(value)
    assert _forge_release_under(rel, enc), "forgery search failed"
    # With Agent 07's check: rejected at the trust root.
    assert rel.verify().reason == "TRUST_ROOT_INVALID"
    # Without it (monkeypatched away): the forged release is ACCEPTED.
    monkeypatch.setattr(crypto, "public_key_problem", lambda raw: None)
    assert rel.verify().reason == "OK"


# ------------------------------------------------------------- EV1-03: mixed-order keys

def _mixed_key():
    a = secrets.randbelow(E.L - 1) + 1
    t8 = next(t for t in TORSION if TORSION_ENC[E.compress(t)] == 8)
    A = E.add(E.mul(a, E.B), t8)
    return a, E.compress(A)


@pytest.mark.xfail(strict=True, reason="EV1-03: mixed-order (prime-order + torsion) keys pass the trust-root check")
def test_ev1_03_mixed_order_key_rejected_at_trust_root(release):
    _, a_bytes = _mixed_key()
    assert E.point_order(E.decompress(a_bytes)) == 8 * E.L
    from robottrust.verify import Reject, load_trust_root
    release.trust_root.write_text(json.dumps({"schema": "kav.robottrust.trustroot/1", "keys": [
        {"key_id": crypto.key_id(a_bytes), "label": "mixed", "public_key": a_bytes.hex()}]}))
    with pytest.raises(Reject):
        load_trust_root(release.trust_root)


def test_ev1_03_no_outsider_forgery_under_mixed_order_key():
    """The small-subgroup tricks that break low-order keys, tried against a
    mixed-order key under pyca: R in {-[j]A' torsion guesses, all 8 torsion
    points}, S = 0, over 64 messages each. Observed successes must be zero.
    (Evidence, not proof: the argument is in EV-001 section EV1-03.)"""
    _, a_bytes = _mixed_key()
    a_pt = E.decompress(a_bytes)
    t_part = E.mul(E.L, a_pt)                        # attacker CAN compute the torsion part
    candidates = [E.compress(t) for t in TORSION]
    candidates += [E.compress(E.neg(E.mul(j, t_part))) for j in range(8)]
    hits = 0
    for i in range(64):
        msg = SIGNING_PREFIX + b'{"x":%d}' % i
        for rb in candidates:
            for s in (0, 1):
                hits += pyca_verifies(a_bytes, msg, rb + s.to_bytes(32, "little"))
    assert hits == 0


def test_ev1_03_same_tricks_do_succeed_against_a_pure_order8_key():
    """Control for the test above: the harness can detect a forgery."""
    a_bytes = next(e for e, o in TORSION_ENC.items() if o == 8)
    hits = sum(pyca_verifies(a_bytes, SIGNING_PREFIX + b"%d" % i, E.compress(E.IDENT) + bytes(32))
               for i in range(64))
    assert hits > 0


def test_ev1_03_key_holder_can_make_verdicts_diverge_across_implementations():
    """What a mixed-order key DOES enable, for its holder only: honest-looking
    RFC 8032 signatures that a cofactored verifier accepts and pyca (cofactorless)
    rejects about 7/8 of the time, plus ground signatures both accept. Two
    conforming RFC 8032 verifiers then disagree on the same (key, message, sig)."""
    a, a_bytes = _mixed_key()
    msg = SIGNING_PREFIX + b'{"release":"x"}'
    outcomes = set()
    for _ in range(40):
        sig = E.sign_with_scalar(a, a_bytes, msg)
        assert E.verify_ref(a_bytes, msg, sig, cofactored=True)
        outcomes.add(pyca_verifies(a_bytes, msg, sig))
        if outcomes == {True, False}:
            break
    assert outcomes == {True, False}


def test_ev1_03_pyca_itself_loads_mixed_and_small_order_keys():
    """Characterisation: pyca 50.x does not validate points at load time."""
    _, a_bytes = _mixed_key()
    Ed25519PublicKey.from_public_bytes(a_bytes)
    for enc in TORSION_ENC:
        Ed25519PublicKey.from_public_bytes(enc)
