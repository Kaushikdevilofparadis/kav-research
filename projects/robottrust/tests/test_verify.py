"""verify.py: one or more tests per spec section 7.4 reason code, plus ordering."""

import json
import os
import socket

import pytest

from conftest import Release, raw_sign, trust_root_json
from robottrust import crypto
from robottrust.canonical import canonical_bytes
from robottrust.verify import REASON_CODES, UsageError, verify_release



def expect(result, reason, path=None):
    assert result.reason == reason, (result.reason, result.message)
    assert result.ok is (reason == "OK")
    assert result.to_json_dict()["verdict"] == ("ACCEPT" if reason == "OK" else "REJECT")
    if path is not None:
        assert result.details["path"] == path


# ---------------------------------------------------------------- OK

def test_ok_and_result_fields(release):
    r = release.verify()
    expect(r, "OK")
    j = r.to_json_dict()
    assert j["key_id"] == release.kid and j["release_id"] == "example-nav-stack"
    assert j["release_seq"] == 3 and len(j["manifest_sha256"]) == 64
    assert set(j) == {"verdict", "reason", "detail", "path", "key_id", "key_label",
                      "release_id", "release_seq", "manifest_sha256"}
    json.dumps(j)  # serializable


def test_ok_with_all_options(release):
    expect(release.verify(strict=True, expected_release_id="example-nav-stack",
                          min_release_seq=3), "OK")


# ---------------------------------------------------------------- V1 trust root

def test_trust_root_missing(release):
    release.trust_root.unlink()
    expect(release.verify(), "TRUST_ROOT_MISSING")


def test_trust_root_empty(release):
    release.trust_root.write_bytes(b"")
    expect(release.verify(), "TRUST_ROOT_MISSING")


def _tr(release, mutate):
    obj = json.loads(release.trust_root.read_text())
    mutate(obj)
    release.trust_root.write_text(json.dumps(obj))
    return release.verify()


@pytest.mark.parametrize("mutate", [
    lambda o: o.update(schema="kav.robottrust.trustroot/2"),
    lambda o: o.update(extra=1),
    lambda o: o.pop("schema"),
    lambda o: o.update(keys=[]),
    lambda o: o.update(keys=o["keys"] * 65),
    lambda o: o["keys"][0].update(key_id="0" * 64),            # key_id not recomputable
    lambda o: o["keys"][0].update(public_key=o["keys"][0]["public_key"].upper()),
    lambda o: o["keys"][0].update(public_key="00"),
    lambda o: o["keys"][0].update(label=""),
    lambda o: o["keys"][0].update(label="x" * 129),
    lambda o: o["keys"][0].update(label='a"b'),
    lambda o: o["keys"][0].update(label="caf\u00e9"),
    lambda o: o["keys"][0].update(comment="x"),
    lambda o: o["keys"].append(dict(o["keys"][0])),               # duplicate key_id
    lambda o: o.update(keys={"a": 1}),
], ids=lambda f: "")
def test_trust_root_invalid(release, mutate):
    expect(_tr(release, mutate), "TRUST_ROOT_INVALID")


@pytest.mark.parametrize("raw", [b"{", b"null", b"[]", b'{"schema":"kav.robottrust.trustroot/1","schema":1}',
                                 b"\xef\xbb\xbf{}", b" " * (1024 * 1024 + 1)])
def test_trust_root_invalid_raw(release, raw):
    release.trust_root.write_bytes(raw)
    expect(release.verify(), "TRUST_ROOT_INVALID")


def test_trust_root_never_falls_back_to_accept(tmp_path):
    """Several 'no usable trust root' shapes: none of them may yield OK."""
    rel = Release(tmp_path)
    for raw in (b"", b"{}", b'{"schema":"kav.robottrust.trustroot/1","keys":[]}'):
        rel.trust_root.write_bytes(raw)
        assert not rel.verify().ok


# Agent 04 review F1: low-order / non-canonical / off-curve keys must not enter the trust root.
_P = 2**255 - 19
_Y8 = "26e8958fc2b227b045c3f489f2ef98f0d5dfac05d3c63339b13802886d53fc05"


def _enc(y: int, sign: int = 0) -> bytes:
    b = bytearray(y.to_bytes(32, "little"))
    b[31] |= sign << 7
    return bytes(b)


SMALL_ORDER = [_enc(1), _enc(0), _enc(0, 1), _enc(_P - 1),
               bytes.fromhex(_Y8), bytes.fromhex(_Y8)[:31] + bytes([bytes.fromhex(_Y8)[31] | 0x80]),
               _enc(_P - int.from_bytes(bytes.fromhex(_Y8), "little")),
               _enc(_P - int.from_bytes(bytes.fromhex(_Y8), "little"), 1)]
NON_CANONICAL = [_enc(_P), _enc(_P + 1), b"\xff" * 31 + b"\x7f"]
OFF_CURVE = [_enc(2), _enc(1, 1)]  # y=2 is not on the curve; identity with sign bit set


def _trust_only(release, raw_pk: bytes):
    release.trust_root.write_text(json.dumps({"schema": "kav.robottrust.trustroot/1", "keys": [
        {"key_id": crypto.key_id(raw_pk), "label": "bad", "public_key": raw_pk.hex()}]}))


@pytest.mark.parametrize("raw_pk", SMALL_ORDER + NON_CANONICAL + OFF_CURVE,
                         ids=lambda b: b.hex()[:8] + ".." + b.hex()[-2:])
def test_trust_root_rejects_low_order_noncanonical_and_off_curve_keys(release, raw_pk):
    _trust_only(release, raw_pk)
    expect(release.verify(), "TRUST_ROOT_INVALID")


def test_identity_key_forgery_is_blocked_at_trust_root_load(release):
    """Agent 04 F1. With the identity key, R = identity, S = 0 is a 'signature' on
    any message. pyca alone accepts it (characterised here); our loader must not."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    identity = _enc(1)
    forged = identity + bytes(32)  # R = identity encoding, S = 0
    pyca_accepts = True
    try:
        Ed25519PublicKey.from_public_bytes(identity).verify(forged, b"KAV-ROBOTTRUST-MANIFEST-v1\nanything")
    except Exception:
        pyca_accepts = False
    _trust_only(release, identity)
    release.sig.write_bytes(b"ed25519 " + crypto.key_id(identity).encode() + b" "
                            + forged.hex().encode() + b"\n")
    expect(release.verify(), "TRUST_ROOT_INVALID")
    print("pyca accepts identity-key forgery on its own:", pyca_accepts)


def test_honest_keys_are_never_rejected_by_the_point_check():
    for _ in range(500):
        k = crypto.generate_private_key().public_key()
        assert crypto.public_key_problem(crypto.public_key_raw(k)) is None
    assert crypto.public_key_problem(bytes.fromhex(
        "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")) is None


# ---------------------------------------------------------------- V2 manifest file

def test_manifest_missing(release):
    release.manifest.unlink()
    expect(release.verify(), "MANIFEST_MISSING")


def test_manifest_is_directory_counts_as_unreadable(release):
    release.manifest.unlink()
    release.manifest.mkdir()
    expect(release.verify(), "MANIFEST_MISSING")


def test_manifest_too_large(release):
    release.manifest.write_bytes(b" " * (8 * 1024 * 1024 + 1))
    expect(release.verify(), "MANIFEST_MALFORMED")


# ---------------------------------------------------------------- V3 signature file

def test_signature_missing(release):
    release.sig.unlink()
    expect(release.verify(), "SIGNATURE_MISSING")


@pytest.mark.parametrize("mangle", [
    lambda s: s[:-1],                              # no trailing LF
    lambda s: s[:-1] + b"\r\n",                    # CRLF
    lambda s: s + b"\n",                           # extra byte
    lambda s: s.upper(),                           # uppercase hex
    lambda s: s.replace(b"ed25519", b"ED25519"),
    lambda s: s.replace(b" ", b"  ", 1),
    lambda s: b"",
    lambda s: s[:100] + b"g" + s[101:],            # non-hex
])
def test_signature_file_malformed(release, mangle):
    release.sig.write_bytes(mangle(release.sig.read_bytes()))
    expect(release.verify(), "SIGNATURE_INVALID")


# ---------------------------------------------------------------- V4 / V5

def test_key_untrusted(release):
    attacker = crypto.generate_private_key()
    v = release.value()
    v["publisher_key_id"] = crypto.key_id(attacker.public_key())
    release.resign(v, attacker)
    r = release.verify()
    expect(r, "KEY_UNTRUSTED")
    assert r.details["key_id"] is None  # untrusted hint is never echoed as fact


def test_signature_invalid_wrong_signature(release):
    sig = bytearray(release.sig.read_bytes())
    sig[80] = ord("0") if sig[80] != ord("0") else ord("1")
    release.sig.write_bytes(bytes(sig))
    r = release.verify()
    expect(r, "SIGNATURE_INVALID")
    assert r.details["key_id"] == release.kid  # key_id is set from V5 onward


def test_signature_invalid_s_plus_l_malleation(release):
    L = 2**252 + 27742317777372353535851937790883648493
    line = release.sig.read_bytes()
    sig = bytes.fromhex(line[73:201].decode())
    s = int.from_bytes(sig[32:], "little") + L
    release.sig.write_bytes(line[:73] + (sig[:32] + s.to_bytes(32, "little")).hex().encode() + b"\n")
    expect(release.verify(), "SIGNATURE_INVALID")


def test_signature_hint_naming_other_trusted_key_is_not_retried(tmp_path):
    """Two trusted keys; signature by A, file claims B: verifier must not try A."""
    rel = Release(tmp_path)
    other = crypto.generate_private_key()
    rel.trust_root.write_text(trust_root_json(rel.key, other))
    line = rel.sig.read_bytes()
    rel.sig.write_bytes(b"ed25519 " + crypto.key_id(other.public_key()).encode() + line[72:])
    expect(rel.verify(), "SIGNATURE_INVALID")


def test_tampered_manifest_is_signature_invalid_not_malformed(release):
    release.manifest.write_bytes(release.manifest_bytes + b"garbage")
    expect(release.verify(), "SIGNATURE_INVALID")


# ---------------------------------------------------------------- V6-V12 (signed by the trusted key)

@pytest.mark.parametrize("make", [
    lambda b: b"not json",
    lambda b: b + b"\n",                                         # trailing newline
    lambda b: b.replace(b",", b", ", 1),                          # whitespace
    lambda b: b.replace(b'"release_seq":3', b'"release_seq":3,"release_seq":3'),  # duplicate key
    lambda b: b.replace(b'"release_seq":3', b'"release_seq":3.0'),
    lambda b: b.replace(b'"release_seq":3', b'"release_seq":NaN'),
    lambda b: b.replace(b'"release_seq":3', b'"release_seq":true'),
    lambda b: b.replace(b'"release_seq":3', b'"release_seq":0'),
    lambda b: b.replace(b'"release_seq":3', b'"release_seq":9007199254740992'),
    lambda b: b.replace(b'"release_seq":3', b'"release_seq":"3"'),
    lambda b: b.replace(b'"0.3.0"', b'"0\\u002e3.0"'),               # escape: same value, not canonical
    lambda b: b.replace(b'"2026-12-01T00:00:00Z"', b'"2026-02-30T00:00:00Z"'),
    lambda b: b.replace(b'"2026-12-01T00:00:00Z"', b'"2026-12-01T24:00:00Z"'),
    lambda b: b.replace(b'"2026-12-01T00:00:00Z"', b'"2026-12-01T00:00:60Z"'),
    lambda b: b.replace(b'"2026-12-01T00:00:00Z"', b'"2026-12-01 00:00:00Z"'),
    lambda b: b"\xef\xbb\xbf" + b,
    lambda b: b.replace(b'{"artifacts"', b'{"aaa":1,"artifacts"'),     # unknown member
    lambda b: b.replace(b',"size":0}', b',"size":0,"mode":420}'),       # unknown entry member
    lambda b: b.replace(b',"size":9', b''),                              # missing member
    lambda b: b.replace(b',"size":9', b',"size":-9'),
    lambda b: b.replace(b'"example-nav-stack"', b'"Example"'),           # release_id regex
    lambda b: b.replace(b'"0.3.0"', b'".bad"'),
    lambda b: b.replace(b'"sha256":"8', b'"sha256":"G', 1),             # non-hex digest
], ids=lambda f: "")
def test_signed_but_malformed_manifest(release, make):
    release.resign(make(release.manifest_bytes))
    r = release.verify()
    expect(r, "MANIFEST_MALFORMED")
    assert r.details["release_id"] is None  # nothing echoed before V12 passes


def test_unsorted_artifacts_malformed(release):
    v = release.value()
    v["artifacts"].reverse()
    release.resign(v)
    expect(release.verify(), "MANIFEST_MALFORMED")


def test_empty_artifact_list_malformed(release):
    v = release.value()
    v["artifacts"] = []
    release.resign(v)
    expect(release.verify(), "MANIFEST_MALFORMED")


def test_schema_unsupported(release):
    v = release.value()
    v["schema"] = "kav.robottrust.manifest/2"
    release.resign(v)
    expect(release.verify(), "SCHEMA_UNSUPPORTED")


def test_schema_not_a_string_is_malformed(release):
    v = release.value()
    v["schema"] = 1
    release.resign(v)
    expect(release.verify(), "MANIFEST_MALFORMED")


@pytest.mark.parametrize("bad", ["../../etc/passwd", "/etc/passwd", "config/../x", "a\\b",
                                 "C:/x", "a b", "a//b", "a/", ".", "a/./b", "x" * 256])
def test_path_unsafe_in_manifest(release, bad):
    v = release.value()
    v["artifacts"] = sorted(v["artifacts"] + [{"path": bad, "sha256": "0" * 64, "size": 0}],
                            key=lambda e: e["path"].encode())
    # json.dumps, not canonical_bytes: a backslash must be escaped in JSON, which the
    # canonical serializer refuses. V9 runs before V12, so PATH_UNSAFE is still expected.
    release.resign(json.dumps(v, sort_keys=True, separators=(",", ":")).encode())
    expect(release.verify(), "PATH_UNSAFE", bad)


@pytest.mark.parametrize("extra,clash", [
    ("config/params.yaml", "config/params.yaml"),          # (a) identical
    ("CONFIG/params.yaml", "config/params.yaml"),          # (b) case-alias (reported at 2nd)
    ("config/params.yaml/x", "config/params.yaml/x"),      # (c) file/dir conflict
])
def test_duplicate_path(release, extra, clash):
    v = release.value()
    v["artifacts"] = sorted(v["artifacts"] + [{"path": extra, "sha256": "0" * 64, "size": 0}],
                            key=lambda e: e["path"].encode())
    release.resign(v)
    expect(release.verify(), "DUPLICATE_PATH", clash)


# ---------------------------------------------------------------- V13-V15

def test_key_id_mismatch(tmp_path):
    """Both keys trusted; manifest names A, but B signed it."""
    rel = Release(tmp_path)
    b = crypto.generate_private_key()
    rel.trust_root.write_text(trust_root_json(rel.key, b))
    rel.write(rel.manifest_bytes, raw_sign(b, rel.manifest_bytes))
    expect(rel.verify(), "KEY_ID_MISMATCH")


def test_release_mismatch(release):
    expect(release.verify(expected_release_id="other-line"), "RELEASE_MISMATCH")


def test_rollback_detected(release):
    expect(release.verify(expected_release_id="example-nav-stack", min_release_seq=4),
           "ROLLBACK_DETECTED")


def test_min_seq_without_release_id_is_usage_error(release):
    with pytest.raises(UsageError):
        release.verify(min_release_seq=1)
    with pytest.raises(UsageError):
        release.verify(expected_release_id="x", min_release_seq=0)


# ---------------------------------------------------------------- V16 / V17 per-artifact

def test_artifact_root_missing_is_io_error(release):
    expect(verify_release(release.trust_root, release.manifest, release.sig,
                          release.tmp / "nope"), "IO_ERROR")


def test_artifact_root_is_file_is_io_error(release):
    expect(verify_release(release.trust_root, release.manifest, release.sig,
                          release.manifest), "IO_ERROR")


def test_artifact_root_via_symlink_is_allowed(release):
    link = release.tmp / "root-link"
    link.symlink_to(release.root)
    expect(verify_release(release.trust_root, release.manifest, release.sig, link), "OK")


def test_artifact_missing(release):
    (release.root / "share/nav/.keep").unlink()
    expect(release.verify(), "ARTIFACT_MISSING", "share/nav/.keep")


def test_artifact_missing_when_intermediate_is_file(release):
    (release.root / "share/nav/.keep").unlink()
    (release.root / "share/nav").rmdir()
    (release.root / "share/nav").write_bytes(b"")
    expect(release.verify(), "ARTIFACT_MISSING", "share/nav/.keep")


def test_artifact_size_mismatch(release):
    (release.root / "config/params.yaml").write_bytes(b"rate: 100\n")
    expect(release.verify(), "ARTIFACT_SIZE_MISMATCH", "config/params.yaml")


def test_artifact_digest_mismatch(release):
    (release.root / "config/params.yaml").write_bytes(b"rate: 99\n")  # same 9 bytes
    expect(release.verify(), "ARTIFACT_DIGEST_MISMATCH", "config/params.yaml")


def test_first_failing_artifact_in_manifest_order_wins(release):
    (release.root / "config/params.yaml").write_bytes(b"rate: 99\n")
    (release.root / "share/nav/.keep").unlink()
    expect(release.verify(), "ARTIFACT_DIGEST_MISMATCH", "config/params.yaml")


def test_final_symlink_is_path_unsafe_even_if_inside_root(release):
    p = release.root / "share/nav/.keep"
    p.unlink()
    (release.root / "real-keep").write_bytes(b"")
    p.symlink_to(release.root / "real-keep")
    expect(release.verify(), "PATH_UNSAFE", "share/nav/.keep")


def test_dangling_symlink_is_path_unsafe(release):
    p = release.root / "share/nav/.keep"
    p.unlink()
    p.symlink_to("/nonexistent/target")
    expect(release.verify(), "PATH_UNSAFE", "share/nav/.keep")


def test_intermediate_symlink_is_path_unsafe(release):
    """Symlinked directory that resolves to correct content must still be rejected."""
    real = release.tmp / "elsewhere"
    (release.root / "config").rename(real)
    (release.root / "config").symlink_to(real)
    expect(release.verify(), "PATH_UNSAFE", "config/params.yaml")


def test_symlink_escape_to_outside_file_rejected(release):
    outside = release.tmp / "outside.yaml"
    outside.write_bytes(b"rate: 10\n")
    p = release.root / "config/params.yaml"
    p.unlink()
    p.symlink_to(outside)
    expect(release.verify(), "PATH_UNSAFE")


def test_directory_in_place_of_file_is_path_unsafe(release):
    p = release.root / "share/nav/.keep"
    p.unlink()
    p.mkdir()
    expect(release.verify(), "PATH_UNSAFE", "share/nav/.keep")


def test_fifo_in_place_of_file_is_path_unsafe_and_does_not_block(release):
    p = release.root / "share/nav/.keep"
    p.unlink()
    os.mkfifo(p)
    expect(release.verify(), "PATH_UNSAFE", "share/nav/.keep")


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores file permissions")
def test_unreadable_artifact_is_io_error(release):
    p = release.root / "config/params.yaml"
    p.chmod(0)
    try:
        expect(release.verify(), "IO_ERROR", "config/params.yaml")
    finally:
        p.chmod(0o644)


# ---------------------------------------------------------------- V18 strict mode

def test_extra_file_accepted_only_with_explicit_opt_out(release):
    (release.root / "config/evil.sh").write_bytes(b"#!/bin/sh\n")
    expect(release.verify(), "UNLISTED_FILE", "config/evil.sh")   # default since v0.1.1
    expect(release.verify(strict=False), "OK")


def test_unlisted_file_strict(release):
    (release.root / "config/evil.sh").write_bytes(b"#!/bin/sh\n")
    expect(release.verify(strict=True), "UNLISTED_FILE", "config/evil.sh")


def test_unlisted_symlink_strict(release):
    (release.root / "link").symlink_to(release.root / "config/params.yaml")
    expect(release.verify(strict=True), "UNLISTED_FILE", "link")


def test_unlisted_fifo_and_socket_strict(tmp_path):
    rel = Release(tmp_path)
    os.mkfifo(rel.root / "fifo")
    expect(rel.verify(strict=True), "UNLISTED_FILE", "fifo")
    os.unlink(rel.root / "fifo")
    s = socket.socket(socket.AF_UNIX)
    try:
        s.bind(str(rel.root / "sock"))
        expect(rel.verify(strict=True), "UNLISTED_FILE", "sock")
    finally:
        s.close()


def test_unlisted_non_utf8_name_strict(release):
    with open(os.path.join(os.fsencode(release.root), b"bad\xffname"), "wb"):
        pass
    r = release.verify(strict=True)
    expect(r, "UNLISTED_FILE")
    assert "bad" in r.details["path"]


def test_empty_directories_allowed_in_strict(release):
    (release.root / "empty/dir").mkdir(parents=True)
    expect(release.verify(strict=True), "OK")


def test_manifest_and_signature_inside_root_allowed_in_strict(tmp_path):
    rel = Release(tmp_path)
    m, s = rel.root / "robottrust-manifest.json", rel.root / "robottrust-manifest.json.sig"
    rel.manifest.rename(m)
    rel.sig.rename(s)
    expect(verify_release(rel.trust_root, m, s, rel.root, strict=True), "OK")
    # a COPY of the manifest is a different inode, so it is unlisted
    (rel.root / "copy.json").write_bytes(m.read_bytes())
    expect(verify_release(rel.trust_root, m, s, rel.root, strict=True), "UNLISTED_FILE", "copy.json")


# ---------------------------------------------------------------- fail-closed / completeness

def test_unexpected_exception_is_io_error(release, monkeypatch):
    import robottrust.verify as v

    def boom(*a, **k):
        raise RuntimeError("simulated bug")
    monkeypatch.setattr(v, "parse_manifest", boom)
    expect(release.verify(), "IO_ERROR")


def test_every_reason_code_has_an_expecting_test():
    """Static check (works under -k too): each spec 7.4 code appears in an expect() call."""
    import re
    src = open(__file__).read()
    used = set(re.findall(r'expect\([^\n]*?"([A-Z_]+)"', src)) | \
        set(re.findall(r'^\s+"([A-Z_]+)"\)', src, re.M))
    assert set(REASON_CODES) - used == set()
