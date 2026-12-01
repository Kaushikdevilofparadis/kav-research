#!/usr/bin/env python3
"""RT-E001 harness: tests RT-H001 (authenticated release manifests detect
unauthorized artifact modification) on the deterministic simulated ROS 2 fixture.

One command, from the repository root:

    PYTHONPATH=projects/robottrust/src python3 experiments/RT-E001/run_experiment.py

(The script also adds projects/robottrust/src to sys.path itself, so the
PYTHONPATH prefix is optional.) Options:

    --out PATH      where to write the results JSON (default experiments/RT-E001/results.json)
    --repeats N     timed verifier calls per scenario (default 5; the median is reported)

What it does, in order:
  1. Regenerates the fixture (experiments/fixtures/generate_fixture.py) into a
     temp dir and checks its fixture_digest against the README value.
  2. Generates throwaway Ed25519 keys (publisher + attacker) into a temp dir.
     No key is ever written inside the repository; temp dirs are deleted at exit.
  3. Builds and signs the authentic manifest with the robottrust library.
  4. Runs every scenario on a fresh copy of the release, applies the scenario's
     mutation, calls robottrust.verify.verify_release, and records the result.

Expected results are the LOCKED prediction of research/hypotheses/RT-H001.md
(test 1 accept, tests 2-9 reject, test 10 accept). They are hard-coded in
SCENARIOS below, before execution, and must never be edited after seeing
results. RT-H001 predicted only accept/reject; the expected reason code is
recorded separately (expected_code_from_spec) from manifest-spec.md section 7
and is NOT part of pass/fail.

Standard library + robottrust (which needs pyca/cryptography). No new deps.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "projects" / "robottrust" / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import robottrust  # noqa: E402
from robottrust import crypto  # noqa: E402
from robottrust.canonical import SIGNING_PREFIX, canonical_bytes  # noqa: E402
from robottrust.manifest import (build_manifest, sign_manifest,  # noqa: E402
                                 signature_file_bytes)
from robottrust.verify import verify_release  # noqa: E402

EXPERIMENT = "RT-E001"
HYPOTHESIS = "RT-H001"
FIXTURE_SCRIPT = REPO / "experiments" / "fixtures" / "generate_fixture.py"
EXPECTED_FIXTURE_DIGEST = "c8a352518653152c8095aa730a574f901e131a04ed4c3f17117828c831d84c80"
OLD_RELEASE_SEED = "kav-rt-e001-fixture-v0.0.9"

RELEASE_ID = "kav-demo-robot"
RELEASE_SEQ = 2
RELEASE_VERSION = "0.1.0"
CREATED = "2026-12-01T00:00:00Z"          # fixed, so manifest bytes depend only on content + key
OLD_SEQ, OLD_VERSION, OLD_CREATED = 1, "0.0.9", "2026-11-01T00:00:00Z"

BASE_NODE = "install/kav_demo_base/lib/kav_demo_base/base_controller_node"
ROBOT_PARAMS = "install/kav_demo_bringup/share/kav_demo_bringup/config/robot_params.yaml"
FIRMWARE = "firmware/motor_controller_fw-0.1.0.bin"

MANIFEST_NAME = "robottrust-manifest.json"
SIG_NAME = "robottrust-manifest.json.sig"
TRUST_ROOT_NAME = "trust-root.json"

# ---------------------------------------------------------------------------
# LOCKED EXPECTATIONS -- written before execution. Do not edit after results.
#   expected: from RT-H001 "Prediction (recorded before experiment)".
#   expected_code_from_spec: manifest-spec.md section 7 ordering; informational.
#   locked: True if the row is covered by RT-H001's locked prediction.
# ---------------------------------------------------------------------------
SCENARIOS = [
    {"id": "1", "test": "Original artifacts + authentic manifest",
     "expected": "ACCEPT", "expected_code_from_spec": "OK", "locked": True},
    {"id": "2", "test": "Modified artifact",
     "expected": "REJECT", "expected_code_from_spec": "ARTIFACT_DIGEST_MISMATCH", "locked": True},
    {"id": "3", "test": "Modified manifest (original signature kept)",
     "expected": "REJECT", "expected_code_from_spec": "SIGNATURE_INVALID", "locked": True},
    {"id": "4", "test": "Modified artifact + recalculated (unsigned) hash in manifest",
     "expected": "REJECT", "expected_code_from_spec": "SIGNATURE_INVALID", "locked": True},
    {"id": "5", "test": "Manifest signed with an untrusted key",
     "expected": "REJECT", "expected_code_from_spec": "KEY_UNTRUSTED", "locked": True},
    {"id": "6", "test": "Missing artifact",
     "expected": "REJECT", "expected_code_from_spec": "ARTIFACT_MISSING", "locked": True},
    {"id": "7", "test": "Invalid signature",
     "expected": "REJECT", "expected_code_from_spec": "SIGNATURE_INVALID", "locked": True},
    {"id": "8a", "test": "Malformed manifest (attacker-supplied, original signature kept)",
     "expected": "REJECT", "expected_code_from_spec": "SIGNATURE_INVALID", "locked": True},
    {"id": "8b", "test": "Malformed manifest signed by the trusted key (reaches the parser)",
     "expected": "REJECT", "expected_code_from_spec": "MANIFEST_MALFORMED", "locked": True},
    {"id": "9", "test": "Missing trusted public key / trust root",
     "expected": "REJECT", "expected_code_from_spec": "TRUST_ROOT_MISSING", "locked": True},
    {"id": "10", "test": "Replay of an older authentic release (no rollback policy)",
     "expected": "ACCEPT", "expected_code_from_spec": "OK", "locked": True},
    {"id": "10b", "test": "Replay of an older authentic release with min_release_seq=2 "
                          "(EXTENSION, not part of the locked prediction)",
     "expected": "REJECT", "expected_code_from_spec": "ROLLBACK_DETECTED", "locked": False},
]
PREDICTION_DIGEST = hashlib.sha256(json.dumps(
    [(s["id"], s["expected"], s["expected_code_from_spec"], s["locked"]) for s in SCENARIOS],
    separators=(",", ":")).encode()).hexdigest()


# ---------------------------------------------------------------- environment

def _git(*args: str) -> str | None:
    try:
        return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True,
                              text=True, check=True, timeout=30).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def source_digest() -> dict:
    """SHA-256 of the code under test. Needed because the library may be
    uncommitted, in which case the git commit alone does not identify it."""
    files = sorted(p for p in SRC.joinpath("robottrust").glob("*.py"))
    files += [Path(__file__).resolve(), FIXTURE_SCRIPT]
    per_file = {str(p.relative_to(REPO)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in files}
    agg = hashlib.sha256("".join(f"{k}\0{v}\n" for k, v in sorted(per_file.items()))
                         .encode()).hexdigest()
    return {"aggregate_sha256": agg, "files": per_file}


def environment() -> dict:
    import cryptography
    try:
        from cryptography.hazmat.backends.openssl.backend import backend
        openssl = backend.openssl_version_text()
    except Exception:  # pragma: no cover - informational only
        openssl = None
    cpu = platform.processor() or None
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    porcelain = _git("status", "--porcelain")
    return {
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu": cpu,
        "cpu_count": os.cpu_count(),
        "cryptography": cryptography.__version__,
        "openssl": openssl,
        "software_version": f"robottrust {robottrust.__version__}",
        "git_commit": _git("rev-parse", "HEAD"),
        "git_dirty": None if porcelain is None else bool(porcelain),
        "code_under_test": source_digest(),
    }


# ---------------------------------------------------------------- fixture and keys

def load_fixture_module():
    spec = importlib.util.spec_from_file_location("kav_fixture_gen", FIXTURE_SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fixture_digest(listing) -> str:
    agg = hashlib.sha256()
    for rel, size, mode, digest in listing:
        agg.update(f"{rel}\x00{size}\x00{mode:04o}\x00{digest}\n".encode())
    return agg.hexdigest()


def trust_root_json(pub, label: str) -> str:
    return json.dumps({"schema": "kav.robottrust.trustroot/1", "keys": [{
        "key_id": crypto.key_id(pub), "label": label,
        "public_key": crypto.public_key_raw(pub).hex()}]}, indent=2) + "\n"


def raw_signature_file(key, manifest_bytes: bytes) -> bytes:
    """Sign arbitrary bytes WITHOUT sign_manifest's safety checks. Models a trusted
    publisher who signed a malformed manifest (scenario 8b only)."""
    sig = crypto.sign(key, SIGNING_PREFIX + manifest_bytes)
    return signature_file_bytes(crypto.key_id(key.public_key()), sig)


class Release:
    """A release directory: artifacts/, manifest, signature, trust root."""

    def __init__(self, base: Path):
        self.base = base
        self.root = base / "artifacts"
        self.manifest = base / MANIFEST_NAME
        self.sig = base / SIG_NAME
        self.trust_root = base / TRUST_ROOT_NAME

    def copy_to(self, dest: Path) -> "Release":
        shutil.copytree(self.base, dest, symlinks=True)
        return Release(dest)

    def verify(self, **opts):
        return verify_release(self.trust_root, self.manifest, self.sig, self.root, **opts)


# ---------------------------------------------------------------- scenario mutations
# Each returns (input_description, verify_options). They run on a fresh copy.

def s1(r, ctx):
    return ("Unmodified 25-file fixture, authentic manifest and signature, trust root "
            "holding the publisher key.", {})


def s2(r, ctx):
    p = r.root / BASE_NODE
    data = bytearray(p.read_bytes())
    data[1000] ^= 0x01
    p.write_bytes(bytes(data))
    return (f"Flipped bit 0 of byte 1000 in {BASE_NODE} (simulated C++ controller "
            "binary). Size unchanged. Manifest and signature untouched.", {})


def s3(r, ctx):
    v = json.loads(r.manifest.read_bytes())
    v["release_seq"] = 99
    r.manifest.write_bytes(canonical_bytes(v))
    return ("Manifest edited (release_seq 2 -> 99) and re-serialized canonically; "
            "original signature file kept. Artifacts untouched.", {})


def s4(r, ctx):
    p = r.root / ROBOT_PARAMS
    before = p.read_bytes()
    after = before.replace(b"max_linear_velocity: 0.8 ", b"max_linear_velocity: 9.9 ")
    assert after != before and len(after) == len(before)
    p.write_bytes(after)
    forged = build_manifest(r.root, release_id=RELEASE_ID, release_seq=RELEASE_SEQ,
                            release_version=RELEASE_VERSION,
                            publisher_key_id=ctx["publisher_kid"], created=CREATED)
    r.manifest.write_bytes(forged)
    return (f"Raised max_linear_velocity 0.8 -> 9.9 in {ROBOT_PARAMS} (same length), then "
            "rebuilt the manifest with the recomputed SHA-256 and the trusted publisher_key_id. "
            "Original signature kept (attacker has no private key).", {})


def s5(r, ctx):
    attacker = ctx["attacker_key"]
    akid = crypto.key_id(attacker.public_key())
    p = r.root / ROBOT_PARAMS
    p.write_bytes(p.read_bytes().replace(b"max_linear_velocity: 0.8 ",
                                         b"max_linear_velocity: 9.9 "))
    forged = build_manifest(r.root, release_id=RELEASE_ID, release_seq=RELEASE_SEQ + 1,
                            release_version="0.1.1", publisher_key_id=akid, created=CREATED)
    r.manifest.write_bytes(forged)
    r.sig.write_bytes(sign_manifest(forged, attacker))
    return (f"Same config tamper as test 4, but the attacker builds a well-formed manifest "
            "naming their own key and signs it with a freshly generated attacker Ed25519 key "
            "that is not in the trust root.", {})


def s6(r, ctx):
    (r.root / FIRMWARE).unlink()
    return (f"Deleted {FIRMWARE} (simulated MCU firmware). Manifest and signature untouched.", {})


def s7(r, ctx):
    line = bytearray(r.sig.read_bytes())
    i = 150  # inside the 128-hex-char signature field (offset 137..264)
    line[i] = ord("a") if line[i] != ord("a") else ord("b")
    r.sig.write_bytes(bytes(line))
    return ("Changed one hex character (offset 150) of the Ed25519 signature value in the "
            "detached signature file; the file still matches the section 6.1 format. "
            "Manifest and artifacts untouched.", {})


def s8a(r, ctx):
    r.manifest.write_bytes(r.manifest.read_bytes()[:-1])
    return ("Manifest truncated by one byte (invalid JSON); original signature kept. "
            "Models an attacker-supplied malformed manifest.", {})


def s8b(r, ctx):
    bad = r.manifest.read_bytes()[:-1]
    r.manifest.write_bytes(bad)
    r.sig.write_bytes(raw_signature_file(ctx["publisher_key"], bad))
    return ("Manifest truncated by one byte (invalid JSON) and signed by the TRUSTED key "
            "with the signer's safety checks bypassed. Models a publisher-side error and "
            "exercises the strict parser (V6), which sits behind the signature check.", {})


def s9(r, ctx):
    r.trust_root.unlink()
    return ("Trust-root file deleted: the verifier has no trusted public key. "
            "Manifest, signature and artifacts untouched.", {})


def _replay(r, ctx):
    shutil.rmtree(r.root)
    shutil.copytree(ctx["old_release"].root, r.root, symlinks=True)
    shutil.copyfile(ctx["old_release"].manifest, r.manifest)
    shutil.copyfile(ctx["old_release"].sig, r.sig)


def s10(r, ctx):
    _replay(r, ctx)
    return (f"Current release is seq {RELEASE_SEQ} ({RELEASE_VERSION}). Attacker delivers the "
            f"older authentic release in full: fixture regenerated with seed "
            f"'{OLD_RELEASE_SEED}', release_seq {OLD_SEQ}, release_version {OLD_VERSION}, "
            "signed earlier by the same trusted key. No rollback policy supplied.", {})


def s10b(r, ctx):
    _replay(r, ctx)
    opts = {"expected_release_id": RELEASE_ID, "min_release_seq": RELEASE_SEQ}
    return ("Same replayed older release as test 10, verified with a rollback floor "
            f"(expected_release_id={RELEASE_ID!r}, min_release_seq={RELEASE_SEQ}).", opts)


MUTATIONS = {"1": s1, "2": s2, "3": s3, "4": s4, "5": s5, "6": s6, "7": s7,
             "8a": s8a, "8b": s8b, "9": s9, "10": s10, "10b": s10b}


# ---------------------------------------------------------------- main

def operation_string(opts: dict) -> str:
    args = ["trust-root.json", "robottrust-manifest.json", "robottrust-manifest.json.sig",
            "artifacts/"]
    kw = ", ".join(f"{k}={v!r}" for k, v in {"strict": False, **opts}.items())
    return f"robottrust.verify.verify_release({', '.join(args)}, {kw})"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run RT-E001 (tests RT-H001).")
    ap.add_argument("--out", default=str(REPO / "experiments" / "RT-E001" / "results.json"))
    ap.add_argument("--repeats", type=int, default=5)
    args = ap.parse_args(argv)
    if args.repeats < 1:
        ap.error("--repeats must be >= 1")

    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    env = environment()
    fixmod = load_fixture_module()
    command = ("PYTHONPATH=projects/robottrust/src python3 experiments/RT-E001/run_experiment.py"
               + ("" if args.repeats == 5 else f" --repeats {args.repeats}"))

    with tempfile.TemporaryDirectory(prefix="kav-rt-e001-") as tmp_s:
        tmp = Path(tmp_s)
        keys_dir = tmp / "keys"
        keys_dir.mkdir(mode=0o700)

        # 1. fixture
        cur = Release(tmp / "pristine")
        cur.base.mkdir()
        listing = fixmod.write_fixture(cur.root, fixmod.DEFAULT_SEED)
        fx_digest = fixture_digest(listing)
        if fx_digest != EXPECTED_FIXTURE_DIGEST:
            print(f"ERROR: fixture digest {fx_digest} != expected {EXPECTED_FIXTURE_DIGEST}",
                  file=sys.stderr)
            return 3

        # 2. throwaway keys (temp dir only; never inside the repository)
        crypto.write_private_key(crypto.generate_private_key(), keys_dir / "publisher.pem")
        crypto.write_private_key(crypto.generate_private_key(), keys_dir / "attacker.pem")
        pub_key = crypto.load_private_key(keys_dir / "publisher.pem")
        att_key = crypto.load_private_key(keys_dir / "attacker.pem")
        pub_kid = crypto.key_id(pub_key.public_key())

        # 3. authentic manifest + signature + trust root
        man = build_manifest(cur.root, release_id=RELEASE_ID, release_seq=RELEASE_SEQ,
                             release_version=RELEASE_VERSION, publisher_key_id=pub_kid,
                             created=CREATED)
        cur.manifest.write_bytes(man)
        cur.sig.write_bytes(sign_manifest(man, pub_key))
        cur.trust_root.write_text(trust_root_json(pub_key.public_key(),
                                                  "RT-E001 throwaway publisher key"))

        # older authentic release for test 10 (same trusted key, lower seq)
        old = Release(tmp / "old-release")
        old.base.mkdir()
        old_listing = fixmod.write_fixture(old.root, OLD_RELEASE_SEED)
        old_man = build_manifest(old.root, release_id=RELEASE_ID, release_seq=OLD_SEQ,
                                 release_version=OLD_VERSION, publisher_key_id=pub_kid,
                                 created=OLD_CREATED)
        old.manifest.write_bytes(old_man)
        old.sig.write_bytes(sign_manifest(old_man, pub_key))

        ctx = {"publisher_key": pub_key, "publisher_kid": pub_kid, "attacker_key": att_key,
               "old_release": old}

        # 4. scenarios
        rows = []
        for sc in SCENARIOS:
            r = cur.copy_to(tmp / f"scenario-{sc['id']}")
            input_desc, opts = MUTATIONS[sc["id"]](r, ctx)
            samples, results = [], []
            for _ in range(args.repeats):
                t0 = time.perf_counter()
                res = r.verify(**opts)
                samples.append((time.perf_counter() - t0) * 1000.0)
                results.append(res)
            first = results[0]
            stable = all((x.ok, x.reason) == (first.ok, first.reason) for x in results)
            actual = "ACCEPT" if first.ok else "REJECT"
            rows.append({
                "experiment": EXPERIMENT,
                "hypothesis": HYPOTHESIS,
                "scenario": sc["id"],
                "test": sc["test"],
                "covered_by_locked_prediction": sc["locked"],
                "input": input_desc,
                "operation": operation_string(opts),
                "command": command,
                "expected": sc["expected"],
                "expected_code_from_spec": sc["expected_code_from_spec"],
                "actual": actual,
                "actual_reason_code": first.reason,
                "pass": actual == sc["expected"],
                "code_matches_spec": first.reason == sc["expected_code_from_spec"],
                "stable_across_repeats": stable,
                "time_ms": {
                    "median": round(statistics.median(samples), 3),
                    "min": round(min(samples), 3),
                    "max": round(max(samples), 3),
                    "samples": [round(s, 3) for s in samples],
                    "method": f"time.perf_counter around verify_release, {args.repeats} "
                              "sequential calls on the same mutated tree, median reported; "
                              "includes reading and hashing ~1.6 MB from the OS page cache",
                },
                "evidence": first.to_json_dict(),
                "limitations": "Simulated fixture on a single machine; library-level call "
                               "(no CLI); says nothing about runtime state, hardware "
                               "attestation, key compromise or safe behaviour.",
            })

        outcome_lines = "".join(f"{x['scenario']}\0{x['actual']}\0{x['actual_reason_code']}\n"
                                for x in rows)
        locked = [x for x in rows if x["covered_by_locked_prediction"]]
        falsifying = [x["scenario"] for x in locked
                      if x["scenario"] not in ("1", "10") and x["actual"] == "ACCEPT"]
        out = {
            "experiment": EXPERIMENT,
            "hypothesis": HYPOTHESIS,
            "started_utc": started,
            "command": command,
            "environment": env,
            "timing_caveat": "Single machine, single process, warm page cache, shared cloud "
                             "VM. Timings are descriptive only and support no performance claim.",
            "fixture": {"generator": "experiments/fixtures/generate_fixture.py",
                        "seed": fixmod.DEFAULT_SEED, "files": len(listing),
                        "total_bytes": sum(x[1] for x in listing),
                        "fixture_digest": fx_digest,
                        "fixture_digest_matches_readme": fx_digest == EXPECTED_FIXTURE_DIGEST,
                        "old_release_seed": OLD_RELEASE_SEED,
                        "old_release_fixture_digest": fixture_digest(old_listing)},
            "keys": {"note": "Fresh Ed25519 keys generated per execution in a temp dir and "
                             "deleted at exit. Only public key_ids are recorded.",
                     "publisher_key_id": pub_kid,
                     "attacker_key_id": crypto.key_id(att_key.public_key())},
            "authentic_manifest": {"bytes": len(man),
                                   "sha256": hashlib.sha256(man).hexdigest(),
                                   "artifacts": len(json.loads(man)["artifacts"])},
            "prediction": {"source": "research/hypotheses/RT-H001.md (locked, founder-signed "
                                     "2026-12-01)",
                           "text": "Tests 1 accept; tests 2-9 reject; test 10 accepts.",
                           "prediction_digest": PREDICTION_DIGEST},
            "summary": {
                "scenarios_run": len(rows),
                "locked_rows_passed": sum(x["pass"] for x in locked),
                "locked_rows_total": len(locked),
                "all_rows_passed": all(x["pass"] for x in rows),
                "reason_codes_matching_spec": sum(x["code_matches_spec"] for x in rows),
                "falsifying_scenarios": falsifying,
                "outcome_fingerprint": hashlib.sha256(outcome_lines.encode()).hexdigest(),
            },
            "results": rows,
        }

    Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
    for x in rows:
        print(f"{x['scenario']:>3}  {x['test'][:60]:<60}  exp={x['expected']:<6} "
              f"act={x['actual']:<6} {x['actual_reason_code']:<24} "
              f"{'PASS' if x['pass'] else 'FAIL'}  {x['time_ms']['median']:.2f} ms")
    s = out["summary"]
    print(f"locked rows passed: {s['locked_rows_passed']}/{s['locked_rows_total']}; "
          f"falsifying: {s['falsifying_scenarios'] or 'none'}; "
          f"outcome_fingerprint: {s['outcome_fingerprint']}")
    print(f"wrote {args.out}")
    return 0 if s["all_rows_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
