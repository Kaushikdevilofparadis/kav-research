---
evaluation: EV-006
subject: RT-H002 (94db75d) and RT-E004 (pre-registration 94db75d, harness 7d3e7dc, results 652ae17)
reviewer: 13-scientific-reviewer      # also covering the security sanity check; authored none of the subject
reviewer_run: day004 D4-review (subagent session; no runs/<run-id>/log.jsonl record was written by this agent, so the caller must record the run)
date: 2026-12-04
verdict: accept-with-changes
task: D4-review
agent: 13-scientific-reviewer
run: day004
provider: claude-agent-tool
model: claude-opus-5-5
status: draft
claims_reviewed_by: null
---

# Review of RT-H002 / RT-E004: python-tuf vs RobotTrust v0.1.2 on replay, freeze and mix-and-match

## Summary
The result reproduces exactly. Every treatment rejection comes from python-tuf's own verification. The headline "python-tuf rejected every pre-registered attack instance" is true. Three things are weaker than the write-up says:
- **Most cases used a fresh client.** RT-H002 is stated for a client that "has previously accepted a repository state", but only E4-1 (rollback) used such a client. E4-2 to E4-5 used fresh clients.
- **E4-2 is not a real replay.** It signs a timestamp that is already expired and serves it to a fresh client. It never replays a timestamp that was once valid.
- **The "52/52" count is inflated.** Ten of the 52 rows cannot fail: five baseline rows are hard-coded "N/A" and five repeat E4-V.

My exploratory probes (not pre-registered) suggest the stateful versions behave as predicted. The interpretation text overclaims in two places ("closes the gaps", "supports the 3 Dec decision").

## Claims under review
| # | Claim (verbatim or close) | Where | Label |
|---|---|---|---|
| C1 | "Predictions fixed before any harness or run" | 94db75d message; harness docstring "pushed before this file existed" | observed (partly; see F9) |
| C2 | "All 52 rows matched their locked predictions" | RT-E004.md Results | observed (reproduced; but see F8) |
| C3 | "every treatment rejection was raised by python-tuf's own exceptions" | RT-E004.md Results | observed (true of the observed classes; the guard could not have caught a harness-caused error, F4) |
| C4 | "RT-H002 not falsified (as scoped)" | RT-E004.md Interpretation | observed, with scope caveats F1–F3, F6 |
| C5 | "closes the two gaps RobotTrust v0.1.x leaves open by design (rollback without a floor; freeze)" | RT-E004.md Interpretation | exceeds evidence (F10) |
| C6 | "which supports the 3 Dec decision to build v0.2 on python-tuf" | RT-E004.md Interpretation | exceeds evidence (F10) |
| C7 | RT-H002 title: "TUF metadata closes the replay and freeze gaps that RobotTrust v0.1.2 leaves open" | RT-H002.md | hypothesis; wording exceeds what was tested (F10) |
| C8 | "The mechanism is TUF's, not KAV's" / "Novelty: none" | both | established (L-010, L-011): correct and well stated |

## Method check

### 1. Pre-registration
- **Commit order (observed, `git log --format='%h %ci %s'` and `git reflog --date=iso`):** 94db75d 21:34:59 (RT-H002 + RT-E004.md) → 7d3e7dc 21:36:20 (harness) → 652ae17 21:36:43 (results). The order is correct.
- **Predictions unchanged after registration (observed):** `git diff 94db75d 652ae17` touches only RT-E004.md, results.json and run_experiment.py. The RT-E004.md diff only appends the Results, Interpretation and Reproduction sections; the Scenarios table and the Interpretation rules are byte-identical. RT-H002.md is unchanged. run_experiment.py is identical at 7d3e7dc and 652ae17.
- **Harness PREDICTIONS dict equals the table (observed):** all 12 cells match (baseline ACCEPT/ACCEPT/ACCEPT/N/A/REJECT/REJECT; treatment ACCEPT/REJECT×5).
- **The dry run (assessment):** the harness was committed 81 s after the pre-registration. A ~300-line harness was therefore written before, or alongside, the pre-registration commit. RT-E004.md says the dry run happened "before 7d3e7dc"; it does not say whether that was before or after 94db75d.
  - If it ran before 94db75d, the predictions could in principle have been informed by its output.
  - The harness docstring says the predictions were "pushed before this file existed". The local history cannot confirm this and it looks doubtful. UNVERIFIED. Checking it needs the GitHub push event times for 94db75d vs 7d3e7dc, or the founder's statement.
  - **Practical impact: low.** Every prediction is TUF's documented behaviour (L-010, L-011), so the outcome was never seriously in doubt, and the dry run is disclosed. The procedural weakness should still be recorded (F9), not waved through.
- **Can the test falsify the hypothesis?** Yes, in principle: an ACCEPT on any attack row would falsify it. In practice the prior probability of falsification was very low. RT-E004 is an integration check of KAV's wiring, which is how RT-H002 already frames it under Novelty.

### 2. Reproduction (observed)
I ran `PYTHONPATH=projects/robottrust/src python3 experiments/RT-E004/run_experiment.py --out /tmp/a13-rte004-{1,2}.json` twice at HEAD 652ae17. The harness is identical to 7d3e7dc. Environment: Python 3.13.18, tuf 7.0.1, securesystemslib 1.6.0.
- Both runs: `all_match=True`, `dirty=False`, fingerprint `56c8e32803b5bbe1e0b95894d86f9ca09f344715ba59613b471e459ffba64d71`.
- This equals `results.json`, and the `rows` arrays are identical to `results.json` (Python equality).
- This is the same machine image as the author's run, so it shows determinism, not cross-platform reproducibility.

### 3. Does each scenario test the attack it names?
| ID | What the code actually does | Assessment |
|---|---|---|
| E4-V | Fresh client, r3, all 25 targets downloaded | Valid validity check. |
| E4-1 rollback | The same `cdir` is reused across the two `Updater` instances, and the second has `bootstrap=None`. ngclient persists root/timestamp/snapshot/targets to `metadata_dir`, so **trusted state does persist** between the refreshes. The first refresh must be ACCEPT, otherwise the row is INVALID. | Genuine stateful rollback. **But all roles are rolled back together**, so the first check reached is the timestamp version check (by code reading of `trusted_metadata_set.update_timestamp`). The snapshot and targets rollback checks are never exercised. Only two distinct inputs (r1, r2) appear across the 5 instances. |
| E4-2 freeze | `repo.state(3, …, ts_expires=NOW − age)` **re-signs** a version-3 timestamp whose expiry is already in the past, and serves it to a **fresh client**. | This is "expired at signing", not "previously valid, replayed after expiry". For a fresh client the two are the same in kind: the client cannot tell when the bytes were signed, and both hit `_check_final_timestamp`. So the RT-H002 wording "authentic timestamp metadata served after its expiry" is met. **The stateful freeze path is untested:** the client already holds that timestamp, the equal version raises `EqualVersionNumberError`, the new copy is discarded, and expiry is enforced later in `update_snapshot`. This matters because that is the real-world freeze. Probe P1b covers it (exploratory). |
| E4-3 mix-and-match | r3 timestamp and snapshot (snapshot pins `targets.json` v3) served with authentic r2 targets (v2). Fresh client. | A valid instance under TUF's definition (L-011: metadata that never coexisted on the repository). **Narrow:** it is a single targets-vs-snapshot version mismatch with no delegations, and snapshot `MetaFile` carries a version only (no hashes or length), so the check exercised is version equality alone. Timestamp/snapshot mixes are not tested. |
| E4-4 modified target | One bit flipped in one served target file; `download_target` raises `LengthOrHashMismatchError`. | Valid. |
| E4-5 untrusted key | Unchanged content re-signed by an attacker key: timestamp ×2, snapshot ×2, targets ×1, from a **fixed list, not randomised** (the pre-registration said "5 randomised instances per attack class"). | Valid for those three roles. **Root is not covered**, yet the statement says "top-level metadata" and root is a top-level role. |

**Could the harness cause a rejection?** None of the 25 observed treatment rejections did. All are `tuf.api.exceptions.RepositoryError` subclasses (`BadVersionNumberError`, `ExpiredMetadataError`, `LengthOrHashMismatchError`, `UnsignedMetadataError`). No `DownloadError` occurred, and the client also reaches 404 for `2.root.json`, which ngclient treats as normal. **The guard itself is not discriminating, though:** `MemoryFetcher` raises `tuf_exc.DownloadHTTPError` for any missing file, and `hasattr(tuf_exc, "DownloadHTTPError")` is True. A harness bug that left out a file would therefore have been counted as a "python-tuf rejection". Probe P4 confirms this (F4).

**Is the baseline comparison fair?**
- **Baseline E4-1:** runs `verify_release` with default options. RobotTrust is stateless, so "verifier saw r3" has no effect on the code. `verify_release` does accept `min_release_seq` (by code reading, `verify.py:237–246`); with a floor of 3 it would be expected to reject r1/r2. I did not run that here. The baseline gap is therefore "no floor configured, and no built-in state", not "no mechanism". RT-H002's Context says this; the Interpretation and the comparison table do not.
- **Baseline E4-2:** re-verifies the current r3, so it is the same operation as E4-V. The ACCEPT holds by construction and tests nothing. RobotTrust's real freeze gap (accepting an old release above the floor while a newer one exists) is evidenced by RT-E002/E003 E2-B2, not by RT-E004.
- **Baseline E4-3 "N/A":** honest as a label, because RobotTrust has one signed document and no cross-document consistency to break. The value is hard-coded rather than measured, and it still counts towards "52/52 matched".

## Exploratory probes (reviewer; NOT pre-registered)
Location: `experiments/RT-E004/review-probes/probe_rt_e004.py`, with output in `probe-results.json`. The probe reuses the harness's `TufRepo`, `MemoryFetcher`, `serve` and `client_update` unchanged. I wrote my expectations before running, but did not commit them first, so none of this is confirmatory evidence.

| Probe | Scenario | Reviewer expected | Observed |
|---|---|---|---|
| P1 | Stateful client accepts an honest timestamp that expires 4 s after signing | ACCEPT | ACCEPT |
| P1a | Same bytes replayed while still inside the expiry window | ACCEPT | ACCEPT: freeze is undetectable inside the window |
| P1b | Same previously valid timestamp replayed after expiry; the client already holds it | REJECT | REJECT `ExpiredMetadataError` |
| P1c | Same expired bytes to a fresh client (the harness's E4-2 situation) | REJECT | REJECT `ExpiredMetadataError` |
| P2a | Client saw r3; attacker has fresh timestamp v4 + snapshot v4 pinning authentic targets v2 (models compromised online keys or a misbehaving repo) | REJECT | REJECT `BadVersionNumberError` |
| P2b | Same rolled-back state to a fresh client | ACCEPT | ACCEPT: matches RT-H002's "Not claimed" boundary |
| P3a | E4-3 against a client that previously accepted r2 | REJECT | REJECT `BadVersionNumberError` |
| P3b | Snapshot signed by an untrusted key, against a client that previously accepted r2 | REJECT | REJECT `UnsignedMetadataError` |
| P4 | Harness fetcher 404s `targets.json` (not an attack) | n/a | REJECT `DownloadHTTPError`, and **the harness guard would count it as a python-tuf rejection** |

What the probes show: the stateful freeze path and a targets-only rollback behave as TUF specifies. Freeze protection is bounded by the timestamp lifetime, which is 30 days for honest metadata in RT-E004 (`FUTURE = NOW + 30 d`). A fresh client can be rolled back. Every probe was a single run on one machine.

## Security check
- **Key compromise:** not tested. Threshold 1, one key per role, all keys online in one process. Disclosed.
- **Trust-root configuration:** root v1 is pinned by bootstrap bytes, which is the right model. No root rotation, no root expiry case, and root is not covered by E4-5.
- **Canonicalisation:** python-tuf serialises metadata itself (`to_bytes`), so KAV wrote no canonicaliser. That is good.
- **Rollback/replay:** see F1–F3. The protection depends on persisted client metadata. **Integration implication:** v0.2 must ship with a persistent, tamper-resistant `metadata_dir` on the robot. Wiping it, or reprovisioning the robot, reduces it to the fresh-client case (P2b).
- **Freeze:** depends on a trusted client clock (L-010, L-011 limitations) and on short timestamp expiry. A robot offline for weeks with a bad RTC is the open case (L-010 open question).
- **Path traversal:** target names come from the fixture. Hostile target paths were not tested.
- **Verify-to-execute gap / runtime compromise:** out of scope. Downloading a verified target says nothing about what runs (charter C4/C5) or about safety (C8).
- **Revocation:** not tested.
- **Secrets:** all keys are generated in memory (`CryptoSigner.generate_ed25519`). `results.json` and `probe-results.json` contain no key material (grep for private/BEGIN/keyval: 0 hits).

## Findings

| # | Severity | Finding | Evidence | Required change |
|---|---|---|---|---|
| F1 | Major (scope) | RT-H002 Statement precondition (b), "has previously accepted a repository state", holds only in E4-1. E4-2…E4-5 used fresh clients. | `run_experiment.py` (only E4-1 reuses `cdir`); P1b, P3a, P3b | Say so in RT-E004.md (dated note). Any public claim must not imply stateful-client coverage for freeze, mix-and-match or untrusted key. Optionally confirm in a pre-registered follow-up. |
| F2 | Moderate | E4-2 is an "expired-at-signing" timestamp to a fresh client, not a replay of a once-valid timestamp. It meets the hypothesis wording, but the stateful freeze path was not exercised. Freeze is only detected after expiry (P1a). | `repo.state(…, ts_expires=NOW−age)`; P1a/P1b | Describe E4-2 accurately. Any freeze claim must state "after the timestamp expires" and "trusted client clock". |
| F3 | Moderate | E4-1 rolls back all roles together, so only the timestamp version check is reached. The snapshot and targets rollback checks are untested. Only 2 distinct inputs. | code reading of `update_timestamp`; P2a | Say "whole-repository rollback". Add targets-only rollback (P2a) to the next pre-registration. |
| F4 | Moderate (harness) | The "raised by python-tuf" guard (`hasattr(tuf_exc, name)`) accepts harness-caused `DownloadHTTPError`. It did not affect any observed row. | P4; `MemoryFetcher._fetch` | Don't edit the run harness. Note the limitation in RT-E004.md. In future harnesses, count only `RepositoryError` subclasses and record the exception message. |
| F5 | Minor | E4-3 tests one kind of mix (targets vs snapshot version), with no delegations and version-only `MetaFile`. | `TufRepo.state` | Word it as "a snapshot/targets version mismatch (a mix-and-match instance)". |
| F6 | Minor | E4-5 covers timestamp, snapshot and targets but not root. It is not randomised, despite the design saying "randomised". | E4-5 role list | Reword Statement (5) to "timestamp, snapshot or targets metadata". Note that it was not randomised. |
| F7 | Moderate (fairness) | Baseline E4-1 omits RobotTrust's existing `min_release_seq`. Baseline E4-2 is identical to E4-V (accepts by construction). Baseline E4-3 is hard-coded. | `verify.py:237`; harness baseline section | In RT-E004.md say: "RobotTrust accepts older authentic releases when no floor is configured and keeps no state; it has no expiry, so it cannot detect freeze (shown in RT-E002/E003 E2-B2, not by RT-E004's baseline row, which re-verifies the current release)." |
| F8 | Moderate (reporting) | "52/52 matched" counts 5 hard-coded N/A rows and 5 baseline rows identical to E4-V. The "5 instances" per class are 1–2 distinct cases. | results.json | Report it as "all 25 treatment attack instances rejected (5 classes, 1–2 distinct cases each); current release accepted". |
| F9 | Minor (process) | The pre-registration predates the harness commit by only 81 s, and the dry-run time relative to 94db75d is unrecorded. The docstring claim "pushed before this file existed" is UNVERIFIED. | `git reflog --date=iso` | The founder (or the coordinator's run log) states when the dry run happened relative to 94db75d. In future: push the pre-registration, then write the harness, and log dry runs with timestamps. |
| F10 | Moderate (overclaim) | "closes the two gaps", "supports the 3 Dec decision" and the RT-H002 title exceed the evidence. | see Overclaiming check | Reword as below. |

## Overclaiming check
| Text | Problem | Suggested wording |
|---|---|---|
| "closes the two gaps RobotTrust v0.1.x leaves open by design (rollback without a floor; freeze)" (RT-E004.md) | "Closes" implies a deployed property. What was tested is single-run rejection on one machine, offline, with a trusted clock and one key per role. Freeze is closed only after expiry, and rollback only for clients with persisted state. | "On this fixture, python-tuf rejected the tested whole-repository rollback and expired-timestamp cases that RobotTrust v0.1.2 (default options, stateless, no expiry) cannot detect. Freeze is detected only after the timestamp expires and depends on the client clock; rollback protection depends on persisted client metadata." |
| "which supports the 3 Dec decision to build v0.2 on python-tuf" | The decision came first, and the experiment compared no alternatives: RobotTrust plus expiry plus a persisted floor, or other TUF implementations. A successful check of documented behaviour does not choose between options. | "This is consistent with the 3 Dec decision: it found no integration obstacle to using python-tuf on KAV's fixture. It was not designed to compare alternatives." |
| "All 52 rows matched their locked predictions" | Inflated denominator (F8). | "All 26 treatment rows matched (25 attack instances rejected, current release accepted); the baseline rows matched, 10 of them by construction (N/A or identical to E4-V)." |
| "every treatment rejection was raised by python-tuf's own exceptions" | True, but the guard could not have caught harness errors (F4). | "every treatment rejection was a python-tuf verification error (`RepositoryError` subclass); none was a download error." |
| RT-H002 title "TUF metadata closes the replay and freeze gaps…" | Same as row 1. A dated revision is needed, not a silent edit. | "python-tuf, integrated on KAV's release fixture, rejects rollback, expired-timestamp, mix-and-match, modified-target and untrusted-key cases that RobotTrust v0.1.2 does not address." |
| RT-H002 Statement (5) "top-level metadata" | Root is not tested. | "timestamp, snapshot or targets metadata signed by a key not authorised in root". |
| RT-E004.md E4-2 row "authentic metadata served after the timestamp's expiry" | Accurate but incomplete. | Add "(timestamp signed with a past expiry; fresh client)". |
| Commit message 652ae17 "python-tuf rejects rollback, freeze, mix-and-match" | Generic. History must not be rewritten (G5). | No change. Do not reuse it as public text. |

The **pre-registered permitted wording** ("python-tuf, integrated on KAV's release fixture, rejected every pre-registered rollback, freeze, mix-and-match, modified-target and untrusted-key instance (RT-E004); the mechanism is TUF's, not KAV's") is literally true. It is also missing the scope limits a reader needs. Use the version below.

## Permitted public wording (draft; external use still needs G1)
> In a pre-registered integration test (RT-E004, 4 Dec 2026), the python-tuf 7.0.1 client was bootstrapped from a pinned root on KAV's simulated ROS 2-style release. It rejected all 25 attack instances we tried: rollback of the whole repository to older authentic metadata, an expired timestamp, a snapshot/targets version mismatch (mix-and-match), a modified target file, and timestamp, snapshot or targets metadata signed by an untrusted key. It accepted the current release. RobotTrust v0.1.2 with default settings keeps no state and has no expiry, so it accepted the older authentic releases. These protections are TUF's design (Samuel et al., CCS 2010; TUF specification), not KAV's. Limits: one machine, offline, one key per role, trusted client clock. Freeze is detected only once the timestamp expires. Rollback protection needs the client to keep its metadata, so a client with no prior state can still be given an older unexpired state. Root rotation and key compromise were not tested. This concerns release integrity and freshness only, not runtime integrity or safe behaviour.

Shorter form, for a post:
> python-tuf, wired to our ROS 2-style release fixture, rejected every rollback, expired-timestamp, mix-and-match, tampered-file and wrong-key case we pre-registered (25/25); our v0.1 format can't detect rollback or freeze without extra state. The mechanism is TUF's, not ours. Scope: offline, one machine, trusted clock.

## Verdict and conditions
**Verdict: accept-with-changes.** The result is real and reproducible, and it was pre-registered in the correct commit order. It does not falsify RT-H002 as scoped. The changes are about scope and wording, not about the observations.

Conditions for the founder's G4 decision ("RT-H002 not falsified"):
1. **Scope (F1, F2, F6):** add a dated note to RT-E004.md and a dated revision to RT-H002, rather than an in-place rewrite. They must say that only E4-1 used a client with prior state, that E4-2 used an expired-at-signing timestamp on a fresh client, and that Statement (5) covers timestamp, snapshot and targets but not root.
2. **Overclaims (F7, F8, F10):** replace "closes the two gaps", "supports the 3 Dec decision" and "52/52" with the wording above.
3. **Harness guard (F4):** record the limitation in RT-E004.md. Fix it in the next harness, not this one.
4. **Dry-run timing (F9):** the founder or coordinator states, in writing, whether the dry run happened before or after 94db75d was committed and pushed. If before, record it as a disclosed deviation. It does not change the verdict, because the predictions are TUF's documented behaviour.
5. **Public text:** use only the permitted wording above (after G1), with its limits included.

Recommended, not required for G4: pre-register a follow-up (RT-E005) that promotes P1b, P2a and P3a/P3b to confirmatory tests and adds root rotation, threshold > 1, consistent snapshots, delegations and an offline-clock case.

## Claims and evidence
| Claim | Label | Evidence / source |
|---|---|---|
| Pre-registration commit precedes harness and results; predictions unchanged | observed | `git log`/`git reflog` for 94db75d, 7d3e7dc, 652ae17; `git diff 94db75d 652ae17` |
| PREDICTIONS dict equals the RT-E004.md table | observed | `run_experiment.py` lines defining `PREDICTIONS` vs RT-E004.md table |
| RT-E004 reproduces with the identical fingerprint 56c8e328…4d71 (2 runs) | observed | /tmp/a13-rte004-1.json, /tmp/a13-rte004-2.json (not committed); equals `experiments/RT-E004/results.json` |
| All treatment rejections are `RepositoryError` subclasses | observed | results.json; exception MRO check (tuf 7.0.1) |
| Harness guard counts harness-caused `DownloadHTTPError` as a tuf rejection | observed (exploratory) | P4 in `experiments/RT-E004/review-probes/probe-results.json` |
| E4-1 persists client state between refreshes | observed (code reading) | `run_experiment.py` E4-1 loop (`cdir` reused, `bootstrap=None`) |
| E4-1 rejection occurs at the timestamp version check | assumption (code reading, message not recorded) | `tuf/ngclient/_internal/trusted_metadata_set.py` `update_timestamp` |
| Stateful freeze after expiry is rejected; within the expiry window it is accepted | observed (exploratory, 1 run) | P1a, P1b |
| Targets-only rollback with fresh ts/snapshot: rejected for a stateful client, accepted for a fresh client | observed (exploratory, 1 run) | P2a, P2b |
| `verify_release` has a `min_release_seq` floor that the baseline did not use | observed (code reading) | `projects/robottrust/src/robottrust/verify.py:237–246` |
| Rollback/freeze/mix-and-match protection is TUF's design; freeze depends on the clock | established | L-010 (Samuel et al., CCS 2010, retrieved 2026-12-01), L-011 (TUF spec 1.0.37, retrieved 2026-12-01) |
| Predictions were fixed before the harness existed / before the dry run | UNVERIFIED | needs GitHub push-event times or the founder's statement |

## Open questions for the founder
1. Did the disclosed dry run happen before or after the pre-registration commit 94db75d was made and pushed?
2. Do you accept "consistent with" in place of "supports" for the 3 Dec decision? Should a follow-up compare python-tuf with a minimal "RobotTrust + expiry + persisted floor" design, so that the decision rests on evidence rather than on prior art alone?
3. v0.2 depends on a persisted, tamper-resistant client metadata directory and a trustworthy clock on the robot. Should these become explicit v0.2 requirements in the threat model?
4. Should probes P1b, P2a and P3a/b be promoted into a pre-registered RT-E005?
