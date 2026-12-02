#!/usr/bin/env python3
"""RT-E002 harness — added files, published test keys, scope boundaries.

Predictions are locked in experiments/RT-E002/RT-E002.md (committed before this
harness existed and before the v0.1.1 change). This script only observes; it never
edits expectations after seeing results.

Usage (from the repository root):
    PYTHONPATH=projects/robottrust/src python3 experiments/RT-E002/run_experiment.py \
        --arm baseline|treatment [--out PATH]

"Default options" means verify_release() is called WITHOUT a `strict` argument, so
whatever default the code under test has is what gets measured.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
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
from robottrust.verify import Reject, load_trust_root, verify_release  # noqa: E402

SEED = 20261202
RELEASE_ID = "kav-sim-amr-rt-e002"
CREATED = "2026-12-02T00:00:00Z"
# RFC 8032 section 7.1 published test public keys (private halves are public).
# TEST 1-3 cross-checked by deriving from the published secret keys with pyca/cryptography.
RFC8032_TEST_KEYS = {
    "TEST 1": "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
    "TEST 2": "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c",
    "TEST 3": "fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025",
    "TEST 1024": "278117fc144c72340f67d0f2316e8386ceffbf2b2428c9c51fef7c597f1d426e",
    "TEST SHA(abc)": "ec172b93ad5e563bf4932c70e1245034c35467ef2efd4d64ebf819683467e2bf",
}

# Locked predictions, copied from RT-E002.md (do not edit after a run).
PREDICTIONS = {
    "baseline": {"E2-V": "ACCEPT", "E2-1": "ACCEPT", "E2-2": "ACCEPT", "E2-3": "ACCEPT",
                 "E2-4": "ACCEPT", "E2-5": "IDENTICAL", "E2-B1": "ACCEPT", "E2-B2": "ACCEPT"},
    "treatment": {"E2-V": "ACCEPT", "E2-1": "REJECT:UNLISTED_FILE", "E2-2": "REJECT:UNLISTED_FILE",
                  "E2-3": "ACCEPT", "E2-4": "REJECT:TRUST_ROOT_INVALID", "E2-5": "IDENTICAL",
                  "E2-B1": "ACCEPT", "E2-B2": "ACCEPT"},
}
RT_E001_FINGERPRINT = "068f9bd13cebcec17ef231fe51ca75c43eddbf0c70376ea6052fa41b78191513"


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


def trust_root(keys):
    return json.dumps({"schema": "kav.robottrust.trustroot/1", "keys": [
        {"key_id": crypto.key_id(bytes.fromhex(h)), "label": label, "public_key": h}
        for label, h in keys]}, indent=2) + "\n"


def pub_hex(key):
    return crypto.public_key_raw(key.public_key()).hex()


class Release:
    def __init__(self, base: Path):
        self.base, self.root = base, base / "artifacts"
        self.manifest, self.sig, self.tr = base / "manifest.json", base / "manifest.sig", base / "trust-root.json"

    def make(self, fx, seed, key, seq, version, trust_keys):
        self.base.mkdir(parents=True)
        fx.write_fixture(self.root, seed)
        self.sign(key, seq, version)
        self.tr.write_text(trust_root(trust_keys))
        return self

    def sign(self, key, seq, version):
        m = build_manifest(self.root, release_id=RELEASE_ID, release_seq=seq, release_version=version,
                           publisher_key_id=crypto.key_id(key.public_key()), created=CREATED)
        self.manifest.write_bytes(m)
        self.sig.write_bytes(sign_manifest(m, key))

    def copy(self, dest: Path):
        shutil.copytree(self.base, dest, symlinks=True)
        return Release(dest)

    def verify(self, **opts):
        return verify_release(self.tr, self.manifest, self.sig, self.root, **opts)


def outcome(r):
    return "ACCEPT" if r.ok else f"REJECT:{r.reason}"


def random_added_file(rng, root: Path, i: int):
    depth = rng.randint(0, 3)
    parts = [f"d{rng.randrange(10**6):06d}" for _ in range(depth)]
    rel = Path(*parts, f"added_{i:02d}_{rng.randrange(10**6):06d}.{rng.choice(['so', 'py', 'yaml', 'bin', 'launch.py'])}")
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
    rng = random.Random(SEED)
    fx = fixture_module()
    rows = []

    def record(sid, instance, desc, got):
        exp = PREDICTIONS[args.arm][sid]
        rows.append({"id": sid, "instance": instance, "input": desc, "expected": exp,
                     "actual": got, "match": got == exp})

    with tempfile.TemporaryDirectory(prefix="kav-rt-e002-") as t:
        t = Path(t)
        pub, second = crypto.generate_private_key(), crypto.generate_private_key()
        both = [("RT-E002 publisher (throwaway)", pub_hex(pub)), ("RT-E002 second trusted key (throwaway)", pub_hex(second))]
        cur = Release(t / "cur").make(fx, fx.DEFAULT_SEED, pub, 3, "3.0.0", both[:1])

        record("E2-V", 0, "authentic release, unchanged", outcome(cur.verify()))

        for i in range(20):
            r = cur.copy(t / f"e21-{i}")
            rel = random_added_file(rng, r.root, i)
            record("E2-1", i, f"added unlisted file {rel}", outcome(r.verify()))

        for i in range(5):
            r = cur.copy(t / f"e22-{i}")
            desc = add_ros2_package(r.root, f"evil_pkg_{rng.randrange(10**4):04d}")
            record("E2-2", i, f"added ROS 2 package {desc}", outcome(r.verify()))

        for i in range(5):
            r = cur.copy(t / f"e23-{i}")
            rel = random_added_file(rng, r.root, 100 + i)
            record("E2-3", i, f"added {rel}; explicit opt-out strict=False", outcome(r.verify(strict=False)))

        for i, (label, h) in enumerate(RFC8032_TEST_KEYS.items()):
            p = t / f"e24-{i}.json"
            p.write_text(trust_root([(f"RFC 8032 {label}", h)]))
            try:
                load_trust_root(p)
                got = "ACCEPT"
            except Reject as e:
                got = f"REJECT:{getattr(e, 'reason', e.args[0] if e.args else '?')}"
            record("E2-4", i, f"trust root containing RFC 8032 {label} public key", got)

        # E2-5: re-run RT-E001 unchanged and compare its outcome fingerprint
        out = t / "rt-e001.json"
        proc = subprocess.run([sys.executable, str(REPO / "experiments/RT-E001/run_experiment.py"), "--out", str(out)],
                              cwd=REPO, capture_output=True, text=True,
                              env={"PYTHONPATH": str(REPO / "projects/robottrust/src"), "PATH": "/usr/bin:/bin"})
        fp = None
        if out.exists():
            data = json.loads(out.read_text())
            fp = data.get("outcome_fingerprint") or data.get("summary", {}).get("outcome_fingerprint")
        record("E2-5", 0, f"RT-E001 re-run (exit {proc.returncode}); fingerprint {fp}",
               "IDENTICAL" if fp == RT_E001_FINGERPRINT and proc.returncode == 0 else f"DIFFERENT:{fp}")

        for i in range(3):
            r = cur.copy(t / f"eb1-{i}")
            r.tr.write_text(trust_root(both))
            (r.root / "config").mkdir(exist_ok=True)
            (r.root / "config" / "params.yaml").write_bytes(f"max_speed: {9 + i}\n".encode())
            r.sign(second, 3, "3.0.0")  # different content, same release id/seq, other trusted key
            record("E2-B1", i, "second trusted key signs different content as the expected release",
                   outcome(r.verify(expected_release_id=RELEASE_ID, min_release_seq=1)))

        for i in range(3):
            old = Release(t / f"eb2-{i}").make(fx, f"older-{i}", pub, 2, "2.0.0", both[:1])
            record("E2-B2", i, "older authentic release (seq 2) above floor 1 while seq 3 is current",
                   outcome(old.verify(expected_release_id=RELEASE_ID, min_release_seq=1)))

    by = {}
    for r in rows:
        by.setdefault(r["id"], []).append(r["match"])
    summary = {k: f"{sum(v)}/{len(v)}" for k, v in by.items()}
    fingerprint = hashlib.sha256(json.dumps([(r["id"], r["instance"], r["actual"]) for r in rows]).encode()).hexdigest()
    result = {
        "experiment": "RT-E002", "arm": args.arm, "seed": SEED,
        "git": {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))},
        "environment": {"python": platform.python_version(), "platform": platform.platform(),
                        "cryptography": cryptography.__version__, "robottrust": robottrust.__version__},
        "summary_matches": summary, "all_match": all(r["match"] for r in rows),
        "outcome_fingerprint": fingerprint, "rows": rows,
    }
    if args.out:
        Path(args.out).write_text(json.dumps(result, indent=2) + "\n")
    for k, v in summary.items():
        print(f"{k:6} {PREDICTIONS[args.arm][k]:28} matches {v}")
    print(f"arm={args.arm} all_match={result['all_match']} fingerprint={fingerprint[:16]}")
    return 0 if result["all_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
