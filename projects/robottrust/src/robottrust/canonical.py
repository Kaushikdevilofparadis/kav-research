"""Shared, signing-free manifest logic: spec sections 2, 3, 4 and steps V6-V12.

Both the builder (manifest.py) and the verifier (verify.py) use this module, so
a bug here hits both sides at once; cross-implementation test vectors guard it.
"""

from __future__ import annotations

import datetime
import json
import re

SCHEMA = "kav.robottrust.manifest/1"
SIGNING_PREFIX = b"KAV-ROBOTTRUST-MANIFEST-v1\n"  # spec section 5: 27 bytes, domain separation
assert len(SIGNING_PREFIX) == 27

MAX_INT = 2**53 - 1                 # 9007199254740991
MAX_ARTIFACTS = 65536
# V2 limit. 65536 entries of long paths would exceed 8 MiB (~1.1 KB/entry max),
# so the size limit is the binding one: builder and signer enforce it too, so a
# publisher can never produce a manifest the verifier must reject (F6).
MANIFEST_MAX_BYTES = 8 * 1024 * 1024
MAX_DEPTH = 4                       # spec 4.3: nesting depth > 4 is rejected

# All regexes are used with re.fullmatch (anchored at both ends). We avoid `$`
# because in Python it also matches just before a trailing "\n".
RE_RELEASE_ID = re.compile(r"[a-z0-9][a-z0-9._-]{0,127}")
RE_VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+_-]{0,63}")
RE_HEX64 = re.compile(r"[0-9a-f]{64}")
RE_CREATED = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})Z")
RE_PATH_CHARS = re.compile(r"[A-Za-z0-9._/-]+")  # POSIX portable filename set plus "/"

TOP_KEYS = {"schema", "release_id", "release_seq", "release_version",
            "publisher_key_id", "created", "artifacts"}
ENTRY_KEYS = {"path", "sha256", "size"}


class ManifestError(Exception):
    """A rejection with a spec reason code (section 7.4) and optional path."""

    def __init__(self, reason: str, message: str, path: str | None = None):
        super().__init__(message)
        self.reason, self.message, self.path = reason, message, path


def _malformed(msg: str) -> ManifestError:
    return ManifestError("MANIFEST_MALFORMED", msg)


# ======================================================================
# Section 4.3 -- strict JSON parsing
# ======================================================================

def _reject_duplicates(pairs):
    """object_pairs_hook: Python's json keeps the LAST duplicate key by default."""
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"duplicate member name {k!r}")
        obj[k] = v
    return obj


def _parse_int(text: str) -> int:
    # Python's grammar already rejects leading zeros ("01") and "+1".
    if text.startswith("-"):
        raise ValueError("negative numbers are not allowed")  # also catches "-0"
    if len(text) > 16:  # 2**53-1 has 16 digits; refuse to build huge ints at all
        raise ValueError("integer too large")
    value = int(text)
    if value > MAX_INT:
        raise ValueError("integer > 2^53-1")
    return value


def _no_float(text: str):
    raise ValueError(f"non-integer number {text!r}")  # any '.', 'e' or 'E'


def _no_constant(text: str):
    raise ValueError(f"{text} is not JSON")  # NaN, Infinity, -Infinity


def _check_tree(value, depth: int = 0) -> None:
    """Depth limit, and no lone surrogates (\\uD800 escapes) in any string.

    Depth counts containers only: {"artifacts":[{...}]} has depth 3.
    """
    if isinstance(value, (list, dict)):
        depth += 1
        if depth > MAX_DEPTH:
            raise ValueError("nesting depth > 4")
    if isinstance(value, str):
        value.encode("utf-8")  # raises UnicodeEncodeError on a lone surrogate
    elif isinstance(value, list):
        for item in value:
            _check_tree(item, depth)
    elif isinstance(value, dict):
        for k, v in value.items():
            k.encode("utf-8")
            _check_tree(v, depth)


def strict_parse(data: bytes):
    """Parse JSON bytes under spec section 4.3. Raises ValueError on any violation.

    Ambiguity (finding F5): JSON whitespace around the top-level value is
    accepted here, because the trust root is human-edited. For manifests it is
    still rejected, by the byte-equality check in V12.
    """
    if data.startswith(b"\xef\xbb\xbf"):
        raise ValueError("UTF-8 BOM")
    text = data.decode("utf-8")  # strict: invalid UTF-8 and encoded surrogates raise
    try:
        value = json.loads(text, object_pairs_hook=_reject_duplicates,
                           parse_int=_parse_int, parse_float=_no_float,
                           parse_constant=_no_constant)
    except RecursionError as e:  # absurdly deep nesting
        raise ValueError("nesting too deep") from e
    # json.loads already rejects trailing non-whitespace data ("Extra data").
    _check_tree(value)
    return value


# ======================================================================
# Section 3 -- path rules
# ======================================================================

def path_problem(path: str) -> str | None:
    """Return why `path` violates section 3 rules 1-5, or None if it is safe."""
    if not 1 <= len(path) <= 1024:
        return "length must be 1-1024"
    if not RE_PATH_CHARS.fullmatch(path):
        return "character outside A-Z a-z 0-9 . _ - /"
    if path.startswith("/") or path.endswith("/"):
        return "leading or trailing '/'"
    for seg in path.split("/"):
        if seg == "":
            return "empty segment ('//')"
        if len(seg) > 255:
            return "segment longer than 255"
        if seg in (".", ".."):
            return "'.' or '..' segment"
    return None


def first_collision(paths: list[str]) -> str | None:
    """Return the first path that collides per section 3 (a)-(c), else None."""
    exact, lower = set(), set()
    for p in paths:
        if p in exact or p.lower() in lower:  # (a) identical, (b) equal after ASCII lower-casing
            return p
        exact.add(p)
        lower.add(p.lower())
    for p in paths:  # (c) "a" listed as a file while "a/b" needs "a" to be a directory
        parts = p.split("/")
        for i in range(1, len(parts)):
            if "/".join(parts[:i]) in exact:
                return p
    return None


# ======================================================================
# Section 2 -- schema checks (V7, V8) and V9-V11
# ======================================================================

def _is_int(v) -> bool:
    return type(v) is int  # NOT isinstance: bool is a subclass of int in Python


def valid_created(s) -> bool:
    m = isinstance(s, str) and RE_CREATED.fullmatch(s)
    if not m:
        return False
    try:  # real proleptic-Gregorian date; hour 0-23, minute/second 0-59 (no leap second)
        datetime.datetime(*(int(g) for g in m.groups()))
    except ValueError:
        return False
    return True


def validate_manifest_value(obj) -> None:
    """Steps V7-V11 on an already-parsed value. Raises ManifestError."""
    # V7: object with a string `schema`
    if not isinstance(obj, dict) or not isinstance(obj.get("schema"), str):
        raise _malformed("top level must be an object with a string 'schema'")
    if obj["schema"] != SCHEMA:
        raise ManifestError("SCHEMA_UNSUPPORTED", f"unsupported schema {obj['schema']!r}")

    # V8: exact member set, types and constraints (everything except path content)
    if set(obj) != TOP_KEYS:
        raise _malformed(f"top-level members must be exactly {sorted(TOP_KEYS)}")
    if not (isinstance(obj["release_id"], str) and RE_RELEASE_ID.fullmatch(obj["release_id"])):
        raise _malformed("release_id invalid")
    if not (_is_int(obj["release_seq"]) and 1 <= obj["release_seq"] <= MAX_INT):
        raise _malformed("release_seq must be an integer 1..2^53-1")
    if not (isinstance(obj["release_version"], str) and RE_VERSION.fullmatch(obj["release_version"])):
        raise _malformed("release_version invalid")
    if not (isinstance(obj["publisher_key_id"], str) and RE_HEX64.fullmatch(obj["publisher_key_id"])):
        raise _malformed("publisher_key_id must be 64 lowercase hex")
    if not valid_created(obj["created"]):
        raise _malformed("created must be YYYY-MM-DDTHH:MM:SSZ and a valid UTC time")
    arts = obj["artifacts"]
    if not isinstance(arts, list) or not 1 <= len(arts) <= MAX_ARTIFACTS:
        raise _malformed("artifacts must be an array of 1..65536 entries")
    for e in arts:
        if not isinstance(e, dict) or set(e) != ENTRY_KEYS:
            raise _malformed("artifact entry members must be exactly path, sha256, size")
        if not isinstance(e["path"], str):
            raise _malformed("artifact path must be a string")
        if not (isinstance(e["sha256"], str) and RE_HEX64.fullmatch(e["sha256"])):
            raise _malformed("artifact sha256 must be 64 lowercase hex")
        if not (_is_int(e["size"]) and 0 <= e["size"] <= MAX_INT):
            raise _malformed("artifact size must be an integer 0..2^53-1")

    paths = [e["path"] for e in arts]
    # V9: path content, first failing entry in manifest order
    for p in paths:
        why = path_problem(p)
        if why:
            raise ManifestError("PATH_UNSAFE", f"unsafe path: {why}", p)
    # V10: collisions
    clash = first_collision(paths)
    if clash is not None:
        raise ManifestError("DUPLICATE_PATH", "path collision", clash)
    # V11: strictly ascending by unsigned bytes (paths are ASCII after V9)
    keys = [p.encode("ascii") for p in paths]
    if any(a >= b for a, b in zip(keys, keys[1:])):
        raise _malformed("artifacts not sorted strictly ascending by path bytes")


# ======================================================================
# Section 4.1 -- canonical serialization (KAV-C14N-1)
# ======================================================================

def canonical_bytes(value) -> bytes:
    """Serialize with no whitespace, keys sorted bytewise, raw ASCII strings.

    Refuses (ValueError) anything a valid manifest cannot contain, so it can
    never silently produce an escape sequence, a float or a non-ASCII byte.
    """
    return _ser(value).encode("ascii")


def _ser(v) -> str:
    if isinstance(v, dict):
        items = sorted(v.items(), key=lambda kv: kv[0].encode("ascii"))
        return "{" + ",".join(_ser(k) + ":" + _ser(x) for k, x in items) + "}"
    if isinstance(v, list):
        return "[" + ",".join(_ser(x) for x in v) + "]"
    if isinstance(v, str):
        if any(not (0x20 <= ord(c) <= 0x7E) or c in '"\\' for c in v):
            raise ValueError("string would need escaping; not allowed in KAV-C14N-1")
        return '"' + v + '"'
    if _is_int(v) and 0 <= v <= MAX_INT:
        return str(v)
    raise ValueError(f"value of type {type(v).__name__} not allowed in KAV-C14N-1")


# ======================================================================
# V6-V12 in one call
# ======================================================================

def parse_manifest(data: bytes) -> dict:
    """Run V6-V12 on exact manifest file bytes and return the parsed value.

    The verifier enforces the 8 MiB limit earlier (V2); this check makes the
    builder and signer refuse oversize output too.
    """
    if len(data) > MANIFEST_MAX_BYTES:
        raise _malformed("manifest larger than 8 MiB")
    try:
        obj = strict_parse(data)                       # V6
    except ValueError as e:  # includes UnicodeDecodeError / JSONDecodeError
        raise _malformed(f"strict JSON parse failed: {e}") from e
    validate_manifest_value(obj)                       # V7-V11
    if canonical_bytes(obj) != data:                   # V12
        raise _malformed("manifest bytes are not canonical (KAV-C14N-1)")
    return obj
