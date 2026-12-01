"""canonical.py: KAV-C14N-1 serializer, strict parser, path rules, collisions."""

import hashlib
import json
import random

import pytest

from robottrust.canonical import (MAX_INT, ManifestError, canonical_bytes, first_collision,
                                  parse_manifest, path_problem, strict_parse)

EXAMPLE_KID = "21fe31dfa154a261626bf854046fd2271b7bed4b6abe45aa58877ef47f9721b9"
EXAMPLE = {  # spec section 8
    "schema": "kav.robottrust.manifest/1",
    "release_id": "example-nav-stack",
    "release_seq": 3,
    "release_version": "0.3.0",
    "publisher_key_id": EXAMPLE_KID,
    "created": "2026-12-01T00:00:00Z",
    "artifacts": [
        {"path": "config/params.yaml", "size": 9, "sha256": hashlib.sha256(b"rate: 10\n").hexdigest()},
        {"path": "share/nav/.keep", "size": 0, "sha256": hashlib.sha256(b"").hexdigest()},
    ],
}


# ---------------------------------------------------------------- worked example (spec section 8)

def test_worked_example_bytes_match_spec():
    data = canonical_bytes(EXAMPLE)
    assert len(data) == 473
    assert hashlib.sha256(data).hexdigest() == \
        "dfe1c2fa7deee537493c37f35af06cb189e0fd6e4f08aa1341e6f85af37f6459"
    msg = b"KAV-ROBOTTRUST-MANIFEST-v1\n" + data
    assert len(msg) == 500
    assert hashlib.sha256(msg).hexdigest() == \
        "72279a73a600493b6ec80a55a87eb56aefeec5794e049487c8103116858a4c21"


# ---------------------------------------------------------------- round trip

def random_manifest(rng: random.Random) -> dict:
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-"
    paths = set()
    while len(paths) < rng.randint(1, 30):
        segs = []
        for _ in range(rng.randint(1, 4)):
            seg = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 12)))
            segs.append(seg if seg not in (".", "..") else "x")
        paths.add("/".join(segs))
    paths = sorted(paths, key=str.encode)
    # drop case- and file/dir collisions so the value is valid
    keep, lower = [], set()
    for p in paths:
        if p.lower() in lower or any(p.startswith(q + "/") for q in keep):
            continue
        keep.append(p)
        lower.add(p.lower())
    return {
        "schema": "kav.robottrust.manifest/1",
        "release_id": "r" + str(rng.randint(0, 10**6)),
        "release_seq": rng.choice([1, 2, 10**15, MAX_INT, rng.randint(1, MAX_INT)]),
        "release_version": "1.0.0+b" + str(rng.randint(0, 99)),
        "publisher_key_id": "%064x" % rng.getrandbits(256),
        "created": "2026-02-28T23:59:59Z",
        "artifacts": [{"path": p, "sha256": "%064x" % rng.getrandbits(256),
                       "size": rng.choice([0, 1, MAX_INT, rng.randint(0, MAX_INT)])} for p in keep],
    }


def test_canonical_roundtrip_is_identity():
    rng = random.Random(1234)
    for _ in range(200):
        value = random_manifest(rng)
        data = canonical_bytes(value)
        assert parse_manifest(data) == value
        assert canonical_bytes(json.loads(data)) == data


def test_canonical_output_has_no_whitespace_or_newline():
    data = canonical_bytes(EXAMPLE)
    assert b" " not in data and b"\n" not in data and not data.startswith(b"\xef\xbb\xbf")


@pytest.mark.parametrize("bad", [1.5, True, None, -1, MAX_INT + 1, "a\"b", "a\\b", "caf\u00e9", "\x7f"])
def test_serializer_refuses_values_a_manifest_cannot_hold(bad):
    with pytest.raises(ValueError):
        canonical_bytes({"x": bad})


# ---------------------------------------------------------------- RFC 8785 comparison

def jcs_reference(v) -> bytes:
    """A small RFC 8785 serializer written from the RFC's rules, for comparison.

    LIMITATION: written by the same agent as the implementation, so it is not an
    independent implementation. Number handling covers integers only (ECMAScript
    prints integers below 1e21 as plain digits); floats are out of scope.
    """
    def ser(x):
        if isinstance(x, dict):  # RFC 8785 3.2.3: sort by UTF-16 code units
            items = sorted(x.items(), key=lambda kv: kv[0].encode("utf-16-be"))
            return "{" + ",".join(ser(k) + ":" + ser(val) for k, val in items) + "}"
        if isinstance(x, list):
            return "[" + ",".join(ser(i) for i in x) + "]"
        if isinstance(x, str):  # RFC 8785 3.2.2.2 string escaping
            out = []
            for c in x:
                o = ord(c)
                if c == '"' or c == "\\":
                    out.append("\\" + c)
                elif o < 0x20:
                    out.append({8: "\\b", 9: "\\t", 10: "\\n", 12: "\\f", 13: "\\r"}.get(o, "\\u%04x" % o))
                else:
                    out.append(c)
            return '"' + "".join(out) + '"'
        if type(x) is int and abs(x) < 10**21:
            return str(x)
        raise ValueError("outside the subset this reference handles")
    return ser(v).encode("utf-8")


def test_canonical_equals_jcs_reference_for_valid_manifests():
    rng = random.Random(8785)
    samples = [EXAMPLE] + [random_manifest(rng) for _ in range(300)]
    for value in samples:
        assert canonical_bytes(value) == jcs_reference(value)


# ---------------------------------------------------------------- strict parser (section 4.3)

@pytest.mark.parametrize("raw", [
    b'\xef\xbb\xbf{"a":1}',          # BOM
    b'{"a":"\xff"}',                  # invalid UTF-8
    b'{"a":"\xed\xa0\x80"}',          # UTF-8-encoded surrogate
    b'{"a":"\\ud800"}',               # lone surrogate escape
    b'{"a":1,"a":2}',                 # duplicate member
    b'{"a":{"b":1,"b":1}}',           # duplicate member, nested
    b'{"a":NaN}', b'{"a":Infinity}', b'{"a":-Infinity}',
    b'{"a":-1}', b'{"a":-0}', b'{"a":1.0}', b'{"a":1e3}', b'{"a":1E3}', b'{"a":01}',
    b'{"a":9007199254740992}',        # 2^53
    b'{"a":' + b"9" * 5000 + b"}",    # huge integer literal
    b'{"a":[[[[1]]]]}',               # depth 5
    b'[' * 100000 + b']' * 100000,    # very deep: RecursionError must become a reject
    b'{"a":1}x', b'{"a":1}{}',        # trailing data
    b'', b'{', b"{'a':1}",
])
def test_strict_parse_rejects(raw):
    with pytest.raises(ValueError):
        strict_parse(raw)


def test_strict_parse_accepts_limits():
    assert strict_parse(b'{"a":9007199254740991}') == {"a": MAX_INT}
    assert strict_parse(b'{"a":[{"b":[1]}]}') == {"a": [{"b": [1]}]}  # depth 4 is allowed


# ---------------------------------------------------------------- path rules (section 3)

@pytest.mark.parametrize("p", [
    "", "/etc/passwd", "a/", "a//b", "../x", "a/../b", "a/./b", ".", "..",
    "a\\b", "C:/x", "C:x", "//server/share", "a b", "a\x00b", "a\nb", "caf\u00e9",
    "a" * 256, "x/" * 512 + "y", "a*b", "a:b",
])
def test_unsafe_paths(p):
    assert path_problem(p) is not None


@pytest.mark.parametrize("p", [".keep", "-rf", "a/.b/c", "a" * 255, "A-Z_0.9/x", "..."])
def test_safe_paths(p):
    assert path_problem(p) is None


@pytest.mark.parametrize("paths,clash", [
    (["a", "a"], "a"),                       # (a)
    (["README", "readme"], "readme"),        # (b)
    (["a", "a/b"], "a/b"),                   # (c)
    (["a/b", "a/b/c/d"], "a/b/c/d"),         # (c) deeper
    (["ab", "a/b"], None),
    (["a.b", "a/b"], None),
])
def test_collisions(paths, clash):
    assert first_collision(paths) == clash


def test_parse_manifest_reports_reason_codes():
    def code(value):
        with pytest.raises(ManifestError) as e:
            parse_manifest(canonical_bytes(value))
        return e.value.reason
    v = json.loads(canonical_bytes(EXAMPLE))
    assert code({**v, "schema": "kav.robottrust.manifest/2"}) == "SCHEMA_UNSUPPORTED"
    assert code({**v, "artifacts": [{**v["artifacts"][0], "path": "../x"}]}) == "PATH_UNSAFE"
    assert code({**v, "artifacts": v["artifacts"][::-1]}) == "MANIFEST_MALFORMED"


# ---------------------------------------------------------------- Agent 04 F2: trailing newline

@pytest.mark.parametrize("field,value", [
    ("release_id", "example\n"), ("release_version", "1.0\n"),
    ("publisher_key_id", EXAMPLE_KID + "\n"), ("created", "2026-12-01T00:00:00Z\n"),
])
def test_trailing_newline_never_passes_a_field_regex(field, value):
    """Python's `$` matches before a final \\n; fullmatch() does not."""
    v = json.loads(canonical_bytes(EXAMPLE))
    v[field] = value
    data = json.dumps(v, sort_keys=True, separators=(",", ":")).encode()
    with pytest.raises(ManifestError) as e:
        parse_manifest(data)
    assert e.value.reason == "MANIFEST_MALFORMED"


def test_trailing_newline_in_path_or_digest():
    assert path_problem("a/b\n") is not None
    v = json.loads(canonical_bytes(EXAMPLE))
    v["artifacts"][0]["sha256"] += "\n"
    with pytest.raises(ManifestError) as e:
        parse_manifest(json.dumps(v, sort_keys=True, separators=(",", ":")).encode())
    assert e.value.reason == "MANIFEST_MALFORMED"


# ---------------------------------------------------------------- Agent 04 F7: case-insensitive duplicates

def test_case_insensitive_duplicate_paths_rejected():
    assert first_collision(["A.bin", "a.bin"]) == "a.bin"
    assert first_collision(["Dir/x", "dir/X"]) == "dir/X"
