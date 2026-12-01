"""manifest.py: builder refuses rather than repairs; signer refuses bad input."""

import os

import pytest

from conftest import CREATED
from robottrust import crypto
from robottrust.canonical import MANIFEST_MAX_BYTES, canonical_bytes, parse_manifest
from robottrust.manifest import BuildError, SignError, build_manifest, sign_manifest


def build(root, kid="0" * 64):
    return build_manifest(root, release_id="r", release_seq=1, release_version="1.0",
                          publisher_key_id=kid, created=CREATED)


def tree(tmp_path, files):
    root = tmp_path / "root"
    for rel, data in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return root


def test_builder_output_is_canonical_sorted_and_correct(tmp_path):
    root = tree(tmp_path, {"b/z": b"1", "B/a": b"", "a": b"hello", "a.b/c": b"x" * 5000})
    data = build(root)
    value = parse_manifest(data)
    assert [e["path"] for e in value["artifacts"]] == ["B/a", "a", "a.b/c", "b/z"]  # byte order
    assert canonical_bytes(value) == data
    assert value["artifacts"][1]["size"] == 5


def test_builder_rejects_symlink(tmp_path):
    root = tree(tmp_path, {"a": b"x"})
    (root / "link").symlink_to(root / "a")
    with pytest.raises(BuildError, match="symlink"):
        build(root)


def test_builder_rejects_fifo(tmp_path):
    root = tree(tmp_path, {"a": b"x"})
    os.mkfifo(root / "fifo")
    with pytest.raises(BuildError, match="special"):
        build(root)


@pytest.mark.parametrize("name", ["has space", "café", "a:b", "back\\slash"])
def test_builder_rejects_non_portable_names(tmp_path, name):
    root = tree(tmp_path, {"ok": b"", name: b""})
    with pytest.raises(BuildError):
        build(root)


def test_builder_rejects_case_insensitive_duplicates(tmp_path):
    """Agent 04 F7: A.bin and a.bin would alias on a case-insensitive filesystem."""
    root = tree(tmp_path, {"A.bin": b"1", "a.bin": b"2"})
    with pytest.raises(BuildError, match="DUPLICATE_PATH"):
        build(root)


def test_builder_rejects_empty_release(tmp_path):
    (tmp_path / "root").mkdir()
    with pytest.raises(BuildError):
        build(tmp_path / "root")


def test_builder_rejects_bad_metadata(tmp_path):
    root = tree(tmp_path, {"a": b""})
    with pytest.raises(BuildError):
        build_manifest(root, release_id="Bad ID", release_seq=1, release_version="1",
                       publisher_key_id="0" * 64, created=CREATED)
    with pytest.raises(BuildError):
        build_manifest(root, release_id="r", release_seq=0, release_version="1",
                       publisher_key_id="0" * 64, created=CREATED)


def test_signer_produces_202_byte_file_that_verifies(tmp_path):
    key = crypto.generate_private_key()
    kid = crypto.key_id(key.public_key())
    data = build(tree(tmp_path, {"a": b"x"}), kid)
    sig = sign_manifest(data, key)
    assert len(sig) == 202 and sig.startswith(b"ed25519 " + kid.encode() + b" ") and sig.endswith(b"\n")
    assert crypto.verify(key.public_key(), bytes.fromhex(sig[73:201].decode()),
                         b"KAV-ROBOTTRUST-MANIFEST-v1\n" + data)


def test_signer_refuses_foreign_publisher_key_id(tmp_path):
    key = crypto.generate_private_key()
    data = build(tree(tmp_path, {"a": b"x"}), "0" * 64)
    with pytest.raises(SignError, match="publisher_key_id"):
        sign_manifest(data, key)


@pytest.mark.parametrize("mangle", [lambda b: b + b"\n", lambda b: b.replace(b",", b", ", 1),
                                    lambda b: b"{}"])
def test_signer_refuses_non_canonical_or_invalid(tmp_path, mangle):
    key = crypto.generate_private_key()
    data = build(tree(tmp_path, {"a": b"x"}), crypto.key_id(key.public_key()))
    with pytest.raises(SignError):
        sign_manifest(mangle(data), key)


def test_signer_refuses_manifest_over_8_mib():
    """Agent 04 F6: 65536 entries can exceed 8 MiB; the size limit wins on both sides."""
    key = crypto.generate_private_key()
    seg = "d" * 200
    entries = [{"path": f"{seg}/{seg}/{seg}/{seg}/{i:06d}", "sha256": "0" * 64, "size": 0}
               for i in range(10000)]  # ~10000 x 907 bytes > 8 MiB, well under 65536 entries
    value = {"schema": "kav.robottrust.manifest/1", "release_id": "r", "release_seq": 1,
             "release_version": "1", "publisher_key_id": crypto.key_id(key.public_key()),
             "created": CREATED, "artifacts": entries}
    data = canonical_bytes(value)
    assert len(data) > MANIFEST_MAX_BYTES and len(entries) <= 65536
    with pytest.raises(SignError, match="8 MiB"):
        sign_manifest(data, key)

