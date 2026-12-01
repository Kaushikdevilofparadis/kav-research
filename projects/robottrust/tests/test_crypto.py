"""crypto.py: fingerprints, key_id, key files, Ed25519 edge cases."""

import hashlib
import os
import stat

import pytest

from robottrust import crypto

# RFC 8032 section 7.1 TEST 1: PUBLIC key and the signature of the empty message.
# (Both are public values; the matching private half is deliberately not stored here.)
RFC_PK = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
RFC_SIG = ("e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555"
           "fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")
L = 2**252 + 27742317777372353535851937790883648493  # Ed25519 group order (RFC 8032)


def test_streaming_sha256_matches_hashlib_across_chunk_boundaries(tmp_path):
    for size in (0, 1, crypto.CHUNK_SIZE - 1, crypto.CHUNK_SIZE, crypto.CHUNK_SIZE + 1,
                 3 * crypto.CHUNK_SIZE + 7):
        data = os.urandom(size)
        p = tmp_path / f"f{size}"
        p.write_bytes(data)
        assert crypto.sha256_file(p) == (hashlib.sha256(data).hexdigest(), size)


def test_sha256_fd_limit_stops_early(tmp_path):
    p = tmp_path / "big"
    p.write_bytes(b"x" * 1000)
    fd = os.open(p, os.O_RDONLY)
    try:
        _, n = crypto.sha256_fd(fd, limit=10)
    finally:
        os.close(fd)
    assert n == 11  # limit + 1: enough to know "too long", no more


def test_key_id_of_rfc8032_test1_matches_spec_section8():
    assert crypto.key_id(bytes.fromhex(RFC_PK)) == \
        "21fe31dfa154a261626bf854046fd2271b7bed4b6abe45aa58877ef47f9721b9"


def test_rfc8032_test1_vector_verifies():
    pub = crypto.public_key_from_hex(RFC_PK)
    assert crypto.verify(pub, bytes.fromhex(RFC_SIG), b"")
    assert not crypto.verify(pub, bytes.fromhex(RFC_SIG), b"x")


def test_signature_with_s_plus_l_is_rejected():
    """RFC 8032 5.1.7 requires rejecting S >= L (malleability). Confirms the
    architecture.md UNVERIFIED claim about pyca for this vector."""
    sig = bytes.fromhex(RFC_SIG)
    s = int.from_bytes(sig[32:], "little")
    malleated = sig[:32] + (s + L).to_bytes(32, "little")
    assert not crypto.verify(crypto.public_key_from_hex(RFC_PK), malleated, b"")


def test_sign_verify_roundtrip_and_determinism():
    k = crypto.generate_private_key()
    s1, s2 = crypto.sign(k, b"msg"), crypto.sign(k, b"msg")
    assert s1 == s2 and len(s1) == 64  # Ed25519 is deterministic
    assert crypto.verify(k.public_key(), s1, b"msg")
    assert not crypto.verify(crypto.generate_private_key().public_key(), s1, b"msg")


@pytest.mark.parametrize("bad", ["", "D75A" * 16, RFC_PK[:-2], RFC_PK + "00", 12])
def test_public_key_hex_must_be_64_lowercase(bad):
    with pytest.raises(ValueError):
        crypto.public_key_from_hex(bad)


def test_private_key_file_is_0600_and_roundtrips(tmp_path):
    k = crypto.generate_private_key()
    p = tmp_path / "signing.pem"
    old = os.umask(0)  # even a permissive umask must not loosen the mode
    try:
        crypto.write_private_key(k, p)
    finally:
        os.umask(old)
    assert stat.S_IMODE(p.stat().st_mode) == 0o600
    assert crypto.key_id(crypto.load_private_key(p).public_key()) == crypto.key_id(k.public_key())


def test_private_key_never_overwrites_or_follows_symlink(tmp_path):
    k = crypto.generate_private_key()
    p = tmp_path / "signing.pem"
    p.write_text("existing")
    with pytest.raises(FileExistsError):
        crypto.write_private_key(k, p)
    target = tmp_path / "elsewhere"
    link = tmp_path / "link.pem"
    link.symlink_to(target)
    with pytest.raises(OSError):
        crypto.write_private_key(k, link)
    assert not target.exists()
