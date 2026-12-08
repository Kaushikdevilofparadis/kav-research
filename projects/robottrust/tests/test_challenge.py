"""Challenge-response identity proofs (v0.1.3). Keys are throwaway, made per test."""

import json

import pytest

from robottrust import crypto
from robottrust.challenge import REASON_CODES, RESPONSE_PREFIX, Verifier, respond
from robottrust.identity import IDENTITY_PREFIX, build_statement, sign_statement
from robottrust.manifest import signature_file_bytes


class Clock:
    def __init__(self, t=1_800_000_000):
        self.t = t

    def __call__(self):
        return self.t


@pytest.fixture
def lab(tmp_path):
    keys = {"robot-001": crypto.generate_private_key(), "robot-002": crypto.generate_private_key()}
    tr = tmp_path / "trust-root.json"
    tr.write_text(json.dumps({"schema": "kav.robottrust.trustroot/1", "keys": [
        {"key_id": crypto.key_id(k.public_key()), "label": n,
         "public_key": crypto.public_key_raw(k.public_key()).hex()} for n, k in keys.items()]}))
    clock = Clock()
    return keys, tr, clock, Verifier("verifier-a", tr, ttl=60, clock=clock)


def code(res):
    return res.reason


def test_live_answer_accepted_once(lab):
    keys, _, _, v = lab
    ch = v.issue("robot-001")
    r, s = respond(ch, keys["robot-001"])
    assert code(v.verify(ch, r, s)) == "OK"
    assert code(v.verify(ch, r, s)) == "CHALLENGE_REUSED"


def test_each_challenge_has_a_fresh_256_bit_nonce(lab):
    _, _, _, v = lab
    nonces = {json.loads(v.issue("robot-001"))["nonce"] for _ in range(200)}
    assert len(nonces) == 200 and all(len(n) == 64 for n in nonces)


def test_old_answer_to_new_question(lab):
    keys, _, _, v = lab
    old = v.issue("robot-001")
    r, s = respond(old, keys["robot-001"])
    assert code(v.verify(v.issue("robot-001"), r, s)) == "NONCE_MISMATCH"


def test_expiry_boundary(lab):
    keys, _, clock, v = lab
    ch = v.issue("robot-001")
    r, s = respond(ch, keys["robot-001"])
    clock.t += 60
    assert code(v.verify(ch, r, s)) == "OK"            # exactly at expiry: still valid
    ch = v.issue("robot-001")
    r, s = respond(ch, keys["robot-001"])
    clock.t += 61
    assert code(v.verify(ch, r, s)) == "CHALLENGE_EXPIRED"


def test_expired_rejection_does_not_consume_and_late_retry_stays_rejected(lab):
    keys, _, clock, v = lab
    ch = v.issue("robot-001")
    r, s = respond(ch, keys["robot-001"])
    clock.t += 3600
    assert code(v.verify(ch, r, s)) == "CHALLENGE_EXPIRED"
    assert code(v.verify(ch, r, s)) == "CHALLENGE_EXPIRED"


def test_answer_for_another_verifier(lab):
    keys, tr, clock, va = lab
    vb = Verifier("verifier-b", tr, ttl=60, clock=clock)
    r, s = respond(vb.issue("robot-001"), keys["robot-001"])
    assert code(va.verify(va.issue("robot-001"), r, s)) == "VERIFIER_MISMATCH"


def test_challenge_not_issued_by_this_verifier(lab):
    keys, tr, clock, va = lab
    vb = Verifier("verifier-a", tr, ttl=60, clock=clock)       # same name, different memory
    ch = vb.issue("robot-001")
    r, s = respond(ch, keys["robot-001"])
    assert code(va.verify(ch, r, s)) == "CHALLENGE_UNKNOWN"


def test_tampered_session_challenge_is_unknown(lab):
    keys, _, _, v = lab
    ch = v.issue("robot-001")
    obj = json.loads(ch)
    obj["expires"] += 10**6
    from robottrust.canonical import canonical_bytes
    forged = canonical_bytes(obj)
    r, s = respond(forged, keys["robot-001"])
    assert code(v.verify(forged, r, s)) == "CHALLENGE_UNKNOWN"


@pytest.mark.parametrize("claim", [None, "robot-002"])
def test_other_robot_cannot_answer_for_robot_001(lab, claim):
    keys, _, _, v = lab
    ch = v.issue("robot-001")
    r, s = respond(ch, keys["robot-002"], claim=claim)          # None = lies and claims robot-001
    assert code(v.verify(ch, r, s)) == "MACHINE_MISMATCH"


def test_untrusted_key(lab):
    _, _, _, v = lab
    ch = v.issue("robot-001")
    r, s = respond(ch, crypto.generate_private_key())
    assert code(v.verify(ch, r, s)) == "KEY_UNTRUSTED"


def test_tampered_response_fails_signature(lab):
    keys, _, _, v = lab
    ch = v.issue("robot-001")
    r, s = respond(ch, keys["robot-001"])
    assert code(v.verify(ch, r.replace(b"verifier-a", b"verifier-b"), s)) == "SIGNATURE_INVALID"


def test_identity_statement_is_not_a_response(lab):
    keys, _, _, v = lab
    ch = v.issue("robot-001")
    st = build_statement("robot-001", keys["robot-001"], "2026-12-08T00:00:00Z")
    assert code(v.verify(ch, st, sign_statement(st, keys["robot-001"]))) == "SIGNATURE_INVALID"


def test_response_signed_under_identity_prefix_rejected(lab):
    keys, _, _, v = lab
    ch = v.issue("robot-001")
    r, _ = respond(ch, keys["robot-001"])
    k = keys["robot-001"]
    wrong = signature_file_bytes(crypto.key_id(k.public_key()), crypto.sign(k, IDENTITY_PREFIX + r))
    assert code(v.verify(ch, r, wrong)) == "SIGNATURE_INVALID"


def test_prefixes_are_distinct_and_not_prefixes_of_each_other():
    from robottrust.canonical import SIGNING_PREFIX
    ps = [RESPONSE_PREFIX, IDENTITY_PREFIX, SIGNING_PREFIX]
    assert len(set(ps)) == 3
    assert not any(a != b and b.startswith(a) for a in ps for b in ps)


@pytest.mark.parametrize("bad", [None, b"", b"x" * 202, "text"])
def test_malformed_signature(lab, bad):
    keys, _, _, v = lab
    ch = v.issue("robot-001")
    r, _ = respond(ch, keys["robot-001"])
    assert code(v.verify(ch, r, bad)) in {"SIGNATURE_INVALID", "IO_ERROR"}
    assert not v.verify(ch, r, bad).ok


def test_oversized_response(lab):
    keys, _, _, v = lab
    k = keys["robot-001"]
    big = b"{" + b" " * 5000 + b"}"
    sig = signature_file_bytes(crypto.key_id(k.public_key()), crypto.sign(k, RESPONSE_PREFIX + big))
    assert code(v.verify(v.issue("robot-001"), big, sig)) == "RESPONSE_MALFORMED"


def test_reason_codes_are_declared():
    assert {"CHALLENGE_REUSED", "NONCE_MISMATCH", "CHALLENGE_EXPIRED", "VERIFIER_MISMATCH"} <= set(REASON_CODES)


@pytest.mark.parametrize("ttl", [0, -1, 3601, 1.5])
def test_ttl_bounds(lab, ttl):
    _, tr, _, _ = lab
    with pytest.raises(ValueError):
        Verifier("verifier-a", tr, ttl=ttl)
