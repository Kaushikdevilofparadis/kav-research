#!/usr/bin/env python3
"""RT-E003 harness — published-key denylist, boolean `strict`, default-options
added/removed/modified files.

Predictions are locked in experiments/RT-E003/RT-E003.md (committed before this
harness existed and before the v0.1.2 change). This script only observes; it never
edits expectations after seeing results. It refuses to run on a dirty tree (EV-004 S3).

Usage (from the repository root):
    python3 experiments/RT-E003/run_experiment.py --arm baseline|treatment [--out PATH]

Only PUBLIC keys from RFC 8032 are used. No published secret key is stored here.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "projects" / "robottrust" / "src"))

import cryptography  # noqa: E402
import robottrust  # noqa: E402
from robottrust import crypto  # noqa: E402
from robottrust.manifest import build_manifest, sign_manifest  # noqa: E402
from robottrust.verify import Reject, UsageError, load_trust_root, verify_release  # noqa: E402

SEED = 20261203
RELEASE_ID = "kav-sim-amr-rt-e003"
CREATED = "2026-12-03T00:00:00Z"
RT_E001_FINGERPRINT = "068f9bd13cebcec17ef231fe51ca75c43eddbf0c70376ea6052fa41b78191513"

# RFC 8032 published PUBLIC keys. Section 7.1 TEST 1-3 and both section 7.2 keys were
# cross-checked against the RFC's printed secrets on 2026-12-02 (EV-004, F-001).
S71 = {
    "7.1 TEST 1": "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
    "7.1 TEST 2": "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c",
    "7.1 TEST 3": "fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025",
    "7.1 TEST 1024": "278117fc144c72340f67d0f2316e8386ceffbf2b2428c9c51fef7c597f1d426e",
    "7.1 TEST SHA(abc)": "ec172b93ad5e563bf4932c70e1245034c35467ef2efd4d64ebf819683467e2bf",
}
S72 = {
    "7.2 ctx foo/bar/foo2": "dfc9425e4f968f7f0c29f0259cf5f9aed6851c2bb4ad8bfb860cfee0ab248292",
    "7.2 ctx foo3": "0f1d1274943b91415889152e893d80e93275a1fc0b65fd71b4b0dda10ad7d772",
}

# Locked predictions, copied from RT-E003.md (do not edit after a run).
# A list gives one prediction per instance, in instance order.
PREDICTIONS = {
    "baseline": {
        "E3-V": "ACCEPT", "E3-1": "LOADS", "E3-2": "LOADS", "E3-3": "REJECT:TRUST_ROOT_INVALID",
        "E3-4": "LOADS", "E3-5a": "ACCEPT", "E3-5b": "REJECT:UNLISTED_FILE",
        "E3-6": ["REJECT:UNLISTED_FILE", "ACCEPT"],
        "E3-7a": "REJECT:UNLISTED_FILE", "E3-7b": "REJECT:UNLISTED_FILE",
        "E3-8a": "REJECT:ARTIFACT_MISSING", "E3-8b": "REJECT:ARTIFACT_DIGEST_MISMATCH",
        "E3-9": "IDENTICAL", "E3-B": "ACCEPT"},
    "treatment": {
        "E3-V": "ACCEPT", "E3-1": "REJECT:TRUST_ROOT_INVALID", "E3-2": "REJECT:TRUST_ROOT_INVALID",
        "E3-3": "REJECT:TRUST_ROOT_INVALID", "E3-4": "LOADS", "E3-5a": "USAGE_ERROR",
        "E3-5b": "USAGE_ERROR", "E3-6": ["REJECT:UNLISTED_FILE", "ACCEPT"],
        "E3-7a": "REJECT:UNLISTED_FILE", "E3-7b": "REJECT:UNLISTED_FILE",
        "E3-8a": "REJECT:ARTIFACT_MISSING", "E3-8b": "REJECT:ARTIFACT_DIGEST_MISMATCH",
        "E3-9": "IDENTICAL", "E3-B": "ACCEPT"},
}


def git(*args):
    try:
        return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def fixture_module():
    spec = importlib.util.spec_from_file_location(
        "kav_fixture", REPO / "experiments" / "fixtures" / "generate_fixture.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def negate(pub_hex: str) -> str:
    """Encoding of -A: same y, opposite x sign (toggle bit 255)."""
    raw = bytearray(bytes.fromhex(pub_hex))
    raw[31] ^= 0x80
    return raw.hex()


def trust_root(keys):
    return json.dumps({"schema": "kav.robottrust.trustroot/1", "keys": [
        {"key_id": crypto.key_id(bytes.fromhex(h)), "label": label, "public_key": h}
        for label, h in keys]}, indent=2) + "\n"


def pub_hex(key):
    return crypto.public_key_raw(key.public_key()).hex()


def load_outcome(path: Path) -> str:
    try:
        load_trust_root(path)
        return "LOADS"
    except Reject as e:
        return f"REJECT:{e.reason}"


class Release:
    def __init__(self, base: Path):
        self.base, self.root = base, base / "artifacts"
        self.manifest, self.sig, self.tr = base / "manifest.json", base / "manifest.sig", base / "trust-root.json"

    def make(self, fx, seed, key, seq, version, trust_keys):
        self.base.mkdir(parents=True)
        fx.write_fixture(self.root, seed)
        m = build_manifest(self.root, release_id=RELEASE_ID, release_seq=seq, release_version=version,
                           publisher_key_id=crypto.key_id(key.public_key()), created=CREATED)
        self.manifest.write_bytes(m)
        self.sig.write_bytes(sign_manifest(m, key))
        self.tr.write_text(trust_root(trust_keys))
        return self

    def copy(self, dest: Path):
        shutil.copytree(self.base, dest, symlinks=True)
        return Release(dest)

    def listed(self):
        return [a["path"] for a in json.loads(self.manifest.read_bytes())["artifacts"]]

    def verify(self, **opts):
        try:
            r = verify_release(self.tr, self.manifest, self.sig, self.root, **opts)
        except UsageError:
            return "USAGE_ERROR"
        return "ACCEPT" if r.ok else f"REJECT:{r.reason}"


def random_rel(rng, i, leaf):
    depth = rng.randint(0, 3)
    parts = [f"d{rng.randrange(10**6):06d}" for _ in range(depth)]
    return Path(*parts, leaf)


def add_file(rng, root: Path, i: int):
    rel = random_rel(rng, i, f"added_{i:02d}_{rng.randrange(10**6):06d}."
                     f"{rng.choice(['so', 'py', 'yaml', 'bin', 'launch.py'])}")
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(rng.randbytes(rng.randint(0, 4096)))
    return rel.as_posix()


def add_ros2_package(root: Path, name: str):
    marker = root / "share/ament_index/resource_index/packages" / name
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_bytes(b"")
    node = root / "lib" / name / f"{name}_node"
    node.parent.mkdir(parents=True, exist_ok=True)
    node.write_bytes(b"#!/bin/sh\necho simulated attacker node\n")
    node.chmod(0o755)
    return f"{marker.relative_to(root)} + {node.relative_to(root)}"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=["baseline", "treatment"])
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    if git("status", "--porcelain"):
        print("refusing to run: working tree is dirty (RT-E003 design, EV-004 S3)", file=sys.stderr)
        return 2
    rng = random.Random(SEED)
    fx = fixture_module()
    rows = []
    counters: dict[str, int] = {}

    def record(sid, desc, got):
        i = counters.get(sid, 0)
        counters[sid] = i + 1
        exp = PREDICTIONS[args.arm][sid]
        exp = exp[i] if isinstance(exp, list) else exp
        rows.append({"id": sid, "instance": i, "input": desc, "expected": exp,
                     "actual": got, "match": got == exp})

    with tempfile.TemporaryDirectory(prefix="kav-rt-e003-") as t:
        t = Path(t)
        pub = crypto.generate_private_key()
        cur = Release(t / "cur").make(fx, fx.DEFAULT_SEED, pub, 3, "3.0.0",
                                      [("RT-E003 publisher (throwaway)", pub_hex(pub))])

        record("E3-V", "authentic release, unchanged, default options", cur.verify())

        for label, h in S72.items():
            p = t / f"e31-{len(rows)}.json"
            p.write_text(trust_root([(f"RFC 8032 {label}", h)]))
            record("E3-1", f"trust root with RFC 8032 {label} public key", load_outcome(p))

        for label, h in {**S71, **S72}.items():
            p = t / f"e32-{len(rows)}.json"
            p.write_text(trust_root([(f"negated {label}", negate(h))]))
            record("E3-2", f"trust root with sign-flipped encoding of RFC 8032 {label}", load_outcome(p))

        for label, h in S71.items():
            p = t / f"e33-{len(rows)}.json"
            p.write_text(trust_root([(f"RFC 8032 {label}", h)]))
            record("E3-3", f"trust root with RFC 8032 {label} public key", load_outcome(p))

        for i in range(20):
            p = t / f"e34-{i}.json"
            p.write_text(trust_root([(f"fresh key {i}", pub_hex(crypto.generate_private_key()))]))
            record("E3-4", f"trust root with freshly generated key {i}", load_outcome(p))

        for sid, values in (("E3-5a", [None, 0, "", []]), ("E3-5b", [1, "yes"])):
            for v in values:
                r = cur.copy(t / f"e35-{len(rows)}")
                rel = add_file(rng, r.root, len(rows))
                record(sid, f"added {rel}; strict={v!r}", r.verify(strict=v))

        for v in (True, False):
            r = cur.copy(t / f"e36-{len(rows)}")
            rel = add_file(rng, r.root, len(rows))
            record("E3-6", f"added {rel}; strict={v!r}", r.verify(strict=v))

        for i in range(20):
            r = cur.copy(t / f"e37a-{i}")
            rel = add_file(rng, r.root, i)
            record("E3-7a", f"added unlisted file {rel}", r.verify())

        for i in range(5):
            r = cur.copy(t / f"e37b-{i}")
            desc = add_ros2_package(r.root, f"evil_pkg_{rng.randrange(10**4):04d}")
            record("E3-7b", f"added ROS 2 package {desc}", r.verify())

        for i in range(5):
            r = cur.copy(t / f"e38a-{i}")
            victim = rng.choice(r.listed())
            (r.root / victim).unlink()
            record("E3-8a", f"removed listed file {victim}", r.verify())

        for i in range(5):
            r = cur.copy(t / f"e38b-{i}")
            victim = rng.choice([p for p in r.listed() if (r.root / p).stat().st_size > 0])
            data = bytearray((r.root / victim).read_bytes())
            off = rng.randrange(len(data))
            data[off] ^= 0xFF
            (r.root / victim).write_bytes(bytes(data))
            record("E3-8b", f"modified {victim}: byte {off} XOR 0xFF, size unchanged", r.verify())

        out = t / "rt-e001.json"
        proc = subprocess.run([sys.executable, str(REPO / "experiments/RT-E001/run_experiment.py"), "--out", str(out)],
                              cwd=REPO, capture_output=True, text=True,
                              env={"PYTHONPATH": str(REPO / "projects/robottrust/src"), "PATH": os.environ.get("PATH", "/usr/bin:/bin")})
        fp = None
        if out.exists():
            data = json.loads(out.read_text())
            fp = data.get("outcome_fingerprint") or data.get("summary", {}).get("outcome_fingerprint")
        record("E3-9", f"RT-E001 re-run (exit {proc.returncode}); fingerprint {fp}",
               "IDENTICAL" if fp == RT_E001_FINGERPRINT and proc.returncode == 0 else f"DIFFERENT:{fp}")

        for i in range(3):
            r = cur.copy(t / f"e3b-{i}")
            rel = random_rel(rng, i, f"empty_{rng.randrange(10**6):06d}")
            (r.root / rel).mkdir(parents=True)
            record("E3-B", f"added empty unlisted directory {rel.as_posix()}", r.verify())

    by = {}
    for r in rows:
        by.setdefault(r["id"], []).append(r["match"])
    summary = {k: f"{sum(v)}/{len(v)}" for k, v in by.items()}
    fingerprint = hashlib.sha256(json.dumps([(r["id"], r["instance"], r["actual"]) for r in rows]).encode()).hexdigest()
    result = {
        "experiment": "RT-E003", "arm": args.arm, "seed": SEED,
        "git": {"commit": git("rev-parse", "HEAD"), "dirty": False},
        "environment": {"python": platform.python_version(), "platform": platform.platform(),
                        "cryptography": cryptography.__version__, "robottrust": robottrust.__version__},
        "predictions_total": len(rows), "predictions_matched": sum(r["match"] for r in rows),
        "summary_matches": summary, "all_match": all(r["match"] for r in rows),
        "outcome_fingerprint": fingerprint, "rows": rows,
    }
    if args.out:
        Path(args.out).write_text(json.dumps(result, indent=2) + "\n")
    for k, v in summary.items():
        print(f"{k:6} matches {v}")
    print(f"arm={args.arm} matched={result['predictions_matched']}/{result['predictions_total']} "
          f"all_match={result['all_match']} fingerprint={fingerprint[:16]}")
    return 0 if result["all_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
