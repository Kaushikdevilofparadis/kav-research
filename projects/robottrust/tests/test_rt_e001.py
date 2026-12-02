"""RT-E001 scenarios 1-10 on the deterministic simulated ROS 2 fixture.

Prediction locked in research/hypotheses/RT-H001.md: test 1 accepts, tests 2-9
reject, test 10 accepts (no freshness policy). These are unit-level checks of
the library; the official RT-E001 harness and results.json belong to Agent 12.
Expected codes follow spec section 7 (a tampered manifest is SIGNATURE_INVALID).
"""

import json

import pytest

from conftest import CREATED, Release, raw_sign
from robottrust import crypto
from robottrust.canonical import canonical_bytes
from robottrust.manifest import build_manifest, sign_manifest

BASE = "install/kav_demo_base/lib/kav_demo_base/base_controller_node"
PARAMS = "install/kav_demo_bringup/share/kav_demo_bringup/config/robot_params.yaml"
RID = "kav-demo-robot"


@pytest.fixture
def rel(tmp_path, fixture_tree):
    root = fixture_tree("v1")
    return Release(tmp_path, root=root, release_id=RID, release_seq=2, release_version="0.1.0")


def test_01_authentic_release_accepted(rel):
    r = rel.verify(strict=True)
    assert r.ok and r.reason == "OK"
    assert len(json.loads(rel.manifest_bytes)["artifacts"]) == 25  # fixture README: 25 files


def test_02_modified_artifact_rejected(rel):
    p = rel.root / BASE
    data = bytearray(p.read_bytes())
    data[1000] ^= 0x01  # flip one bit in the "controller binary"
    p.write_bytes(bytes(data))
    assert rel.verify().reason == "ARTIFACT_DIGEST_MISMATCH"


def test_02b_config_tamper_with_same_length_rejected(rel):
    p = rel.root / PARAMS
    p.write_bytes(p.read_bytes().replace(b"0.8 ", b"9.9 "))  # raise the velocity limit
    assert rel.verify().reason == "ARTIFACT_DIGEST_MISMATCH"


def test_03_modified_manifest_rejected(rel):
    v = json.loads(rel.manifest_bytes)
    v["release_seq"] = 99
    rel.manifest.write_bytes(canonical_bytes(v))  # old signature kept
    assert rel.verify().reason == "SIGNATURE_INVALID"


def test_04_recalculated_unsigned_hash_rejected(rel):
    """Attacker edits the config AND recomputes its digest in the manifest."""
    p = rel.root / PARAMS
    p.write_bytes(p.read_bytes().replace(b"0.8 ", b"9.9 "))
    forged = build_manifest(rel.root, release_id=RID, release_seq=2, release_version="0.1.0",
                            publisher_key_id=rel.kid, created=CREATED)
    rel.manifest.write_bytes(forged)  # cannot re-sign: no private key
    assert rel.verify().reason == "SIGNATURE_INVALID"


def test_05_untrusted_key_rejected(rel):
    attacker = crypto.generate_private_key()
    akid = crypto.key_id(attacker.public_key())
    forged = build_manifest(rel.root, release_id=RID, release_seq=3, release_version="0.1.1",
                            publisher_key_id=akid, created=CREATED)
    rel.write(forged, sign_manifest(forged, attacker))
    assert rel.verify().reason == "KEY_UNTRUSTED"


def test_05b_attacker_signature_claiming_trusted_key_id_rejected(rel):
    attacker = crypto.generate_private_key()
    sig = raw_sign(attacker, rel.manifest_bytes)
    rel.sig.write_bytes(b"ed25519 " + rel.kid.encode() + sig[72:])
    assert rel.verify().reason == "SIGNATURE_INVALID"


def test_06_missing_artifact_rejected(rel):
    (rel.root / "firmware/motor_controller_fw-0.1.0.bin").unlink()
    assert rel.verify().reason == "ARTIFACT_MISSING"


def test_07_invalid_signature_rejected(rel):
    line = bytearray(rel.sig.read_bytes())
    line[150] = ord("a") if line[150] != ord("a") else ord("b")
    rel.sig.write_bytes(bytes(line))
    assert rel.verify().reason == "SIGNATURE_INVALID"


def test_08a_malformed_unsigned_manifest_rejected(rel):
    rel.manifest.write_bytes(b'{"schema": "kav.robottrust.manifest/1", "artifacts": [')
    assert rel.verify().reason == "SIGNATURE_INVALID"  # signature runs before parsing


def test_08b_malformed_manifest_signed_by_trusted_key_rejected(rel):
    rel.resign(rel.manifest_bytes.replace(b'"release_seq":2', b'"release_seq":2.0'))
    assert rel.verify().reason == "MANIFEST_MALFORMED"


def test_09_missing_trust_root_rejected(rel):
    rel.trust_root.unlink()
    assert rel.verify().reason == "TRUST_ROOT_MISSING"


@pytest.fixture
def replay(tmp_path, fixture_tree):
    """Older authentic release (seq 1, different content) signed by the SAME trusted key."""
    current = Release(tmp_path, root=fixture_tree("v1"), release_id=RID, release_seq=2,
                      release_version="0.1.0")
    old_root = fixture_tree("v0", seed="kav-rt-e001-fixture-v0.0.9")
    old = build_manifest(old_root, release_id=RID, release_seq=1, release_version="0.0.9",
                         publisher_key_id=current.kid, created="2026-11-01T00:00:00Z")
    current.root = old_root  # the attacker delivers the old release in full
    current.write(old, sign_manifest(old, current.key))
    return current


def test_10a_replay_accepted_without_policy(replay):
    """Predicted ACCEPT: documented v0.1 limitation, not falsification of RT-H001."""
    r = replay.verify()
    assert r.ok and r.details["release_seq"] == 1


def test_10b_replay_rejected_with_rollback_floor(replay):
    assert replay.verify(expected_release_id=RID, min_release_seq=2).reason == "ROLLBACK_DETECTED"


def test_extra_executable_rejected_by_default_v011(rel):
    """v0.1.1 (EV1-04, founder option A): strict is the default; strict=False is the opt-out."""
    (rel.root / "install/kav_demo_base/lib/kav_demo_base/backdoor").write_bytes(b"#!/bin/sh\n")
    assert rel.verify().reason == "UNLISTED_FILE"
    assert rel.verify(strict=True).reason == "UNLISTED_FILE"
    assert rel.verify(strict=False).ok                    # explicit opt-out only
