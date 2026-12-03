"""Mission 001: machine identity statements. Valid, invalid signature, wrong key,
tampered statement, plus the cross-protocol and binding cases."""

import json

import pytest

from robottrust import crypto, identity
from robottrust.canonical import SIGNING_PREFIX
from robottrust.manifest import signature_file_bytes

ISSUED = "2026-12-03T00:00:00Z"


def trust_root(path, *entries):
    """entries: (machine_id label, public key) pairs. The label is the binding (EV5-01)."""
    path.write_text(json.dumps({"schema": "kav.robottrust.trustroot/1", "keys": [
        {"key_id": crypto.key_id(p), "label": label,
         "public_key": crypto.public_key_raw(p).hex()} for label, p in entries]}))
    return path


@pytest.fixture
def robot(tmp_path):
    key = crypto.generate_private_key()
    st = identity.build_statement("robot-001", key, ISSUED)
    (tmp_path / "id.json").write_bytes(st)
    (tmp_path / "id.sig").write_bytes(identity.sign_statement(st, key))
    trust_root(tmp_path / "tr.json", ("robot-001", key.public_key()))

    class R:
        pass
    r = R()
    r.key, r.dir = key, tmp_path
    r.st, r.sig, r.tr = tmp_path / "id.json", tmp_path / "id.sig", tmp_path / "tr.json"
    r.verify = lambda **kw: identity.verify_statement(r.tr, r.st, r.sig, **kw)
    return r


def test_valid_statement_verifies(robot):
    res = robot.verify(expected_machine_id="robot-001")
    assert res.ok and res.reason == "OK"
    assert res.details["machine_id"] == "robot-001"


def test_invalid_signature_rejected(robot):
    line = robot.sig.read_bytes()
    bad = bytearray(line)
    bad[100] = ord("0") if bad[100] != ord("0") else ord("1")   # one hex digit of the signature
    robot.sig.write_bytes(bytes(bad))
    assert robot.verify().reason == "SIGNATURE_INVALID"


def test_wrong_key_rejected(robot):
    """A different key signs the same claim ("I am robot-001"): it is not trusted."""
    imposter = crypto.generate_private_key()
    st = identity.build_statement("robot-001", imposter, ISSUED)
    robot.st.write_bytes(st)
    robot.sig.write_bytes(identity.sign_statement(st, imposter))
    assert robot.verify().reason == "KEY_UNTRUSTED"


def test_tampered_statement_rejected(robot):
    robot.st.write_bytes(robot.st.read_bytes().replace(b"robot-001", b"robot-002"))
    assert robot.verify().reason == "SIGNATURE_INVALID"


def test_signature_checked_before_parsing(robot):
    robot.st.write_bytes(b"{not json")
    assert robot.verify().reason == "SIGNATURE_INVALID"


def test_manifest_signature_cannot_pose_as_identity(robot):
    """Same key, same bytes, but signed with the manifest prefix: must not verify."""
    st = robot.st.read_bytes()
    kid = crypto.key_id(robot.key.public_key())
    robot.sig.write_bytes(signature_file_bytes(kid, crypto.sign(robot.key, SIGNING_PREFIX + st)))
    assert robot.verify().reason == "SIGNATURE_INVALID"


def test_prefixes_are_distinct_and_neither_is_a_prefix_of_the_other():
    a, b = identity.IDENTITY_PREFIX, SIGNING_PREFIX
    assert a != b and not a.startswith(b) and not b.startswith(a)


def test_statement_naming_another_key_rejected(robot, tmp_path):
    """Both keys trusted; key B signs a statement that names key A."""
    other = crypto.generate_private_key()
    trust_root(robot.tr, ("robot-001", robot.key.public_key()), ("robot-002", other.public_key()))
    st = robot.st.read_bytes()                                   # names robot.key
    kid_b = crypto.key_id(other.public_key())
    robot.sig.write_bytes(signature_file_bytes(kid_b, crypto.sign(other, identity.IDENTITY_PREFIX + st)))
    assert robot.verify().reason == "KEY_ID_MISMATCH"


def test_signer_refuses_statement_for_another_key(robot):
    with pytest.raises(identity.StatementError):
        identity.sign_statement(robot.st.read_bytes(), crypto.generate_private_key())


def test_machine_mismatch(robot):
    assert robot.verify(expected_machine_id="robot-002").reason == "MACHINE_MISMATCH"


def test_non_canonical_statement_rejected(robot):
    obj = json.loads(robot.st.read_bytes())
    pretty = json.dumps(obj, indent=2).encode()
    robot.st.write_bytes(pretty)
    robot.sig.write_bytes(signature_file_bytes(
        crypto.key_id(robot.key.public_key()), crypto.sign(robot.key, identity.IDENTITY_PREFIX + pretty)))
    assert robot.verify().reason == "STATEMENT_MALFORMED"


@pytest.mark.parametrize("machine_id", ["", "Robot-001", "robot 001", "-robot", "r" * 129])
def test_bad_machine_ids_refused_by_builder(machine_id):
    with pytest.raises(identity.StatementError):
        identity.build_statement(machine_id, crypto.generate_private_key(), ISSUED)


def test_missing_files(robot):
    robot.sig.unlink()
    assert robot.verify().reason == "SIGNATURE_MISSING"
    robot.st.unlink()
    assert robot.verify().reason == "STATEMENT_MISSING"
    robot.tr.unlink()
    assert robot.verify().reason == "TRUST_ROOT_MISSING"


def test_published_key_trust_root_refused(robot):
    published = sorted(crypto.PUBLISHED_TEST_KEYS)[0]
    robot.tr.write_text(json.dumps({"schema": "kav.robottrust.trustroot/1", "keys": [
        {"key_id": crypto.key_id(bytes.fromhex(published)), "label": "x", "public_key": published}]}))
    assert robot.verify().reason == "TRUST_ROOT_INVALID"


def test_replay_is_accepted_documented_limit(robot):
    """Not a feature: there is no freshness yet (week 2). The same old statement
    verifies again tomorrow. This test pins the limitation so a fix shows up."""
    assert robot.verify().ok and robot.verify().ok


def test_another_trusted_robot_cannot_claim_this_name(robot):
    """EV5-01: robot-002's key is trusted, but only for robot-002."""
    other = crypto.generate_private_key()
    trust_root(robot.tr, ("robot-001", robot.key.public_key()), ("robot-002", other.public_key()))
    st = identity.build_statement("robot-001", other, ISSUED)
    robot.st.write_bytes(st)
    robot.sig.write_bytes(identity.sign_statement(st, other))
    assert robot.verify(expected_machine_id="robot-001").reason == "MACHINE_MISMATCH"
    assert robot.verify().reason == "MACHINE_MISMATCH"      # also without an expectation


def test_label_shared_by_two_keys_is_ambiguous(robot):
    """EV5-12: two trusted keys both labelled robot-001 -> neither may speak for it."""
    other = crypto.generate_private_key()
    trust_root(robot.tr, ("robot-001", robot.key.public_key()), ("robot-001", other.public_key()))
    assert robot.verify().reason == "MACHINE_MISMATCH"

