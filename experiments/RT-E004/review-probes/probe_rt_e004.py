#!/usr/bin/env python3
"""EV-006 review probes for RT-E004 -- EXPLORATORY, NOT PRE-REGISTERED.

Written by Agent 13 (Scientific Reviewer) on 2026-12-04 after reading the RT-E004
results. Expectations below are the reviewer's, written before running, but they
were not committed beforehand, so nothing here counts as a confirmatory test.

Reuses the RT-E004 harness's TUF repository / fetcher / client code unchanged.

    PYTHONPATH=projects/robottrust/src python3 experiments/RT-E004/review-probes/probe_rt_e004.py

P1 freeze, stateful client: the client accepts an honest, short-lived timestamp
   while it is valid; the repository then stops updating and the attacker keeps
   serving the same bytes.
   P1a  before expiry  -> expect ACCEPT (freeze is undetectable inside the window)
   P1b  after expiry   -> expect REJECT ExpiredMetadataError
P2 targets-only rollback with fresh timestamp + snapshot (models a misbehaving
   repository or compromised online snapshot/timestamp keys; targets key intact):
   timestamp v4 -> snapshot v4 -> pins targets v2 (authentic r2 targets).
   P2a  client previously trusted r3   -> expect REJECT BadVersionNumberError
   P2b  fresh client, no prior state   -> expect ACCEPT (TUF cannot detect this)
P3 precondition (b) of RT-H002 for E4-3 / E4-5: same attacks against a client that
   previously accepted r2 (the harness used fresh clients).
   P3a  mix-and-match (r3 ts+snapshot, r2 targets)  -> expect REJECT
   P3b  snapshot re-signed by untrusted key         -> expect REJECT
P4 harness guard: a 404 produced by the harness's own fetcher (targets.json
   missing) -> shows whether `hasattr(tuf_exc, name)` would count it as a
   "python-tuf rejection".
"""

from __future__ import annotations

import copy
import datetime as dt
import importlib.util
import json
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3] if "review-probes" in str(Path(__file__)) else Path.cwd()
spec = importlib.util.spec_from_file_location("rte004", REPO / "experiments/RT-E004/run_experiment.py")
H = importlib.util.module_from_spec(spec)
spec.loader.exec_module(H)

from securesystemslib.signer import CryptoSigner  # noqa: E402
from tuf.api import exceptions as tuf_exc  # noqa: E402
from tuf.api.metadata import MetaFile, Metadata, Snapshot, Timestamp  # noqa: E402

results = []


def rec(pid, desc, expected, got):
    ok = got == expected or (expected == "REJECT" and got.startswith("REJECT"))
    results.append({"probe": pid, "input": desc, "reviewer_expected": expected, "actual": got, "as_expected": ok})
    print(f"{pid:4} {got:40} expected {expected:8} {'ok' if ok else 'SURPRISE'}  {desc}")


def main():
    fx = H.fixture_module()
    with tempfile.TemporaryDirectory(prefix="kav-ev006-") as t:
        t = Path(t)
        rel = {}
        for v in (1, 2, 3):
            rel[v] = t / f"release-r{v}"
            fx.write_fixture(rel[v], f"rt-e004-r{v}")
        names = sorted(p.relative_to(rel[3]).as_posix() for p in rel[3].rglob("*") if p.is_file())
        repo = H.TufRepo()
        fetch = H.MemoryFetcher()

        def upd(cdir, out, bootstrap, nm=names):
            return H.client_update(fetch, cdir, t / out, bootstrap, nm)

        # ---------------- P1 stateful freeze
        short = repo.state(3, rel[3], ts_expires=dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
                           + dt.timedelta(seconds=4))
        cdir = H.fresh_client_dir(t, "p1", repo)
        H.serve(fetch, repo, short["bytes"], rel[3])
        first = upd(cdir, "p1-0", repo.root_bytes)
        rec("P1", "initial refresh with honest short-lived timestamp", "ACCEPT", first)
        rec("P1a", "same timestamp bytes replayed, still inside expiry window", "ACCEPT", upd(cdir, "p1-a", None))
        time.sleep(6)
        rec("P1b", "same (previously valid) timestamp replayed after expiry; client holds it", "REJECT",
            upd(cdir, "p1-b", None))
        cdir2 = H.fresh_client_dir(t, "p1c", repo)
        rec("P1c", "same expired timestamp to a fresh client (= harness E4-2 situation)", "REJECT",
            upd(cdir2, "p1-c", repo.root_bytes))

        # ---------------- P2 targets-only rollback with fresh ts + snapshot
        st = {v: repo.state(v, rel[v]) for v in (2, 3)}
        snap = Snapshot(version=4, expires=H.FUTURE)
        snap.meta["targets.json"] = MetaFile(version=2)
        ts = Timestamp(version=4, expires=H.FUTURE, snapshot_meta=MetaFile(version=4))
        rolled = {"timestamp": repo.sign(Metadata(ts), "timestamp"),
                  "snapshot": repo.sign(Metadata(snap), "snapshot"),
                  "targets": st[2]["bytes"]["targets"]}
        names2 = sorted(p.relative_to(rel[2]).as_posix() for p in rel[2].rglob("*") if p.is_file())
        cdir = H.fresh_client_dir(t, "p2a", repo)
        H.serve(fetch, repo, st[3]["bytes"], rel[3])
        first = upd(cdir, "p2a-0", repo.root_bytes)
        H.serve(fetch, repo, rolled, rel[2])
        got = upd(cdir, "p2a-1", None, names2) if first == "ACCEPT" else f"INVALID:{first}"
        rec("P2a", "client saw r3; fresh ts v4 + snapshot v4 pinning authentic targets v2", "REJECT", got)
        rec("P2b", "same rolled-back state to a fresh client (no prior state)", "ACCEPT",
            upd(H.fresh_client_dir(t, "p2b", repo), "p2b-0", repo.root_bytes, names2))

        # ---------------- P3 E4-3 / E4-5 against a client with prior state (r2)
        for pid, label in (("P3a", "mix"), ("P3b", "forge")):
            cdir = H.fresh_client_dir(t, f"p3-{label}", repo)
            H.serve(fetch, repo, st[2]["bytes"], rel[2])
            first = upd(cdir, f"p3-{label}-0", repo.root_bytes, names2)
            if label == "mix":
                attack = dict(st[3]["bytes"], targets=st[2]["bytes"]["targets"])
                desc = "client saw r2; r3 ts+snapshot with r2 targets"
            else:
                md = copy.deepcopy(st[3]["md"])
                attack = dict(st[3]["bytes"], snapshot=repo.sign(md["snapshot"], "snapshot",
                                                                 signer=CryptoSigner.generate_ed25519()))
                desc = "client saw r2; r3 snapshot re-signed by untrusted key"
            H.serve(fetch, repo, attack, rel[3])
            got = upd(cdir, f"p3-{label}-1", None) if first == "ACCEPT" else f"INVALID:{first}"
            rec(pid, desc, "REJECT", got)

        # ---------------- P4 harness guard
        H.serve(fetch, repo, st[3]["bytes"], rel[3])
        del fetch.files["repo/metadata/targets.json"]
        got = upd(H.fresh_client_dir(t, "p4", repo), "p4-0", repo.root_bytes)
        guard = got.startswith("REJECT:") and hasattr(tuf_exc, got.split(":", 1)[1])
        rec("P4", "harness fetcher returns 404 for targets.json (not an attack)", "REJECT", got)
        results[-1]["harness_guard_would_count_as_tuf_rejection"] = guard
        print(f"P4 guard hasattr(tuf_exc, ...) -> {guard}")

    out = {"probe_set": "EV-006 RT-E004 review probes", "status": "exploratory, not pre-registered",
           "tuf": H.tuf.__version__, "results": results}
    if len(sys.argv) > 2 and sys.argv[1] == "--out":
        Path(sys.argv[2]).write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
