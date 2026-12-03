"""Command-line interface for RobotTrust v0.1.

This file is glue only. Every security decision lives in the library:
  keygen          -> crypto.generate_private_key / write_private_key
  manifest create -> manifest.build_manifest
  manifest sign   -> manifest.sign_manifest
  verify          -> verify.verify_release (spec section 7, V1-V19)
  trust-root      -> verify.load_trust_root re-checks what we write

Exit codes
  verify:         0 ACCEPT, 1 REJECT (any reason code, including IO_ERROR),
                  2 usage error or internal CLI error (no verdict).
  other commands: 0 success, 1 refused or failed, 2 usage or internal error.

The CLI never prints private key material: only paths, key_ids and public keys.
An ACCEPT covers C2 (artifact integrity) and C3 (release authenticity) of the
listed files as read. It is not attestation, runtime integrity or safety.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import sys
from pathlib import Path

from . import __version__, crypto
from .canonical import MANIFEST_MAX_BYTES
from .manifest import BuildError, SignError, build_manifest, sign_manifest
from .verify import LABEL_RE, TRUST_ROOT_SCHEMA, Reject, UsageError, load_trust_root, verify_release

DEFAULT_KEY_DIR = "~/.kav/keys"
DEFAULT_KEY_NAME = "robottrust-signing"
DEFAULT_MANIFEST = "robottrust-manifest.json"     # spec section 1 default names
KEY_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
DIGITS_RE = re.compile(r"[0-9]{1,16}")             # 2^53-1 has 16 digits
PUB_FILE_RE = re.compile(r"([0-9a-f]{64})\n?")     # our .pub format: hex + optional LF


class CliError(Exception):
    """A refusal or failure with a message for the user (exit code 1)."""


# ======================================================================
# Small helpers
# ======================================================================

def _positive_int(text: str) -> int:
    """argparse type: plain decimal digits only (int() would also take '+3', ' 3', '1_0')."""
    if not DIGITS_RE.fullmatch(text) or int(text) < 1:
        raise argparse.ArgumentTypeError(f"must be a positive integer, got {text!r}")
    return int(text)


def _write_new_file(path: Path, data: bytes, mode: int = 0o644, force: bool = False) -> None:
    """Write `data` to a NEW file. Refuses to overwrite unless force; never follows a symlink."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | (os.O_TRUNC if force else os.O_EXCL)
    try:
        fd = os.open(path, flags, mode)
    except FileExistsError:
        raise CliError(f"refusing to overwrite existing file: {path} (use --force)")
    try:
        view = memoryview(data)
        while view:
            view = view[os.write(fd, view):]
    finally:
        os.close(fd)


def _git_work_tree(path: Path) -> Path | None:
    """Return the directory containing `.git` if `path` lies inside a git working tree."""
    p = path
    while not p.exists():          # out-dir may not exist yet: check its nearest ancestor
        p = p.parent
    p = p.resolve()
    for d in (p, *p.parents):
        if (d / ".git").exists():  # a directory, or a file in worktrees/submodules
            return d
    return None


def _inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def read_public_key_file(path: Path):
    """Read a .pub file written by keygen: 64 lowercase hex chars, optional trailing LF.

    Goes through crypto.public_key_from_hex, so off-curve and low-order keys are refused.
    """
    try:
        data = path.read_bytes()[:200]
    except OSError as e:
        raise CliError(f"cannot read public key file {path}: {e.strerror}")
    m = PUB_FILE_RE.fullmatch(data.decode("ascii", "replace"))
    if not m:
        raise CliError(f"{path}: expected 64 lowercase hex characters (a keygen .pub file)")
    try:
        return crypto.public_key_from_hex(m.group(1))
    except ValueError as e:
        raise CliError(f"{path}: {e}")


# ======================================================================
# keygen
# ======================================================================

def cmd_keygen(args) -> int:
    if not KEY_NAME_RE.fullmatch(args.name):
        raise CliError("--name must be 1-64 chars of A-Z a-z 0-9 . _ - and not start with . _ -")
    out_dir = Path(os.path.expanduser(args.out_dir))
    repo = _git_work_tree(out_dir)
    if repo is not None and not args.allow_in_repo:
        raise CliError(f"refusing to write a private key inside the git working tree {repo} "
                       "(AGENTS.md section 4); choose another --out-dir or pass --allow-in-repo")
    priv_path, pub_path = out_dir / f"{args.name}.key", out_dir / f"{args.name}.pub"
    for p in (priv_path, pub_path):           # check both BEFORE writing either
        if os.path.lexists(p):
            raise CliError(f"refusing to overwrite existing file: {p}")
    out_dir.mkdir(mode=0o700, parents=True, exist_ok=True)

    key = crypto.generate_private_key()
    try:
        crypto.write_private_key(key, priv_path)   # 0600, O_EXCL, O_NOFOLLOW
    except FileExistsError:                        # lost a race with another writer
        raise CliError(f"refusing to overwrite existing file: {priv_path}")
    pub_hex = crypto.public_key_raw(key.public_key()).hex()
    _write_new_file(pub_path, (pub_hex + "\n").encode("ascii"))
    print(f"key_id: {crypto.key_id(key.public_key())}")
    print(f"public_key: {pub_hex}")
    print(f"private_key_file: {priv_path}  (mode 0600; never share or commit it)")
    print(f"public_key_file: {pub_path}")
    return 0


# ======================================================================
# trust-root (convenience: build a verifier trust root from .pub files)
# ======================================================================

def cmd_trust_root(args) -> int:
    labels = args.label or []
    if labels and len(labels) != len(args.public_keys):
        raise CliError("give either no --label or exactly one --label per public key")
    keys = []
    for i, p in enumerate(args.public_keys):
        pub = read_public_key_file(Path(p))
        label = labels[i] if labels else Path(p).stem
        if not LABEL_RE.fullmatch(label):
            raise CliError(f"label {label!r}: 1-128 printable ASCII chars without '\"' or '\\'")
        if crypto.public_key_raw(pub).hex() in crypto.PUBLISHED_TEST_KEYS:   # EV1-08
            raise CliError(f"{p}: published RFC 8032 test key (or its negation); its private half is public, never trust it")
        keys.append({"key_id": crypto.key_id(pub), "label": label,
                     "public_key": crypto.public_key_raw(pub).hex()})
    data = json.dumps({"schema": TRUST_ROOT_SCHEMA, "keys": keys}, indent=2) + "\n"
    out = Path(args.output)
    _write_new_file(out, data.encode("ascii"), force=args.force)
    try:                       # re-check with the verifier's own loader (V1)
        load_trust_root(out)
    except Reject as r:
        raise CliError(f"written trust root fails validation: {r.reason}: {r.message}")
    print(f"trust_root: {out} ({len(keys)} key(s))")
    for k in keys:
        print(f"  {k['key_id']}  {k['label']}")
    return 0


# ======================================================================
# manifest create / manifest sign
# ======================================================================

def cmd_manifest_create(args) -> int:
    pub = read_public_key_file(Path(args.publisher_key))
    try:
        data = build_manifest(args.release_dir, release_id=args.release_id,
                              release_seq=args.sequence, release_version=args.version,
                              publisher_key_id=crypto.key_id(pub), created=args.created)
    except BuildError as e:
        raise CliError(f"cannot build manifest: {e}")
    except OSError as e:
        raise CliError(f"cannot read release directory {args.release_dir}: {e.strerror}")
    out = Path(args.output)
    if _inside(out.parent, Path(args.release_dir)):
        print("warning: manifest written inside the release directory; spec section 1 "
              "says it SHOULD live outside, and a later 'manifest create' would list it",
              file=sys.stderr)
    _write_new_file(out, data, force=args.force)
    n = len(json.loads(data)["artifacts"])
    print(f"manifest: {out} ({n} artifacts, {len(data)} bytes)")
    return 0


def cmd_manifest_sign(args) -> int:
    key_path = Path(args.key)
    try:
        mode = key_path.stat().st_mode
    except OSError as e:
        raise CliError(f"cannot read private key file {key_path}: {e.strerror}")
    if mode & (stat.S_IRWXG | stat.S_IRWXO):
        print(f"warning: {key_path} is accessible by group/others "
              f"(mode {stat.S_IMODE(mode):04o}); expected 0600", file=sys.stderr)
    try:
        key = crypto.load_private_key(key_path)
    except (ValueError, TypeError, OSError) as e:
        # Only the exception type: never echo anything derived from the key file's contents.
        raise CliError(f"cannot load Ed25519 private key from {key_path} ({type(e).__name__})")
    try:
        with open(args.manifest, "rb") as f:
            manifest_bytes = f.read(MANIFEST_MAX_BYTES + 1)
    except OSError as e:
        raise CliError(f"cannot read manifest {args.manifest}: {e.strerror}")
    try:
        sig = sign_manifest(manifest_bytes, key)
    except SignError as e:
        raise CliError(str(e))
    out = Path(args.output or args.manifest + ".sig")
    _write_new_file(out, sig, force=args.force)
    print(f"signature: {out}")
    print(f"key_id: {crypto.key_id(key.public_key())}")
    return 0


# ======================================================================
# verify
# ======================================================================

def cmd_verify(args) -> int:
    try:
        result = verify_release(args.trust_root, args.manifest, args.signature,
                                args.release_dir, strict=not args.allow_unlisted,
                                expected_release_id=args.release_id,
                                min_release_seq=args.min_sequence)
    except UsageError as e:
        print(f"robottrust verify: usage error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(result.to_json_dict(), sort_keys=True))
    return 0 if result.ok else 1


# ======================================================================
# Argument parsing
# ======================================================================

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="robottrust",
        description="RobotTrust v0.1 research prototype: signed release manifests "
                    "(artifact integrity + release authenticity only; not attestation).")
    p.add_argument("--version", action="version", version=f"robottrust {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    k = sub.add_parser("keygen", help="generate an Ed25519 signing key pair")
    k.add_argument("--out-dir", default=DEFAULT_KEY_DIR, help=f"default {DEFAULT_KEY_DIR}")
    k.add_argument("--name", default=DEFAULT_KEY_NAME,
                   help=f"writes NAME.key (private, 0600) and NAME.pub; default {DEFAULT_KEY_NAME}")
    k.add_argument("--allow-in-repo", action="store_true",
                   help="permit writing inside a git working tree (normally refused)")
    k.set_defaults(func=cmd_keygen)

    t = sub.add_parser("trust-root", help="write a verifier trust-root file from .pub files")
    t.add_argument("public_keys", nargs="+", metavar="PUB")
    t.add_argument("--label", action="append", help="one per PUB; default is the file stem")
    t.add_argument("-o", "--output", default="trust-root.json")
    t.add_argument("--force", action="store_true", help="overwrite an existing output file")
    t.set_defaults(func=cmd_trust_root)

    m = sub.add_parser("manifest", help="create or sign a release manifest")
    msub = m.add_subparsers(dest="manifest_command", required=True)

    c = msub.add_parser("create", help="describe every file under RELEASE_DIR")
    c.add_argument("release_dir", metavar="RELEASE_DIR")
    c.add_argument("--release-id", required=True, help="release line, e.g. example-nav-stack")
    c.add_argument("--sequence", required=True, type=_positive_int,
                   help="release_seq: integer >= 1, monotonic per release line")
    c.add_argument("--version", required=True, help="release_version label (not used for ordering)")
    c.add_argument("--publisher-key", required=True, metavar="PUB", help="the signer's .pub file")
    c.add_argument("--created", help="YYYY-MM-DDTHH:MM:SSZ (default: now, UTC)")
    c.add_argument("-o", "--output", default=DEFAULT_MANIFEST)
    c.add_argument("--force", action="store_true", help="overwrite an existing output file")
    c.set_defaults(func=cmd_manifest_create)

    s = msub.add_parser("sign", help="write a detached signature for MANIFEST")
    s.add_argument("manifest", metavar="MANIFEST")
    s.add_argument("--key", required=True, metavar="PRIVATE", help="NAME.key from keygen")
    s.add_argument("-o", "--output", help="default: MANIFEST.sig")
    s.add_argument("--force", action="store_true", help="overwrite an existing output file")
    s.set_defaults(func=cmd_manifest_sign)

    v = sub.add_parser("verify", help="verify RELEASE_DIR against a signed manifest")
    v.add_argument("release_dir", metavar="RELEASE_DIR")
    v.add_argument("--manifest", required=True)
    v.add_argument("--signature", required=True)
    v.add_argument("--trust-root", required=True)
    v.add_argument("--release-id", help="expected release_id (spec expected_release_id)")
    v.add_argument("--min-sequence", type=_positive_int,
                   help="reject release_seq below N (spec min_release_seq); needs --release-id")
    v.add_argument("--strict", action="store_true",
                   help="(default since v0.1.1; kept for compatibility) reject files not listed in the manifest")
    v.add_argument("--allow-unlisted", action="store_true",
                   help="OPT-OUT: accept extra files that are not in the manifest (EV-001 EV1-04)")
    v.set_defaults(func=cmd_verify)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)   # bad usage: argparse exits with code 2
    try:
        return args.func(args)
    except CliError as e:
        print(f"robottrust: error: {e}", file=sys.stderr)
        return 1
    except Exception as e:  # a bug in the CLI itself: no verdict, exit 2
        print(f"robottrust: internal error: {type(e).__name__}: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
