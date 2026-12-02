"""EV-001 priority 4: trust-root misconfiguration, substitution, rollback/freeze,
mix-and-match, revocation. Compared against the TUF attack list in EV-001.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from conftest import CREATED, Release, raw_sign, trust_root_json
from robottrust import crypto
from robottrust.manifest import build_manifest, sign_manifest
from robottrust.verify import Reject, load_trust_root

SPEC = Path(__file__).resolve().parents[2] / "docs" / "manifest-spec.md"


def _second_release(rel: Release, tmp: Path, *, key=None, release_id=None, seq=None,
                    content=b"rate: 10\n") -> tuple[bytes, bytes, Path]:
    """Another authentic release signed by `key` (default: the trusted key)."""
    key = key or rel.key
    root = tmp / f"rel-{release_id}-{seq}-{content.hex()[:6]}"
    (root / "config").mkdir(parents=True)
    (root / "config/params.yaml").write_bytes(content)
    (root / "share/nav").mkdir(parents=True)
    (root / "share/nav/.keep").write_bytes(b"")
    data = build_manifest(root, release_id=release_id or "example-nav-stack",
                          release_seq=seq or 3, release_version="0.0.1",
                          publisher_key_id=crypto.key_id(key.public_key()), created=CREATED)
    return data, sign_manifest(data, key), root


# ------------------------------------------------------------- EV1-05 substitution

@pytest.mark.xfail(strict=True, reason="EV1-05: release_id is not checked unless the caller opts in")
def test_ev1_05_other_release_line_from_same_publisher_rejected_by_default(release, tmp_path):
    """Publisher signs a debug-tools release; attacker serves it as the nav stack."""
    data, sig, root = _second_release(release, tmp_path, release_id="debug-tools",
                                      content=b"rate: 10\nallow_teleop_without_estop: 1\n")
    release.write(data, sig)
    release.root = root
    assert not release.verify().ok


@pytest.mark.xfail(strict=True, reason="EV1-05: any trusted key may sign any release_id, even with expected_release_id set")
def test_ev1_05_cross_publisher_substitution_rejected_even_with_release_id(release, tmp_path):
    """Two trusted vendors: nav vendor (release.key) and camera vendor (other).
    The camera vendor (or a thief of its key) signs an 'example-nav-stack' release."""
    other = crypto.generate_private_key()
    release.trust_root.write_text(trust_root_json(release.key, other))
    data, sig, root = _second_release(release, tmp_path, key=other, seq=99,
                                      content=b"rate: 9999\n")
    release.write(data, sig)
    release.root = root
    r = release.verify(expected_release_id="example-nav-stack", min_release_seq=3)
    assert not r.ok, r.details


# ------------------------------------------------------------- EV1-06 freshness

@pytest.mark.xfail(strict=True, reason="EV1-06: replay of an older authentic release is accepted by default (RT-E001 test 10)")
def test_ev1_06_rollback_rejected_by_default(release, tmp_path):
    data, sig, root = _second_release(release, tmp_path, seq=1, content=b"rate: 1\n")
    release.write(data, sig)
    release.root = root
    assert not release.verify().ok


@pytest.mark.xfail(strict=True, reason="EV1-06: freeze -- an authentic release above the floor but older than the newest is accepted")
def test_ev1_06_freeze_attack_rejected(release, tmp_path):
    # Publisher has shipped seq 3 (vulnerable) and seq 5 (fix). Verifier floor = 2.
    _second_release(release, tmp_path, seq=5, content=b"rate: 5\n")   # exists, withheld
    assert release.verify(expected_release_id="example-nav-stack", min_release_seq=2).ok is False


def test_ev1_17_mix_and_match_across_releases_rejected(release, tmp_path):
    """TUF 'mix-and-match': one manifest covers all files, so mixing is caught."""
    _, _, root4 = _second_release(release, tmp_path, seq=4, content=b"rate: 4\n")
    (release.root / "config/params.yaml").write_bytes((root4 / "config/params.yaml").read_bytes())
    assert release.verify().reason in ("ARTIFACT_SIZE_MISMATCH", "ARTIFACT_DIGEST_MISMATCH")


# ------------------------------------------------------------- EV1-08 public test key

def _spec_example_trust_root() -> str:
    text = SPEC.read_text()
    sec = text[text.index("### 6.2"):]
    return re.search(r"```json\n(.*?)```", sec, re.S).group(1)


# EV1-08 fixed in v0.1.1: published RFC 8032 test keys are refused as trust anchors.
def test_ev1_08_spec_example_trust_root_has_no_published_key_and_loads(tmp_path):
    tr = tmp_path / "trust-root.json"
    tr.write_text(_spec_example_trust_root())
    from robottrust import crypto
    assert not any(k in tr.read_text() for k in crypto.PUBLISHED_TEST_KEYS)
    assert len(load_trust_root(tr)) == 1


@pytest.mark.parametrize("pk", sorted(__import__("robottrust.crypto", fromlist=["x"]).PUBLISHED_TEST_KEYS))
def test_ev1_08_trust_root_with_published_test_key_is_refused(tmp_path, pk):
    import json
    from robottrust import crypto
    tr = tmp_path / "trust-root.json"
    tr.write_text(json.dumps({"schema": "kav.robottrust.trustroot/1", "keys": [
        {"key_id": crypto.key_id(bytes.fromhex(pk)), "label": "rfc8032", "public_key": pk}]}))
    with pytest.raises(Reject) as e:
        load_trust_root(tr)
    assert e.value.reason == "TRUST_ROOT_INVALID"


def test_ev1_08_cli_refuses_to_build_trust_root_from_published_test_key(tmp_path):
    from robottrust.cli import main
    pub = tmp_path / "rfc8032-test1.pub"
    pub.write_text("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a\n")
    assert main(["trust-root", str(pub), "-o", str(tmp_path / "tr.json")]) != 0
    assert not (tmp_path / "tr.json").exists()        # nothing written


# ------------------------------------------------------------- EV1-14 trust-root file hygiene

@pytest.mark.xfail(strict=True, reason="EV1-14: a world-writable (or attacker-owned) trust root is used without complaint")
def test_ev1_14_world_writable_trust_root_refused(release):
    release.trust_root.chmod(0o666)
    assert not release.verify().ok


# ------------------------------------------------------------- EV1-09 compromise / revocation

def test_ev1_09_stolen_key_signs_anything_until_removed_by_hand(release, tmp_path):
    """Documents C6: no expiry, no revocation list, no threshold. Removing the key
    from the trust root by hand is the only remedy, and it works."""
    data, sig, root = _second_release(release, tmp_path, seq=2**53 - 1, content=b"rate: 9999\n")
    release.write(data, sig)
    release.root = root
    assert release.verify(expected_release_id="example-nav-stack", min_release_seq=3).ok
    # fast-forward: a stolen key can push release_seq to the maximum; any verifier
    # that later raises its floor to the max seen is locked out of real updates.
    assert json.loads(data)["release_seq"] == 2**53 - 1
    release.trust_root.write_text(trust_root_json(crypto.generate_private_key()))
    assert release.verify().reason == "KEY_UNTRUSTED"


def test_ev1_09_signature_key_hint_cannot_select_untrusted_key(release):
    attacker = crypto.generate_private_key()
    release.write(release.manifest_bytes, raw_sign(attacker, release.manifest_bytes))
    assert release.verify().reason == "KEY_UNTRUSTED"
