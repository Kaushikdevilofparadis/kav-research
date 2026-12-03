"""EV-005: adversarial review of RobotTrust v0.1.2 (commits d055ab1 and 75bccfa).

Scope: the extended published-key denylist (EV3-06 fix), the boolean-only `strict`
check (EV3-01 fix) and the new machine identity statements (identity.py).

Conventions as in EV-001 / EV-003: a test for an UNFIXED weakness asserts the desired
behaviour and is xfail(strict=True) with an EV5-NN id, so a fix turns it into
XPASS -> FAIL and forces EV-005 to be updated. Passing tests document behaviour that
holds. Everything runs in pytest tmp_path. Every private key is generated fresh at
test time; no private key or seed is stored here (only RFC 8032 PUBLIC keys, taken
from robottrust.crypto itself).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from conftest import CREATED, Release
from robottrust import crypto, identity
from robottrust import verify as verify_mod
from robottrust.canonical import SIGNING_PREFIX
from robottrust.manifest import build_manifest, sign_manifest, signature_file_bytes
from robottrust.verify import Reject, load_trust_root

import _ed25519_ref as E

ISSUED = "2026-12-03T00:00:00Z"
PUBLISHED = sorted(crypto._RFC8032_PUBLISHED)          # the 7 base keys the denylist names
T2 = (0, E.P - 1, 1, 0)                                # the unique point of order 2: (0, -1)
TORSION = E.torsion_points()                           # all of E[8], derived (not copied)


def _tr(path: Path, *hexkeys: str, labels=None) -> Path:
    labels = labels or [f"k{i}" for i in range(len(hexkeys))]
    path.write_text(json.dumps({"schema": "kav.robottrust.trustroot/1", "keys": [
        {"key_id": crypto.key_id(bytes.fromhex(h)), "label": lab, "public_key": h}
        for lab, h in zip(labels, hexkeys)]}))
    return path


def _hex(key) -> str:
    return crypto.public_key_raw(key.public_key()).hex()


def _plus(pub_hex: str, t) -> str:
    return E.compress(E.add(E.decompress(bytes.fromhex(pub_hex)), t)).hex()


def _scalar(key) -> int:
    h = hashlib.sha512(key.private_bytes_raw()).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    return a | (1 << 254)


# =====================================================================================
# EV5-03  The denylist matches 2 of the 16 encodings a published secret can sign for
# =====================================================================================

def test_ev5_order2_point_is_what_we_think():
    assert E.point_order(T2) == 2 and len({E.compress(t) for t in TORSION}) == 8


@pytest.mark.parametrize("pk", PUBLISHED, ids=[crypto._RFC8032_PUBLISHED[h] for h in PUBLISHED])
@pytest.mark.xfail(strict=True, reason="EV5-03: A + T (T of order 2) of a published key is not on "
                   "the exact-match denylist; the holder of a signs under it by choosing k even")
def test_ev5_03_published_key_plus_order2_torsion_refused(tmp_path, pk):
    with pytest.raises(Reject):
        load_trust_root(_tr(tmp_path / "tr.json", _plus(pk, T2)))


@pytest.mark.xfail(strict=True, reason="EV5-03: 98 of the 112 encodings +-A + T (T in E[8]) of "
                   "the 7 listed keys load; the denylist holds 14")
def test_ev5_03_every_torsion_and_sign_variant_refused(tmp_path):
    loaded = []
    for pk in PUBLISHED:
        a_pt = E.decompress(bytes.fromhex(pk))
        for base in (a_pt, E.neg(a_pt)):
            for t in TORSION:
                enc = E.compress(E.add(base, t)).hex()
                try:
                    load_trust_root(_tr(tmp_path / "tr.json", enc))
                    loaded.append(enc)
                except Reject:
                    pass
    assert loaded == []


def test_ev5_03_knowing_a_gives_accept_under_a_plus_order8_torsion(tmp_path):
    """Why EV5-03 matters, shown with a FRESH throwaway key (no published seed used):
    whoever knows the scalar a of A gets an ACCEPT under A + T8 by retrying the nonce
    until k = H(R||A'||M) mod L is a multiple of 8 (expected 8 tries). pyca/OpenSSL
    then accepts, so an exact-encoding denylist is evaded by any of 14 other encodings."""
    key = crypto.generate_private_key()
    a = _scalar(key)
    t8 = next(t for t in TORSION if E.point_order(t) == 8)
    a_prime = bytes.fromhex(_plus(_hex(key), t8))
    kid = crypto.key_id(a_prime)
    root = tmp_path / "root"
    (root / "config").mkdir(parents=True)
    (root / "config/params.yaml").write_bytes(b"rate: 99\n")
    m = build_manifest(root, release_id="example-nav-stack", release_seq=3,
                       release_version="0.3.0", publisher_key_id=kid, created=CREATED)
    pub = Ed25519PublicKey.from_public_bytes(a_prime)
    for _ in range(400):                                  # P(no success) = (7/8)^400, negligible
        sig = E.sign_with_scalar(a, a_prime, SIGNING_PREFIX + m)
        if crypto.verify(pub, sig, SIGNING_PREFIX + m):
            break
    (tmp_path / "m").write_bytes(m)
    (tmp_path / "s").write_bytes(signature_file_bytes(kid, sig))
    r = verify_mod.verify_release(_tr(tmp_path / "tr.json", a_prime.hex()),
                                  tmp_path / "m", tmp_path / "s", root)
    assert r.reason == "OK"


# =====================================================================================
# EV3-01 fix: boolean-only strict holds on the library and CLI paths
# =====================================================================================

class _Truthy:
    def __bool__(self):
        return False


@pytest.mark.parametrize("v", [_Truthy(), 0.0, (), b"", "False", None],
                         ids=["custom-falsy", "0.0", "empty-tuple", "empty-bytes", "str-False", "None"])
def test_ev5_strict_rejects_every_non_bool(release, v):
    (release.root / "config/backdoor").write_bytes(b"#!/bin/sh\n")
    with pytest.raises(verify_mod.UsageError):
        release.verify(strict=v)


# =====================================================================================
# identity.py
# =====================================================================================

@pytest.fixture
def two_robots(tmp_path):
    a, b = crypto.generate_private_key(), crypto.generate_private_key()
    tr = _tr(tmp_path / "tr.json", _hex(a), _hex(b),         # robot-001 = a, robot-002 = b
             labels=["robot-001", "robot-002"])                # since EV5-01: the label is the binding
    return a, b, tr


# EV5-01 fixed on Day 003: the trust-root label must equal machine_id (MACHINE_MISMATCH otherwise).
def test_ev5_01_another_trusted_robot_cannot_claim_robot_001(tmp_path, two_robots):
    _, b, tr = two_robots
    st = identity.build_statement("robot-001", b, ISSUED)      # robot-002's key, robot-001's name
    (tmp_path / "id.json").write_bytes(st)
    (tmp_path / "id.sig").write_bytes(identity.sign_statement(st, b))
    r = identity.verify_statement(tr, tmp_path / "id.json", tmp_path / "id.sig",
                                  expected_machine_id="robot-001")
    assert not r.ok


# EV5-02 (identity side): rejected here only because this publisher key's label is not a machine
# name. In a shared trust root where a publisher key is labelled like a machine, it still passes
# (EV-005 re-check, EV5-12). Separate trust roots are required.
# Still open on the release side (next test): the trust root has no key roles.
def test_ev5_02_release_publisher_key_cannot_make_identity_statement(release, tmp_path):
    st = identity.build_statement("robot-001", release.key, ISSUED)
    (tmp_path / "id.json").write_bytes(st)
    (tmp_path / "id.sig").write_bytes(identity.sign_statement(st, release.key))
    r = identity.verify_statement(release.trust_root, tmp_path / "id.json", tmp_path / "id.sig",
                                  expected_machine_id="robot-001")
    assert not r.ok


@pytest.mark.xfail(strict=True, reason="EV5-02: a robot identity key in a shared trust root "
                   "(README: 'the same trust root') signs a release that is ACCEPTED")
def test_ev5_02_robot_identity_key_cannot_sign_a_release(tmp_path, two_robots):
    _, b, tr = two_robots                                     # b is only meant to be robot-002's key
    root = tmp_path / "root"
    root.mkdir()
    (root / "evil_node").write_bytes(b"#!/bin/sh\necho attacker\n")
    m = build_manifest(root, release_id="example-nav-stack", release_seq=99, release_version="9.9.9",
                       publisher_key_id=crypto.key_id(b.public_key()), created=CREATED)
    (tmp_path / "m").write_bytes(m)
    (tmp_path / "s").write_bytes(sign_manifest(m, b))
    r = verify_mod.verify_release(tr, tmp_path / "m", tmp_path / "s", root)
    assert not r.ok


def test_ev5_identity_signature_cannot_pose_as_manifest_signature(release):
    """Backs the docstring's 'and the other way round' (only one direction was tested)."""
    sig = crypto.sign(release.key, identity.IDENTITY_PREFIX + release.manifest_bytes)
    release.sig.write_bytes(signature_file_bytes(release.kid, sig))
    assert release.verify().reason == "SIGNATURE_INVALID"


def test_ev5_identity_trailing_newline_is_malformed_after_signature(tmp_path, two_robots):
    a, _, tr = two_robots
    st = identity.build_statement("robot-001", a, ISSUED) + b"\n"
    (tmp_path / "id.json").write_bytes(st)
    (tmp_path / "id.sig").write_bytes(signature_file_bytes(
        crypto.key_id(a.public_key()), crypto.sign(a, identity.IDENTITY_PREFIX + st)))
    assert identity.verify_statement(tr, tmp_path / "id.json", tmp_path / "id.sig").reason \
        == "STATEMENT_MALFORMED"


def test_ev5_identity_issued_is_not_checked_against_any_clock(tmp_path, two_robots):
    """Documents behaviour: a statement 'issued' in year 9999 verifies. Consistent with the
    docstring ('informational only'); relying parties must not read it as a time."""
    a, _, tr = two_robots
    st = identity.build_statement("robot-001", a, "9999-12-31T23:59:59Z")
    (tmp_path / "id.json").write_bytes(st)
    (tmp_path / "id.sig").write_bytes(identity.sign_statement(st, a))
    assert identity.verify_statement(tr, tmp_path / "id.json", tmp_path / "id.sig").ok
