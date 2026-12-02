"""EV-001 priority 2: canonicalization / parser differentials.

Threat: a TRUSTED publisher (or a compromised build step that the publisher signs
blindly) produces bytes that two parsers would read differently. Every variant
below is signed with the trusted key, so V5 passes and V6-V12 must reject.
Finding EV1-12 (info): all closed by V12. EV1-13 (low): case-folding gap in rule (c).
"""

from __future__ import annotations

import json
import unicodedata

import pytest

from conftest import Release, trust_root_json
from robottrust import crypto


def _variants(b: bytes) -> dict[str, bytes]:
    s = b.decode()
    v = json.loads(s)
    first_path = v["artifacts"][0]["path"]
    return {
        "trailing_lf": b + b"\n",
        "trailing_crlf": b + b"\r\n",
        "leading_space": b" " + b,
        "bom": b"\xef\xbb\xbf" + b,
        "pretty": json.dumps(v, indent=1, sort_keys=True).encode(),
        "key_order": json.dumps(dict(reversed(list(v.items()))), separators=(",", ":")).encode(),
        "dup_key_same_value": s.replace('"release_seq":', '"release_seq":3,"release_seq":', 1).encode(),
        "dup_path_shadow": s.replace('{"path":"%s"' % first_path,
                                     '{"path":"evil/x","path":"%s"' % first_path, 1).encode(),
        "u_escape_in_key": s.replace('"schema"', '"sch\\u0065ma"', 1).encode(),
        "solidus_escape": s.replace(first_path, first_path.replace("/", "\\/"), 1).encode(),
        "float_seq": s.replace('"release_seq":3', '"release_seq":3.0', 1).encode(),
        "exp_seq": s.replace('"release_seq":3', '"release_seq":3e0', 1).encode(),
        "leading_zero": s.replace('"release_seq":3', '"release_seq":03', 1).encode(),
        "neg_zero_size": s.replace('"size":0', '"size":-0', 1).encode(),
        "nan": s.replace('"release_seq":3', '"release_seq":NaN', 1).encode(),
        "huge_int": s.replace('"release_seq":3', '"release_seq":9007199254740992', 1).encode(),
        "bool_seq": s.replace('"release_seq":3', '"release_seq":true', 1).encode(),
        "upper_hex_digest": s.replace(v["artifacts"][0]["sha256"],
                                      v["artifacts"][0]["sha256"].upper(), 1).encode(),
        "nfd_unicode_path": s.replace(first_path, unicodedata.normalize("NFD", "café"), 1).encode(),
        "nfc_unicode_path": s.replace(first_path, "café", 1).encode(),
        "unicode_digit": s.replace('"release_seq":3', '"release_seq":٣', 1).encode(),
        "lone_surrogate": s.replace('"0.3.0"', '"\\ud800"', 1).encode(),
        "nul_in_string": s.replace('"0.3.0"', '"0.3.0\\u0000"', 1).encode(),
        "extra_member": s.replace('{"artifacts"', '{"_comment":"x","artifacts"', 1).encode(),
        "trailing_garbage": b + b"{}",
    }


_DUMMY = (b'{"artifacts":[{"path":"a/b","sha256":"' + b"0" * 64 +
          b'","size":0}],"release_seq":3,"release_version":"0.3.0","schema":"s"}')


@pytest.mark.parametrize("name", sorted(_variants(_DUMMY)))
def test_ev1_12_signed_noncanonical_variant_is_rejected(release, name):
    data = _variants(release.manifest_bytes)[name]
    assert data != release.manifest_bytes
    release.resign(data)                                       # trusted key signs it
    r = release.verify()
    assert not r.ok
    assert r.reason in ("MANIFEST_MALFORMED", "PATH_UNSAFE"), (name, r.reason, r.message)
    assert r.details["release_id"] is None                     # nothing echoed as fact


def test_ev1_12_unsigned_variant_reports_signature_invalid(release):
    release.manifest.write_bytes(release.manifest_bytes + b"\n")  # old signature kept
    assert release.verify().reason == "SIGNATURE_INVALID"


@pytest.mark.parametrize("mutate", [
    lambda s: s.replace('"keys"', '"keys": [], "keys"', 1),                 # dup top-level
    lambda s: s.replace('"public_key": "', '"public_key": "' + "00" * 32 + '", "public_key": "', 1),
    lambda s: s.replace('"schema"', '"schema": "x", "schema"', 1),
])
def test_ev1_12_trust_root_duplicate_member_shadowing_rejected(release, mutate):
    release.trust_root.write_text(mutate(release.trust_root.read_text()))
    assert release.verify().reason == "TRUST_ROOT_INVALID"


@pytest.mark.parametrize("mangle", [
    lambda b: b[:-1] + b"\r\n",
    lambda b: b + b"\n",
    lambda b: b" " + b[:-1],
    lambda b: b.upper(),
    lambda b: b.replace(b"ed25519 ", b"Ed25519 "),
    lambda b: b[:-1] + b"\x00",
])
def test_ev1_12_signature_file_variants_rejected(release, mangle):
    release.sig.write_bytes(mangle(release.sig.read_bytes()))
    assert release.verify().reason == "SIGNATURE_INVALID"


# ----------------------------------------------------------- unicode / case on disk

def test_ev1_12_unicode_lookalike_files_on_disk_are_caught_by_default(release):
    for form in ("NFC", "NFD"):
        (release.root / "config" / unicodedata.normalize(form, "paráms.yaml")).write_bytes(b"evil")
    assert release.verify().reason == "UNLISTED_FILE"           # strict default (v0.1.1)
    assert release.verify(strict=False).ok                      # opt-out ignores them
    assert release.verify(strict=True).reason == "UNLISTED_FILE"


def test_ev1_12_case_variant_directory_is_caught_by_default(release):
    (release.root / "Config").mkdir()
    (release.root / "Config" / "params.yaml").write_bytes(b"rate: 9999\n")
    assert release.verify().reason == "UNLISTED_FILE"           # strict default (v0.1.1)
    assert release.verify(strict=False).ok
    assert release.verify(strict=True).reason == "UNLISTED_FILE"


def test_ev1_13_rule_c_is_not_case_folded(release):
    """Agent 04 F7, reconfirmed: 'A' as a file and 'a/b' pass V10. On a
    case-insensitive filesystem they cannot both exist, so this fails closed at
    V17 there; on this (case-sensitive) filesystem the release verifies."""
    for rel, data in (("A", b"1"), ("a/b", b"2")):
        p = release.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    import hashlib
    v = release.value()
    v["artifacts"] += [{"path": "A", "sha256": hashlib.sha256(b"1").hexdigest(), "size": 1},
                       {"path": "a/b", "sha256": hashlib.sha256(b"2").hexdigest(), "size": 1}]
    v["artifacts"].sort(key=lambda e: e["path"].encode())
    release.resign(v)
    assert release.verify().reason == "OK"
