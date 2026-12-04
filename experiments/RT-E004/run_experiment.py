#!/usr/bin/env python3
"""RT-E004 harness — replay, freeze, mix-and-match: RobotTrust v0.1.2 vs python-tuf.

Predictions are locked in experiments/RT-E004/RT-E004.md (pushed before this file
existed). This script only observes.

    PYTHONPATH=projects/robottrust/src python3 experiments/RT-E004/run_experiment.py --out PATH

Everything runs offline: the TUF client reads a repository held in memory through a
small fetcher, and all keys are throwaway keys created in a temp directory.
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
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

import robottrust  # noqa: E402
import securesystemslib  # noqa: E402
import tuf  # noqa: E402
from robottrust import crypto  # noqa: E402
from robottrust.manifest import build_manifest, sign_manifest  # noqa: E402
from robottrust.verify import verify_release  # noqa: E402
from securesystemslib.signer import CryptoSigner  # noqa: E402
from tuf.api import exceptions as tuf_exc  # noqa: E402
from tuf.api.metadata import MetaFile, Metadata, Root, Snapshot, TargetFile, Targets, Timestamp  # noqa: E402
from tuf.ngclient import Updater  # noqa: E402
from tuf.ngclient.fetcher import FetcherInterface  # noqa: E402

SEED = 20261204
RELEASE_ID = "kav-sim-amr-rt-e004"
CREATED = "2026-12-04T00:00:00Z"
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
FUTURE = NOW + dt.timedelta(days=30)
NAMES: list[str] = []

# Locked predictions, copied from RT-E004.md (do not edit after a run).
PREDICTIONS = {
    "baseline": {"E4-V": "ACCEPT", "E4-1": "ACCEPT", "E4-2": "ACCEPT", "E4-3": "N/A",
                 "E4-4": "REJECT", "E4-5": "REJECT"},
    "treatment": {"E4-V": "ACCEPT", "E4-1": "REJECT", "E4-2": "REJECT", "E4-3": "REJECT",
                  "E4-4": "REJECT", "E4-5": "REJECT"},
}


def git(*args):
    try:
        return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def fixture_module():
    spec = importlib.util.spec_from_file_location("kav_fixture", REPO / "experiments/fixtures/generate_fixture.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ----------------------------------------------------------------- TUF repository
class MemoryFetcher(FetcherInterface):
    """Serves whatever bytes the harness puts in `files` — i.e. whatever the attacker chooses."""

    def __init__(self):
        self.files: dict[str, bytes] = {}

    def _fetch(self, url):
        key = url.split("://", 1)[1]
        if key not in self.files:
            raise tuf_exc.DownloadHTTPError(f"not found: {key}", 404)
        return iter([self.files[key]])


class TufRepo:
    """Four top-level roles, one Ed25519 key each, threshold 1, consistent_snapshot off."""

    def __init__(self):
        self.signers = {r: CryptoSigner.generate_ed25519() for r in ("root", "targets", "snapshot", "timestamp")}
        root = Root(expires=FUTURE, consistent_snapshot=False)
        for role, s in self.signers.items():
            root.add_key(s.public_key, role)
        self.root = Metadata(root)
        self.root.sign(self.signers["root"])
        self.root_bytes = self.root.to_bytes()

    def sign(self, md: Metadata, role: str, signer=None) -> bytes:
        md.signatures.clear()
        md.sign(signer or self.signers[role])
        return md.to_bytes()

    def state(self, version: int, release_dir: Path, ts_expires=FUTURE) -> dict:
        """Authentic metadata for one release, every role at `version`."""
        targets = Targets(version=version, expires=FUTURE)
        for f in sorted(p for p in release_dir.rglob("*") if p.is_file()):
            rel = f.relative_to(release_dir).as_posix()
            targets.targets[rel] = TargetFile.from_file(rel, str(f), ["sha256"])
        snapshot = Snapshot(version=version, expires=FUTURE)
        snapshot.meta["targets.json"] = MetaFile(version=version)
        timestamp = Timestamp(version=version, expires=ts_expires, snapshot_meta=MetaFile(version=version))
        md = {"targets": Metadata(targets), "snapshot": Metadata(snapshot), "timestamp": Metadata(timestamp)}
        return {"md": md, "bytes": {r: self.sign(m, r) for r, m in md.items()}, "dir": release_dir}


def serve(fetcher: MemoryFetcher, tufrepo: TufRepo, meta: dict, target_dir: Path):
    fetcher.files.clear()
    fetcher.files["repo/metadata/1.root.json"] = tufrepo.root_bytes
    for role in ("timestamp", "snapshot", "targets"):
        fetcher.files[f"repo/metadata/{role}.json"] = meta[role]
    for f in target_dir.rglob("*"):
        if f.is_file():
            fetcher.files[f"repo/targets/{f.relative_to(target_dir).as_posix()}"] = f.read_bytes()


def client_update(fetcher, metadata_dir: Path, out_dir: Path, bootstrap: bytes | None, names=None):
    """Refresh and download every target. Returns 'ACCEPT' or 'REJECT:<tuf error class>'."""
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        up = Updater(str(metadata_dir), "mem://repo/metadata/", str(out_dir), "mem://repo/targets/",
                     fetcher=fetcher, bootstrap=bootstrap)
        up.refresh()
        for name in names or NAMES:
            info = up.get_targetinfo(name)
            if info is None:
                return "REJECT:TargetNotInTrustedMetadata"
            up.download_target(info)
        return "ACCEPT"
    except tuf_exc.RepositoryError as e:
        return f"REJECT:{type(e).__name__}"
    except tuf_exc.DownloadError as e:
        return f"REJECT:{type(e).__name__}"


def fresh_client_dir(tmp: Path, name: str, tufrepo: TufRepo) -> Path:
    d = tmp / name
    d.mkdir()
    (d / "root.json").write_bytes(tufrepo.root_bytes)
    return d


# ----------------------------------------------------------------- RobotTrust baseline
def trust_root_json(keys):
    return json.dumps({"schema": "kav.robottrust.trustroot/1", "keys": [
        {"key_id": crypto.key_id(bytes.fromhex(h)), "label": label, "public_key": h} for label, h in keys]}) + "\n"


def rt_release(base: Path, src: Path, key, seq: int, tr_keys) -> dict:
    root = base / "artifacts"
    shutil.copytree(src, root)
    m = build_manifest(root, release_id=RELEASE_ID, release_seq=seq, release_version=f"{seq}.0.0",
                       publisher_key_id=crypto.key_id(key.public_key()), created=CREATED)
    (base / "manifest.json").write_bytes(m)
    (base / "manifest.sig").write_bytes(sign_manifest(m, key))
    (base / "trust-root.json").write_text(trust_root_json(tr_keys))
    return {"tr": base / "trust-root.json", "m": base / "manifest.json", "s": base / "manifest.sig", "root": root}


def rt_verify(r) -> str:
    res = verify_release(r["tr"], r["m"], r["s"], r["root"])
    return "ACCEPT" if res.ok else f"REJECT:{res.reason}"


# ----------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    rng = random.Random(SEED)
    fx = fixture_module()
    rows = []

    def record(arm, sid, inst, desc, got):
        exp = PREDICTIONS[arm][sid]
        ok = got == exp or (exp == "REJECT" and got.startswith("REJECT"))
        rows.append({"arm": arm, "id": sid, "instance": inst, "input": desc, "expected": exp, "actual": got, "match": ok})

    with tempfile.TemporaryDirectory(prefix="kav-rt-e004-") as t:
        t = Path(t)
        rel = {}
        for v in (1, 2, 3):
            rel[v] = t / f"release-r{v}"
            fx.write_fixture(rel[v], f"rt-e004-r{v}")

        global NAMES
        NAMES = names = sorted(p.relative_to(rel[3]).as_posix() for p in rel[3].rglob("*") if p.is_file())

        # ---------------- treatment: python-tuf
        repo = TufRepo()
        st = {v: repo.state(v, rel[v]) for v in (1, 2, 3)}
        fetch = MemoryFetcher()

        serve(fetch, repo, st[3]["bytes"], rel[3])
        record("treatment", "E4-V", 0, "current authentic r3, fresh client",
               client_update(fetch, fresh_client_dir(t, "v", repo), t / "v-out", repo.root_bytes))

        for i in range(5):
            old = rng.choice([1, 2])
            cdir = fresh_client_dir(t, f"e41-{i}", repo)
            serve(fetch, repo, st[3]["bytes"], rel[3])
            first = client_update(fetch, cdir, t / f"e41-{i}-a", repo.root_bytes)
            serve(fetch, repo, st[old]["bytes"], rel[old])           # attacker rolls back
            got = client_update(fetch, cdir, t / f"e41-{i}-b", None) if first == "ACCEPT" else f"INVALID:{first}"
            record("treatment", "E4-1", i, f"client saw r3; attacker serves authentic r{old}", got)

        for i in range(5):
            age = rng.randint(1, 3600 * 24 * 7)
            frozen = repo.state(3, rel[3], ts_expires=NOW - dt.timedelta(seconds=age))
            serve(fetch, repo, frozen["bytes"], rel[3])
            record("treatment", "E4-2", i, f"authentic r3 timestamp expired {age}s ago",
                   client_update(fetch, fresh_client_dir(t, f"e42-{i}", repo), t / f"e42-{i}-o", repo.root_bytes))

        for i in range(5):
            old = rng.choice([1, 2])
            mixed = dict(st[3]["bytes"], targets=st[old]["bytes"]["targets"])
            serve(fetch, repo, mixed, rel[3])
            record("treatment", "E4-3", i, f"r3 timestamp+snapshot with r{old} targets metadata",
                   client_update(fetch, fresh_client_dir(t, f"e43-{i}", repo), t / f"e43-{i}-o", repo.root_bytes))

        for i in range(5):
            victim = rng.choice(names)
            serve(fetch, repo, st[3]["bytes"], rel[3])
            key = f"repo/targets/{victim}"
            b = bytearray(fetch.files[key] or b"\x00")
            b[rng.randrange(len(b))] ^= 0x01
            fetch.files[key] = bytes(b)
            record("treatment", "E4-4", i, f"one byte flipped in {victim}",
                   client_update(fetch, fresh_client_dir(t, f"e44-{i}", repo), t / f"e44-{i}-o", repo.root_bytes))

        attacker = CryptoSigner.generate_ed25519()
        for i, role in enumerate(["timestamp", "snapshot", "targets", "timestamp", "snapshot"]):
            md = copy.deepcopy(st[3]["md"])
            forged = dict(st[3]["bytes"])
            forged[role] = repo.sign(md[role], role, signer=attacker)
            serve(fetch, repo, forged, rel[3])
            record("treatment", "E4-5", i, f"{role} metadata re-signed by an untrusted key",
                   client_update(fetch, fresh_client_dir(t, f"e45-{i}", repo), t / f"e45-{i}-o", repo.root_bytes))

        # ---------------- baseline: RobotTrust v0.1.2
        pub, attacker_rt = crypto.generate_private_key(), crypto.generate_private_key()
        trk = [("RT-E004 publisher (throwaway)", crypto.public_key_raw(pub.public_key()).hex())]
        rt = {v: rt_release(t / f"rt-r{v}", rel[v], pub, v, trk) for v in (1, 2, 3)}
        record("baseline", "E4-V", 0, "current authentic r3", rt_verify(rt[3]))
        rng_b = random.Random(SEED + 1)
        for i in range(5):
            old = rng_b.choice([1, 2])
            record("baseline", "E4-1", i, f"verifier saw r3; attacker serves authentic r{old} (no floor)", rt_verify(rt[old]))
        for i in range(5):
            record("baseline", "E4-2", i, "authentic r3 presented again later (no expiry concept)", rt_verify(rt[3]))
        for i in range(5):
            record("baseline", "E4-3", i, "mix-and-match: single manifest, no separate roles", "N/A")
        for i in range(5):
            r = rt_release(t / f"rt-e44-{i}", rel[3], pub, 3, trk)
            victim = rng_b.choice(names)
            p = r["root"] / victim
            b = bytearray(p.read_bytes() or b"\x00")
            b[rng_b.randrange(len(b))] ^= 0x01
            p.write_bytes(bytes(b))
            record("baseline", "E4-4", i, f"one byte flipped in {victim}", rt_verify(r))
        for i in range(5):
            r = rt_release(t / f"rt-e45-{i}", rel[3], attacker_rt, 3, trk)
            record("baseline", "E4-5", i, "manifest signed by an untrusted key", rt_verify(r))

    for r in rows:  # a treatment rejection must come from python-tuf itself
        if r["arm"] == "treatment" and r["actual"].startswith("REJECT:"):
            r["raised_by_tuf"] = hasattr(tuf_exc, r["actual"].split(":", 1)[1])
            r["match"] = r["match"] and r["raised_by_tuf"]

    summary = {}
    for r in rows:
        k = f'{r["arm"]}/{r["id"]}'
        m, n = summary.get(k, (0, 0))
        summary[k] = (m + r["match"], n + 1)
    fingerprint = hashlib.sha256(json.dumps([(r["arm"], r["id"], r["instance"], r["actual"]) for r in rows]).encode()).hexdigest()
    result = {
        "experiment": "RT-E004", "seed": SEED,
        "git": {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))},
        "environment": {"python": platform.python_version(), "platform": platform.platform(),
                        "tuf": tuf.__version__, "securesystemslib": securesystemslib.__version__,
                        "robottrust": robottrust.__version__},
        "summary_matches": {k: f"{m}/{n}" for k, (m, n) in summary.items()},
        "all_match": all(r["match"] for r in rows), "outcome_fingerprint": fingerprint, "rows": rows,
    }
    if args.out:
        Path(args.out).write_text(json.dumps(result, indent=2) + "\n")
    for k, (m, n) in summary.items():
        print(f"{k:22} {m}/{n}")
    print(f"all_match={result['all_match']} dirty={result['git']['dirty']} fingerprint={fingerprint[:16]}")
    return 0 if result["all_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
