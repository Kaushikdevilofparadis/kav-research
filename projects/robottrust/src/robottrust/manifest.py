"""Publisher side: build a manifest from a release directory, and sign it.

Both refuse rather than repair (architecture.md section 4): an unsafe name, a
symlink or a special file aborts the build; nothing is silently skipped.
"""

from __future__ import annotations

import datetime
import os
import stat

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from . import crypto
from .canonical import (SCHEMA, SIGNING_PREFIX, ManifestError, canonical_bytes,
                        parse_manifest, path_problem)

DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK


class BuildError(Exception):
    """The release directory cannot be described by a v1 manifest."""


class SignError(Exception):
    """The signer refuses to sign (spec section 5)."""


def _walk(dir_fd: int, prefix: str, out: list[dict]) -> None:
    """Depth-first walk via directory file descriptors, never following symlinks."""
    for name in sorted(os.listdir(dir_fd), key=os.fsencode):
        rel = prefix + name
        st = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)  # lstat
        if stat.S_ISLNK(st.st_mode):
            raise BuildError(f"symlink not allowed: {rel}")
        if stat.S_ISDIR(st.st_mode):
            fd = os.open(name, DIR_FLAGS, dir_fd=dir_fd)
            try:
                _walk(fd, rel + "/", out)
            finally:
                os.close(fd)
            continue
        if not stat.S_ISREG(st.st_mode):
            raise BuildError(f"special file (FIFO/socket/device) not allowed: {rel}")
        why = path_problem(rel)
        if why:
            raise BuildError(f"path not expressible in a v1 manifest ({why}): {rel!r}")
        fd = os.open(name, FILE_FLAGS, dir_fd=dir_fd)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):  # swapped since the lstat?
                raise BuildError(f"not a regular file: {rel}")
            digest, size = crypto.sha256_fd(fd)
        finally:
            os.close(fd)
        out.append({"path": rel, "sha256": digest, "size": size})


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_manifest(artifact_root, *, release_id: str, release_seq: int,
                   release_version: str, publisher_key_id: str,
                   created: str | None = None) -> bytes:
    """Return canonical manifest bytes describing every regular file under the root.

    The result is re-validated with the verifier's own V6-V12 code, so the
    builder can never emit a manifest that a verifier would call malformed.
    """
    root_fd = os.open(artifact_root, os.O_RDONLY | os.O_DIRECTORY)  # root itself may be a symlink
    try:
        entries: list[dict] = []
        _walk(root_fd, "", entries)
    finally:
        os.close(root_fd)
    entries.sort(key=lambda e: e["path"].encode("ascii"))  # section 2: sorted by path bytes
    value = {
        "schema": SCHEMA,
        "release_id": release_id,
        "release_seq": release_seq,
        "release_version": release_version,
        "publisher_key_id": publisher_key_id,
        "created": created if created is not None else utc_now(),
        "artifacts": entries,
    }
    try:
        data = canonical_bytes(value)
        parse_manifest(data)
    except (ValueError, ManifestError) as e:
        raise BuildError(f"cannot build a valid manifest: {getattr(e, 'reason', '')} {e}") from e
    return data


def signing_message(manifest_bytes: bytes) -> bytes:
    """spec section 5: message = prefix || exact manifest file bytes."""
    return SIGNING_PREFIX + manifest_bytes


def signature_file_bytes(kid: str, signature: bytes) -> bytes:
    """spec 6.1: 'ed25519 <key_id hex> <sig hex>\\n', exactly 202 bytes."""
    out = f"ed25519 {kid} {signature.hex()}\n".encode("ascii")
    assert len(out) == 202
    return out


def sign_manifest(manifest_bytes: bytes, key: Ed25519PrivateKey) -> bytes:
    """Validate, check the key binding, sign; return the detached signature file bytes."""
    try:
        value = parse_manifest(manifest_bytes)  # V6-V12: refuse non-canonical input
    except ManifestError as e:
        raise SignError(f"refusing to sign: {e.reason}: {e.message}") from e
    kid = crypto.key_id(key.public_key())
    if value["publisher_key_id"] != kid:
        raise SignError("refusing to sign: publisher_key_id is not this key's key_id")
    sig = crypto.sign(key, signing_message(manifest_bytes))
    return signature_file_bytes(kid, sig)
