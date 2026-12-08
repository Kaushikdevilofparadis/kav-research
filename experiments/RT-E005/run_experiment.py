#!/usr/bin/env python3
"""RT-E005 harness — replay of robot identity proofs.

Predictions are locked in experiments/RT-E005/RT-E005.md (pushed before this file).

    PYTHONPATH=projects/robottrust/src python3 experiments/RT-E005/run_experiment.py \
        --arm baseline|treatment [--out PATH]

The baseline arm uses only the v0.1.2 identity-statement API. The treatment arm uses
the v0.1.3 challenge-response API (robottrust.challenge), which does not exist at the
baseline commit; it is imported only when that arm runs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import random
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "projects" / "robottrust" / "src"))

import robottrust  # noqa: E402
from robottrust import crypto  # noqa: E402
from robottrust.identity import build_statement, sign_statement, verify_statement  # noqa: E402
from robottrust.manifest import build_manifest, sign_manifest  # noqa: E402

SEED = 20261208
ISSUED = "2026-12-08T00:00:00Z"

# Locked predictions, copied from RT-E005.md (do not edit after a run).
PREDICTIONS = {
    "baseline": {"E5-V": "ACCEPT", "E5-1": "ACCEPT", "E5-2": "ACCEPT", "E5-3": "ACCEPT",
                 "E5-4": "ACCEPT", "E5-5": "REJECT:MACHINE_MISMATCH", "E5-6": "N/A"},
    "treatment": {"E5-V": "ACCEPT", "E5-1": "REJECT:CHALLENGE_REUSED", "E5-2": "REJECT:NONCE_MISMATCH",
                  "E5-3": "REJECT:CHALLENGE_EXPIRED", "E5-4": "REJECT:VERIFIER_MISMATCH",
                  "E5-5": "REJECT:MACHINE_MISMATCH",
                  "E5-6": ("REJECT:SIGNATURE_INVALID", "REJECT:RESPONSE_MALFORMED")},
}


def git(*args):
    try:
        return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def trust_root(path: Path, robots: dict) -> Path:
    path.write_text(json.dumps({"schema": "kav.robottrust.trustroot/1", "keys": [
        {"key_id": crypto.key_id(k.public_key()), "label": name,
         "public_key": crypto.public_key_raw(k.public_key()).hex()} for name, k in robots.items()]}) + "\n")
    return path


def outcome(res) -> str:
    return "ACCEPT" if res.ok else f"REJECT:{res.reason}"


class Clock:
    def __init__(self, t: int):
        self.t = t

    def __call__(self) -> int:
        return self.t


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=["baseline", "treatment"])
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    rng = random.Random(SEED)
    rows = []

    def record(sid, inst, desc, got):
        exp = PREDICTIONS[args.arm][sid]
        match = got in exp if isinstance(exp, tuple) else got == exp
        rows.append({"id": sid, "instance": inst, "input": desc, "expected": exp if isinstance(exp, str) else list(exp),
                     "actual": got, "match": match, "rejected": got.startswith("REJECT")})

    robots = {"robot-001": crypto.generate_private_key(), "robot-002": crypto.generate_private_key()}

    with tempfile.TemporaryDirectory(prefix="kav-rt-e005-") as t:
        t = Path(t)
        tr = trust_root(t / "trust-root.json", robots)

        if args.arm == "baseline":
            def statement(name, tag):
                s = build_statement(name, robots[name], ISSUED)
                (t / f"{tag}.json").write_bytes(s)
                (t / f"{tag}.sig").write_bytes(sign_statement(s, robots[name]))
                return t / f"{tag}.json", t / f"{tag}.sig"

            st, sg = statement("robot-001", "fresh")
            record("E5-V", 0, "fresh identity statement from robot-001",
                   outcome(verify_statement(tr, st, sg, expected_machine_id="robot-001")))
            rec_st, rec_sg = statement("robot-001", "recorded")   # attacker records this once
            labels = {"E5-1": "replayed a second time", "E5-2": "replayed against a new session",
                      "E5-3": "replayed long after it was made", "E5-4": "replayed to another verifier"}
            for sid, what in labels.items():
                for i in range(10):
                    record(sid, i, f"recorded robot-001 statement {what}",
                           outcome(verify_statement(tr, rec_st, rec_sg, expected_machine_id="robot-001")))
            for i in range(10):
                s2, g2 = statement("robot-002", f"r2-{i}")
                record("E5-5", i, "robot-002 statement where robot-001 is expected",
                       outcome(verify_statement(tr, s2, g2, expected_machine_id="robot-001")))
            for i in range(10):
                record("E5-6", i, "cross-protocol: no response concept in v0.1.2", "N/A")

        else:
            from robottrust.challenge import Verifier, respond  # v0.1.3 only

            base = 1_800_000_000
            clock = Clock(base)
            va = Verifier("verifier-a", tr, ttl=60, clock=clock)
            vb = Verifier("verifier-b", tr, ttl=60, clock=clock)

            ch = va.issue("robot-001")
            r, s = respond(ch, robots["robot-001"])
            record("E5-V", 0, "robot-001 answers verifier-a's live challenge", outcome(va.verify(ch, r, s)))

            for i in range(10):
                ch = va.issue("robot-001")
                r, s = respond(ch, robots["robot-001"])
                first = outcome(va.verify(ch, r, s))
                got = outcome(va.verify(ch, r, s)) if first == "ACCEPT" else f"INVALID:{first}"
                record("E5-1", i, "accepted response presented a second time", got)

            for i in range(10):
                old = va.issue("robot-001")
                r_old, s_old = respond(old, robots["robot-001"])
                if rng.random() < 0.5:
                    va.verify(old, r_old, s_old)          # sometimes the old one was used, sometimes not
                new = va.issue("robot-001")
                record("E5-2", i, "response recorded for an earlier challenge, presented on a new one",
                       outcome(va.verify(new, r_old, s_old)))

            for i in range(10):
                ch = va.issue("robot-001")
                r, s = respond(ch, robots["robot-001"])
                late = rng.randint(61, 86400)
                clock.t += late
                record("E5-3", i, f"correct response presented {late}s after issue (ttl 60s)",
                       outcome(va.verify(ch, r, s)))

            for i in range(10):
                ch_b = vb.issue("robot-001")
                r, s = respond(ch_b, robots["robot-001"])
                ch_a = va.issue("robot-001")
                record("E5-4", i, "response to verifier-b's challenge presented to verifier-a",
                       outcome(va.verify(ch_a, r, s)))

            for i in range(10):
                ch = va.issue("robot-001")
                if i % 2 == 0:
                    r, s = respond(ch, robots["robot-002"], claim="robot-002")  # honest about being robot-002
                    desc = "robot-002 answers (as robot-002) a challenge for robot-001"
                else:
                    r, s = respond(ch, robots["robot-002"], claim="robot-001")  # lies about its name
                    desc = "robot-002 answers claiming to be robot-001"
                record("E5-5", i, desc, outcome(va.verify(ch, r, s)))

            for i in range(10):
                ch = va.issue("robot-001")
                if i < 5:
                    st = build_statement("robot-001", robots["robot-001"], ISSUED)
                    record("E5-6", i, "valid Day-3 identity statement presented as a response",
                           outcome(va.verify(ch, st, sign_statement(st, robots["robot-001"]))))
                else:
                    rel = t / f"rel-{i}"
                    rel.mkdir()
                    (rel / "f.bin").write_bytes(rng.randbytes(64))
                    m = build_manifest(rel, release_id="kav-rt-e005", release_seq=1, release_version="1.0.0",
                                       publisher_key_id=crypto.key_id(robots["robot-001"].public_key()),
                                       created=ISSUED)
                    record("E5-6", i, "valid release-manifest signature by robot-001's key presented as a response",
                           outcome(va.verify(ch, m, sign_manifest(m, robots["robot-001"]))))

    by = {}
    for r in rows:
        by.setdefault(r["id"], []).append(r["match"])
    fingerprint = hashlib.sha256(json.dumps([(r["id"], r["instance"], r["actual"]) for r in rows]).encode()).hexdigest()
    result = {
        "experiment": "RT-E005", "arm": args.arm, "seed": SEED,
        "git": {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))},
        "environment": {"python": platform.python_version(), "platform": platform.platform(),
                        "robottrust": robottrust.__version__},
        "summary_matches": {k: f"{sum(v)}/{len(v)}" for k, v in by.items()},
        "attack_rows_rejected": sum(r["rejected"] for r in rows if r["id"] not in ("E5-V",)),
        "all_match": all(r["match"] for r in rows), "outcome_fingerprint": fingerprint, "rows": rows,
    }
    if args.out:
        Path(args.out).write_text(json.dumps(result, indent=2) + "\n")
    for k, v in by.items():
        print(f"{k:5} matches {sum(v)}/{len(v)}")
    print(f"arm={args.arm} all_match={result['all_match']} dirty={result['git']['dirty']} fingerprint={fingerprint[:16]}")
    return 0 if result["all_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
