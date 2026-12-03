"""Verifier: spec section 7, steps V1-V19, in exactly that order.

Rules this file follows everywhere:
- The FIRST failing step decides the verdict; its reason code is reported.
- ACCEPT if and only if reason == "OK". There is no warning mode.
- Any exception not mapped to a specific code becomes IO_ERROR (a reject).
  Exceptions are never swallowed: each one ends verification with a reject.
This module imports no builder or signer code (architecture.md section 1).

TOCTOU notes (Agent 04 F4):
- The manifest is read ONCE into one buffer; the same bytes are signature-checked
  (V5), parsed (V6) and compared for canonicality (V12).
- The artifact root is opened ONCE (V16); every artifact is reached by openat()
  from that handle with O_NOFOLLOW, and size + digest come from the same handle.
- Remaining limit: an OK covers the bytes as read. Anyone who can write the
  artifact root can change files after verification (verify-then-use gap,
  architecture.md section 2). Strict mode's walk is a separate pass, so a file
  added between V17 and V18 is caught, but one added after V18 is not.
"""

from __future__ import annotations

import errno
import hashlib
import os
import re
import stat
from dataclasses import dataclass, field

from . import crypto
from .canonical import (MANIFEST_MAX_BYTES, SIGNING_PREFIX, ManifestError, parse_manifest,
                        strict_parse)

TRUST_ROOT_SCHEMA = "kav.robottrust.trustroot/1"
TRUST_ROOT_MAX = 1024 * 1024        # 1 MiB
MANIFEST_MAX = MANIFEST_MAX_BYTES  # 8 MiB, shared with builder/signer
SIG_RE = re.compile(rb"ed25519 ([0-9a-f]{64}) ([0-9a-f]{128})\n")  # fullmatch => exact
SIG_LEN = 202
LABEL_RE = re.compile(r"[\x20\x21\x23-\x5b\x5d-\x7e]{1,128}")  # printable ASCII minus " and \

REASON_CODES = (
    "OK", "TRUST_ROOT_MISSING", "TRUST_ROOT_INVALID", "MANIFEST_MISSING",
    "MANIFEST_MALFORMED", "SCHEMA_UNSUPPORTED", "SIGNATURE_MISSING",
    "SIGNATURE_INVALID", "KEY_UNTRUSTED", "KEY_ID_MISMATCH", "RELEASE_MISMATCH",
    "ROLLBACK_DETECTED", "PATH_UNSAFE", "DUPLICATE_PATH", "ARTIFACT_MISSING",
    "ARTIFACT_SIZE_MISMATCH", "ARTIFACT_DIGEST_MISMATCH", "UNLISTED_FILE", "IO_ERROR",
)


@dataclass(frozen=True)
class VerifyResult:
    ok: bool
    reason: str
    message: str
    details: dict = field(default_factory=dict)

    def to_json_dict(self) -> dict:
        """The section 7.3 result object."""
        d = {k: self.details.get(k) for k in (
            "path", "key_id", "key_label", "release_id", "release_seq", "manifest_sha256")}
        return {"verdict": "ACCEPT" if self.ok else "REJECT",
                "reason": self.reason, "detail": self.message, **d}


class UsageError(ValueError):
    """Bad options: no verdict at all (CLI exit code 2)."""


class Reject(Exception):
    """Internal: carries a reason code out of whichever step failed."""

    def __init__(self, reason: str, message: str, path: str | None = None):
        super().__init__(message)
        self.reason, self.message, self.path = reason, message, path


@dataclass(frozen=True)
class TrustedKey:
    key_id: str
    label: str
    public_key: object  # Ed25519PublicKey


# ======================================================================
# Reading files with a size cap
# ======================================================================

def _read_capped(path, limit: int) -> tuple[bytes, os.stat_result]:
    """Read at most limit+1 bytes (enough to detect 'too big') and fstat the handle."""
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise IsADirectoryError(errno.EISDIR, "not a regular file", str(path))
        chunks, n = [], 0
        while n <= limit:
            chunk = os.read(fd, limit + 1 - n)
            if not chunk:
                break
            chunks.append(chunk)
            n += len(chunk)
        return b"".join(chunks), st
    finally:
        os.close(fd)


# ======================================================================
# V1 -- trust root (section 6.2)
# ======================================================================

def load_trust_root(path) -> dict[str, TrustedKey]:
    """Return {key_id: TrustedKey}. Raises Reject with TRUST_ROOT_MISSING/INVALID.

    Never returns an empty dict: 'no trust root = accept' is impossible.
    """
    try:
        data, _ = _read_capped(path, TRUST_ROOT_MAX)
    except FileNotFoundError:
        raise Reject("TRUST_ROOT_MISSING", "trust root file not found")
    # Other OS errors (permissions, a directory, ...) propagate -> IO_ERROR (finding F6).
    if len(data) == 0:
        raise Reject("TRUST_ROOT_MISSING", "trust root file is empty")

    def bad(msg):
        return Reject("TRUST_ROOT_INVALID", msg)

    if len(data) > TRUST_ROOT_MAX:
        raise bad("trust root larger than 1 MiB")
    try:
        obj = strict_parse(data)
    except ValueError as e:
        raise bad(f"trust root is not strict JSON: {e}")
    if not isinstance(obj, dict) or set(obj) != {"schema", "keys"}:
        raise bad("trust root members must be exactly schema, keys")
    if obj["schema"] != TRUST_ROOT_SCHEMA:
        raise bad("unknown trust root schema")
    keys = obj["keys"]
    if not isinstance(keys, list) or not 1 <= len(keys) <= 64:
        raise bad("keys must be an array of 1..64 entries")
    out: dict[str, TrustedKey] = {}
    for k in keys:
        if not isinstance(k, dict) or set(k) != {"key_id", "label", "public_key"}:
            raise bad("key entry members must be exactly key_id, label, public_key")
        if not (isinstance(k["label"], str) and LABEL_RE.fullmatch(k["label"])):
            raise bad("label must be 1-128 printable ASCII chars without '\"' or '\\'")
        if k["public_key"] in crypto.PUBLISHED_TEST_KEYS:          # EV1-08
            raise bad("public_key is a published RFC 8032 test key or its negation (private half is public)")
        try:
            pub = crypto.public_key_from_hex(k["public_key"])
        except ValueError as e:
            raise bad(f"bad public_key: {e}")
        kid = crypto.key_id(pub)
        if k["key_id"] != kid:  # recompute; never trust the stated key_id
            raise bad("key_id does not match SHA-256 of public_key")
        if kid in out:
            raise bad("duplicate key_id")
        out[kid] = TrustedKey(kid, k["label"], pub)
    return out


# ======================================================================
# V17 -- one artifact, opened without following symlinks (section 7.1)
# ======================================================================

def _classify_open_error(err: OSError, dir_fd: int, name: str, rel: str) -> Reject:
    """Map a failed openat() to a reason code. A symlink always wins as PATH_UNSAFE.

    Why the lstat: on Linux, O_DIRECTORY|O_NOFOLLOW on a symlink reports ENOTDIR,
    not ELOOP, so the errno alone cannot tell 'symlink' from 'not a directory'.
    """
    try:
        is_link = stat.S_ISLNK(os.stat(name, dir_fd=dir_fd, follow_symlinks=False).st_mode)
    except OSError:
        is_link = False
    if is_link or err.errno == errno.ELOOP:
        return Reject("PATH_UNSAFE", "symlink encountered", rel)
    if err.errno in (errno.ENOENT, errno.ENOTDIR):
        return Reject("ARTIFACT_MISSING", "listed artifact does not exist", rel)
    return Reject("IO_ERROR", f"cannot open artifact: {err.strerror}", rel)


def _check_artifact(root_fd: int, entry: dict) -> None:
    rel, segments = entry["path"], entry["path"].split("/")
    opened: list[int] = []
    try:
        cur = root_fd
        for i, seg in enumerate(segments):
            last = i == len(segments) - 1
            flags = (os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK) if last else \
                    (os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                cur = os.open(seg, flags, dir_fd=cur)
            except OSError as e:
                raise _classify_open_error(e, cur, seg, rel)
            opened.append(cur)
        st = os.fstat(cur)                                       # step 2
        if not stat.S_ISREG(st.st_mode):
            raise Reject("PATH_UNSAFE", "not a regular file", rel)
        if st.st_size != entry["size"]:                          # step 3
            raise Reject("ARTIFACT_SIZE_MISMATCH",
                         f"size {st.st_size} != listed {entry['size']}", rel)
        digest, n = crypto.sha256_fd(cur, limit=entry["size"])   # step 4, same handle
        if n != entry["size"]:
            raise Reject("ARTIFACT_SIZE_MISMATCH", "file changed size during read", rel)
        if digest != entry["sha256"]:
            raise Reject("ARTIFACT_DIGEST_MISMATCH", "SHA-256 differs from manifest", rel)
    finally:
        for fd in opened:
            os.close(fd)


# ======================================================================
# V18 -- strict mode walk (section 7.2)
# ======================================================================

def _strict_walk(dir_fd: int, prefix: bytes, listed: set[bytes], own: set) -> None:
    for name in sorted(os.listdir(dir_fd), key=os.fsencode):   # byte-sorted, deterministic
        rel = prefix + os.fsencode(name)                        # raw bytes: non-UTF-8 survives
        st = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
        if stat.S_ISDIR(st.st_mode):
            fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=dir_fd)
            try:
                _strict_walk(fd, rel + b"/", listed, own)
            finally:
                os.close(fd)
        elif stat.S_ISREG(st.st_mode) and (rel in listed or (st.st_dev, st.st_ino) in own):
            continue
        else:  # unlisted file, symlink, FIFO, socket, device, odd name
            raise Reject("UNLISTED_FILE", "entry not listed in manifest",
                         rel.decode("utf-8", "backslashreplace"))


# ======================================================================
# The algorithm
# ======================================================================

def verify_release(trust_root_path, manifest_path, signature_path, artifact_root, *,
                   strict: bool = True, expected_release_id: str | None = None,
                   min_release_seq: int | None = None) -> VerifyResult:
    """Run V1-V19. Returns a VerifyResult; raises only UsageError (no verdict)."""
    if type(strict) is not bool:   # EV3-01: None/0/"" must not silently switch the walk off
        raise UsageError("strict must be True or False")
    if min_release_seq is not None and expected_release_id is None:
        raise UsageError("min_release_seq requires expected_release_id")
    if min_release_seq is not None and (type(min_release_seq) is not int or min_release_seq < 1):
        raise UsageError("min_release_seq must be a positive integer")

    details: dict = {"path": None, "key_id": None, "key_label": None,
                     "release_id": None, "release_seq": None, "manifest_sha256": None}
    try:
        # V1
        trusted = load_trust_root(trust_root_path)
        # V2
        try:
            manifest_bytes, man_st = _read_capped(manifest_path, MANIFEST_MAX)
        except OSError as e:
            raise Reject("MANIFEST_MISSING", f"manifest absent or unreadable: {e.strerror}")
        if len(manifest_bytes) > MANIFEST_MAX:
            raise Reject("MANIFEST_MALFORMED", "manifest larger than 8 MiB")
        # V3
        try:
            sig_bytes, sig_st = _read_capped(signature_path, SIG_LEN)
        except FileNotFoundError:
            raise Reject("SIGNATURE_MISSING", "signature file not found")
        m = SIG_RE.fullmatch(sig_bytes)
        if len(sig_bytes) != SIG_LEN or m is None:
            raise Reject("SIGNATURE_INVALID", "signature file does not match section 6.1")
        sig_kid, sig_hex = m.group(1).decode(), m.group(2).decode()
        # V4: the key_id is only a lookup hint; we never try other keys
        key = trusted.get(sig_kid)
        if key is None:
            raise Reject("KEY_UNTRUSTED", "signature key_id is not in the trust root")
        details["key_id"], details["key_label"] = key.key_id, key.label
        # V5: Ed25519 over prefix || exact file bytes, BEFORE any JSON parsing
        if not crypto.verify(key.public_key, bytes.fromhex(sig_hex),
                             SIGNING_PREFIX + manifest_bytes):
            raise Reject("SIGNATURE_INVALID", "Ed25519 verification failed")
        # V6-V12
        try:
            manifest = parse_manifest(manifest_bytes)
        except ManifestError as e:
            raise Reject(e.reason, e.message, e.path)
        details["release_id"] = manifest["release_id"]
        details["release_seq"] = manifest["release_seq"]
        details["manifest_sha256"] = hashlib.sha256(manifest_bytes).hexdigest()
        # V13
        if manifest["publisher_key_id"] != key.key_id:
            raise Reject("KEY_ID_MISMATCH", "publisher_key_id is not the signing key")
        # V14
        if expected_release_id is not None and manifest["release_id"] != expected_release_id:
            raise Reject("RELEASE_MISMATCH", "release_id is not the expected one")
        # V15
        if min_release_seq is not None and manifest["release_seq"] < min_release_seq:
            raise Reject("ROLLBACK_DETECTED",
                         f"release_seq {manifest['release_seq']} < minimum {min_release_seq}")
        # V16: resolve the root once (a symlink in the root path itself is allowed)
        try:
            root_fd = os.open(artifact_root, os.O_RDONLY | os.O_DIRECTORY)
        except OSError as e:
            raise Reject("IO_ERROR", f"artifact root unusable: {e.strerror}")
        try:
            for entry in manifest["artifacts"]:                     # V17, manifest order
                _check_artifact(root_fd, entry)
            if strict:                                              # V18
                listed = {e["path"].encode("ascii") for e in manifest["artifacts"]}
                own = {(man_st.st_dev, man_st.st_ino), (sig_st.st_dev, sig_st.st_ino)}
                _strict_walk(root_fd, b"", listed, own)
        finally:
            os.close(root_fd)
    except Reject as r:
        details["path"] = r.path
        return VerifyResult(False, r.reason, r.message, details)
    except Exception as e:  # fail closed: anything unexpected is a reject
        return VerifyResult(False, "IO_ERROR", f"{type(e).__name__}: {e}", details)
    return VerifyResult(True, "OK", "all checks passed", details)                # V19
