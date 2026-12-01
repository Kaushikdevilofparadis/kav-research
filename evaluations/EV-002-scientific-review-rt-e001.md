---
evaluation: EV-002
subject: RT-E001 (experiments/RT-E001/RT-E001.md, results.json, results-run2.json, run_experiment.py) as a test of RT-H001; claims about it in README.md, projects/robottrust/README.md, research/agenda.md, research/formal/rt-h001-security-argument.md
reviewer: "13"                       # Scientific Reviewer; authored none of the subject
reviewer_run: day001-live (task H3-scientific-review)
date: 2026-12-02
verdict: accept-with-changes
task: H3-scientific-review
agent: "13"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# Review of RT-E001 as a test of RT-H001

Status: **draft for founder G4.** This review covers method, evidence and wording. It does not approve any claim. Only the founder does that.

**Verdict: accept-with-changes.** RT-E001 is a sound, reproducible **implementation-validation** experiment. Its prediction was on record before any result existed. Its verdicts reproduce exactly. But RT-H001's *Statement* claims more than RT-E001 tested. Under the harness's own options, an attacker-added file is accepted (observed below), and the record never says the mechanism is an established TUF subset. The phrase "RT-H001 not falsified within scope" may be used publicly only if the conditions in the last section are met.

## Claims under review

| # | Claim (verbatim) | Source | Author's label |
|---|---|---|---|
| R1 | "An authenticated software-release manifest can detect unauthorized modification of robot software artifacts **when** the verifier possesses a trusted publisher public key **and** the relevant cryptographic assumptions hold." | RT-H001 Statement | hypothesis |
| R2 | "Tests 1 accept; tests 2–9 reject; test 10 accepts (no version/freshness policy in v0.1)." | RT-H001 Prediction | prediction |
| R3 | "Within its stated scope, the evidence is consistent with RT-H001. It does not falsify it." | RT-E001 Interpretation | (draft finding) |
| R4 | "Every tampering, substitution, missing-input and malformed-input case was rejected with the reason code the spec predicts" | RT-E001 Interpretation | observed |
| R5 | 8a/8b and 10b: "Both were declared before the first execution." | RT-E001 Prediction | (process claim) |
| R6 | "Evidence: `experiments/RT-E001/results.json` (run 1) and `…/results-run2.json` (run 2)", with run-1 timings in the table | RT-E001 Results | observed |
| R7 | "'SHA-256 and Ed25519 provide these properties' is *established* (FIPS 180-4, RFC 8032)" | RT-E001 Interpretation | established |

## Method check

### 1. Was the prediction recorded before the results? **Yes (observed).** The approval record has one weakness.

| Time (UTC, 2026-12-01) | Event | Evidence |
|---|---|---|
| 16:11:48 | RT-H001, including the Falsification criteria and Prediction text, committed | `git show 6c2efdf:research/hypotheses/RT-H001.md` (commit 6c2efdf, author date 21:41:48 +0530) |
| 16:16:20 | G4 approval of "RT-H001 and its recorded prediction signed as written" | `runs/day001-live/log.jsonl` and `approvals.json`; RT-H001.md mtime 21:46:20 +0530 |
| 16:16:20 | Working-tree diff of RT-H001 against the commit changes only the `status:` comment | `git diff research/hypotheses/RT-H001.md` (one line) |
| ≈16:31:46 | H3-experiment-harness task starts (16:35:04 completion minus 197.9 s duration) | log.jsonl |
| 16:33:39 | Earliest surviving result (`results-run2.json`, `started_utc`) | file |
| 16:35:01 | `results.json` written. Per the log, this is the coordinator's **third** run | file; log note "reproduced by coordinator (third run…)" |

The prediction text was committed and approved before the harness task began. The prediction digest in the results (`11138ab0…`) matches the `SCENARIOS` table in the harness that is on disk now.

Weaknesses:
- (a) The approval was written by the coordinator "via chat". No artifact authored by the founder exists, and `founder/approvals.md` says only "21:4x IST".
- (b) `runs/` is git-ignored (`.gitignore` line 12). The only timestamped approval evidence will therefore not survive in the repository unless it is archived deliberately.
- (c) The log records `model: "inherited"`, which is not a model name as AGENTS.md §3 requires.

### 2. Were the tests defined before the results? **Partly UNVERIFIED.**

RT-H001 refers to "RT-E001 tests 2–9" by number. No committed file, and no file written before execution, says what tests 2–9 *are*. Commit 6c2efdf contains only RT-H001 (which names test 10 as "replay") and the README scope list ("Reject modification, path traversal, malformed input"). The ten scenario definitions first appear in the untracked harness, which was last modified at 16:33:39Z, the same second run 2 started. The data behind RT-E001.md's "run 1" was overwritten (see finding S6).

The founder's original brief may list the ten tests. If it does, attaching it closes this gap. I cannot read it from here.

### 3. Can the tests falsify RT-H001? **Yes for the operationalised claim, no for the Statement as worded.**

- **Each REJECT row could have failed.** A verifier that skipped V5 would accept tests 3, 4, 7 and 8a. One that skipped V4 would accept test 5, and one that skipped V17 would accept tests 2 and 6. The tests are therefore genuine conformance tests of the operationalised accept rule ("signature verifies under a configured trusted key **and** every **listed** artifact exists with matching size and digest").
- **The REJECT rows have little independent coverage.** Tests 3, 4, 7 and 8a all exit at the same check, V5 `SIGNATURE_INVALID`. Each attack class is a single hand-picked instance (RT-E001 Limitation 7). Five distinct check paths were exercised: V1/V2, V4, V5, V6 and V17.
- **The falsification criterion has a hole.** It counts only false *accepts* (tests 2–9). A verifier that rejects everything would satisfy it. Test 1 sits in the prediction but not in the criterion. It accepted here, so the result stands, but future criteria should treat a test-1 reject as "experiment invalid".
- **The tests cannot reach the Statement's full claim.** The Statement says "detect unauthorized modification of robot software artifacts". RT-H001's own attacker model lets the attacker "modify artifacts … at rest", and none of tests 2–9 adds a file. **Observed (Agent 13, 2026-12-01 22:1x UTC):** on the RT-E001 fixture, signed and verified exactly as the harness does (`strict=False`), adding an unlisted executable `install/kav_demo_base/lib/kav_demo_base/evil_node` returns **ACCEPT / OK**. `strict=True` returns `UNLISTED_FILE`. Probe: `/tmp/a13/added_file_probe.py` (scratch, not in the repo; the logic is the same as `projects/robottrust/tests/test_rt_e001.py::test_extra_executable_detected_only_in_strict` and EV-001 EV1-04). Under the literal Statement this is a counterexample. Under the operationalisation ("every listed artifact") it is a pre-declared non-guarantee. The Statement and the operationalisation disagree, and only the operationalisation was tested.
- **The tests cannot test the cryptographic assumptions** (RT-E001 says so). Given correct code, the outcome of tests 3, 4, 5 and 7 follows from established properties, so passing them shows only that the code is correct.

### 4. Was splitting test 8 into 8a/8b and adding 10b legitimate? **Yes in substance. The "declared before first execution" claim is UNVERIFIED.**

- **8a/8b.** The locked prediction for test 8 is REJECT. Running two readings and requiring *both* to reject makes the test stricter, not looser: either row failing would have been reported as a failed locked row. 8a alone would repeat the V5 path of tests 3 and 7. 8b is the only scenario that reaches the parser (V6), so the split increases coverage. Neither reading could convert a falsifying result into a pass. **Legitimate.**
- **10b.** It is labelled as an extension, carries `locked: False`, sits outside the locked counts, and is not used as support for RT-H001. **Legitimate as an exploratory demonstration.** It shows only that a supplied floor rejects one replay. EV-001 EV1-06 shows that a freeze above the floor is still accepted.
- **Timing of the declaration.** No surviving artifact shows that 8a, 8b and 10b were in `SCENARIOS` before the first execution (see §2). The H3 harness report says "before execution" (`runs/day001-live/outputs/H3-experiment-harness.md` line 49), but that report is self-report by the author. Required wording: "declared before first execution (author's statement; no pre-execution artifact survives)".

### 5. Reproducibility: **reproduced (observed).**

`cd /home/claude/kav-research && PYTHONPATH=projects/robottrust/src python3 experiments/RT-E001/run_experiment.py` gave exit 0 at `started_utc 2026-12-01T22:13:23Z`.

- **Code under test.** `code_under_test.aggregate_sha256 = 3e0a7d2ba8a44c9151933e8836ad376511e1e5b6aaae5431cf34b1b8bf1a030d`, identical to the record, with all 8 per-file digests identical.
- **Matches the original.** `summary`, `prediction`, `fixture` and the non-digest `environment` fields are identical. All 12 rows have the same verdict, reason code, pass, stability, input text and expectation. `outcome_fingerprint` is `068f9bd1…191513`, also identical.
- **Differs, by design.** Only the timestamps, timings, throwaway key_ids and manifest SHA-256 changed.
- **File handling.** Because the key_ids differ, I restored the original `results.json` (sha256 `22843a4a…35648`, mtime reset) and kept my run at `/tmp/rt-e001-results.agent13-repro.json` (sha256 `fe52954f…b205`, scratch).
- **Count.** This is the 4th harness execution with identical outcomes. The 3 earlier ones were by Agent 12 (2) and the coordinator (1), and the first of those has no surviving file.
- **Test suite.** `cd projects/robottrust && PYTHONPATH=src python3 -m pytest -q` gave **371 passed, 1 skipped, 15 xfailed**, the same as EV-001.
- **Commit.** HEAD `41e2451` does not contain the library, the harness or the results. Reproduction "from the stated commit" is therefore not possible yet, only from the working tree plus the source digest.

## Security check (how EV-001 bears on RT-H001)

| EV-001 finding | Bearing on RT-H001 | Consequence for wording |
|---|---|---|
| **EV1-04 (high)**: default mode accepts added files | Direct counterexample to the Statement's "unauthorized modification of robot software artifacts". This falls inside the attacker model, and I reproduced it on the RT-E001 fixture. Not a counterexample to the operationalisation. | **The Statement is overbroad.** Narrow it to *listed* artifacts, or make strict mode part of the hypothesis and re-run. |
| **EV1-07 (medium)**: verify-to-execute gap, including a swap *during* verification that still returns OK | "Detect" holds only for the bytes as read at V17. A modification after or during verification is never detected, and OK can coincide with the path already resolving to attacker content. | The scope must say "as read during verification", and no wording may imply that what is loaded equals what was verified. |
| EV1-05 (medium): unscoped keys, optional `expected_release_id` | "A trusted publisher public key" is really "any key in the trust root, for any release line". RT-E001 used one key, so its result is unaffected. | Say "a key in the verifier's trust root". Add "substitution by another trusted-signed release" to the non-guarantees. |
| EV1-06 (medium): rollback and freeze | Already excluded by RT-H001 (test 10). 10b must not be read as freshness. | No change beyond "no freshness". |
| EV1-08, F1/EV1-02: published test key, small-order keys | The phrase "relevant cryptographic assumptions hold" does not cover trust-root *provisioning*. A small-order key gives universal forgery, which the implementation now blocks. A published-seed key also gives forgery and is not blocked. | Make "honestly generated, uncompromised keys" an explicit condition. |
| EV1-10: file metadata not covered | Mode or setuid changes count as "modification" in ordinary usage. | Add to the non-guarantees: content only, not metadata. |

### Proposed RT-H001 scope (a recommendation only; RT-H001 not edited)

> **Statement (proposed revision, to be recorded as a dated revision citing EV-001 and EV-002):** Under the attacker model below, a RobotTrust v0.1 verifier whose trust root holds only honestly generated, uncompromised Ed25519 public keys returns ACCEPT only if (i) the exact manifest bytes were signed by a key in that trust root, and (ii) every artifact **listed in that manifest** is present under the artifact root with the listed size and SHA-256 digest **as read during verification**. It therefore detects modification, replacement or removal of listed artifacts, and any change to the signed manifest. It does **not** detect files added but not listed (unless strict mode is used), changes made during or after verification, file metadata changes, replay or freeze of an older authentic release, or substitution of another release signed by any trusted key, and it gives no protection once a trusted key is compromised.

This wording only brings the Statement into line with the operationalisation and accept rule that were **locked before** RT-E001. That alignment is why it is a legitimate correction and not a post-hoc rescue. It must still be recorded as a revision with its date and reason (status `revised`, or RT-H001 v1.1), not as a silent edit. If the founder instead wants the broad Statement kept, strict mode must become part of the hypothesis, and an "added file" scenario must be pre-registered and run.

## Findings

| # | Severity | Finding | Evidence | Required change |
|---|---|---|---|---|
| S1 | **high** (claim) | The RT-H001 Statement is broader than what was tested. An added unlisted file is ACCEPTED under the RT-E001 options. | Probe above; EV1-04; `test_rt_e001.py::test_extra_executable_detected_only_in_strict` | Adopt the proposed scope, or pre-register and run strict-mode and added-file scenarios. |
| S2 | **high** (novelty) | Neither RT-E001.md nor RT-H001 says the mechanism is established (a single-role subset of TUF targets metadata, L-010/L-011), or that RT-E001 validates an implementation rather than producing a finding. Only `manifest-spec.md` line 16 and the agenda say so. | `grep -i tuf` finds no matches in RT-E001.md, RT-H001.md or either README | Add to RT-E001.md (Interpretation) and RT-H001: "The mechanism is established (TUF targets metadata, single role, single key; L-010, L-011). RT-E001 validates that the RobotTrust v0.1 implementation conforms to its spec on 12 scenarios. It is not a new research finding." |
| S3 | medium | Falsification criterion counts only false accepts. An always-reject verifier would pass it. | RT-H001 "Falsification criteria" | Future hypotheses: "invalid/inconclusive if test 1 does not accept". |
| S4 | medium | Test definitions 2–9 were not recorded in any committed or timestamped file before execution. | §2 | Attach the founder's brief if it enumerates them. Future hypotheses must list each test inline. |
| S5 | medium | "Declared before the first execution" (8a/8b/10b) has no surviving evidence. | Harness untracked, mtime 16:33:39Z; run-1 output overwritten | Reword as the author's statement. Commit harnesses before running in future. |
| S6 | medium | Evidence mislabelled. RT-E001.md calls `results.json` "run 1", but it is the coordinator's third run (16:35:01Z), written after RT-E001.md was last saved (16:34:34Z). Run-1 timings (e.g. 3.35 ms for test 1) appear in no surviving file (`results.json` has 2.809). Verdicts are unaffected, because all runs have the same fingerprint. | file stats; JSON comparison | Relabel `results.json` as run 3. Either take timings from the surviving files or mark run-1 timings as unrecoverable. |
| S7 | medium | Pre-registration evidence is fragile. The approval timestamp lives only in git-ignored `runs/`. It was recorded by the coordinator, and the model is "inherited". | `.gitignore`; log.jsonl | Founder confirms in writing and records the exact time (16:16:20Z) in `founder/approvals.md`. Archive `runs/day001-live/{log.jsonl,approvals.json}` deliberately. |
| S8 | medium | No clean commit. HEAD 41e2451 lacks the code under test. | `git status` | Commit the library, harness, fixture generator, results and records, then cite that SHA next to the source digest. |
| S9 | low | Citation gaps: RT-E001 attributes Ed25519 EUF-CMA to RFC 8032, and the formal argument cites 5 sources that are not in the literature map. | Citation check below | Add them to the map with retrieval dates, or drop the citations. |
| S10 | low | Single instance per attack class; 4 of 9 REJECT rows test one check. | RT-E001 Limitation 7 | Optional for a follow-up: randomised positions and files, several instances per class. |
| S11 | low | Stale cross-reference: "Pending: `evaluations/RT-E001.md`". | RT-E001.md, Review | Point to this file. |

## Overclaiming check

| Location | Statement | Problem | Suggested wording |
|---|---|---|---|
| RT-H001 Statement | "can detect unauthorized modification of robot software artifacts" | Added files (S1), TOCTOU (EV1-07), metadata (EV1-10) | Proposed scope above |
| RT-H001 "What acceptance would prove" | "signed by the holder of the trusted private key" | Any key in the trust root (EV1-05) | "signed by the holder of some private key whose public key is in this verifier's trust root" |
| RT-E001.md Interpretation | "Every tampering, substitution, missing-input and malformed-input case was rejected" | "Every" covers only the 9 single instances tested. Release substitution (EV1-05) and file addition (EV1-04) were not tested, and both are accepted. | "Each of the nine pre-registered reject scenarios (one instance each of artifact tampering, manifest tampering, untrusted key, missing artifact, corrupted signature, malformed manifest and missing trust root) was rejected with the reason code the spec predicts." |
| RT-E001.md Interpretation | "Within its stated scope, the evidence is consistent with RT-H001. It does not falsify it." | "Stated scope" is ambiguous. The Statement's scope was *not* tested (S1). | "Within RT-H001's operationalised scope (listed artifacts, as read during verification, one trusted key, one instance per attack class), no pre-registered scenario falsified RT-H001. The broader Statement is not supported: an unlisted added file is accepted under the same options (EV-002 S1)." |
| RT-E001.md Prediction | "Both were declared before the first execution." | No evidence survives (S5) | "Declared before first execution according to the harness author. No pre-execution copy of the harness survives." |
| RT-E001.md Results | "Evidence: results.json (run 1)…" + run-1 timing column | Wrong run (S6) | "results-run2.json (16:33:39Z) and results.json (coordinator re-run, 16:35:01Z). The first run's output was overwritten." |
| RT-E001.md Interpretation | "Test 4 is the scenario that matters most: recomputing the hash does not help an attacker without the private key." | Generalises from one instance. The general statement follows from EUF-CMA (established), not from the run. | "…In test 4 (one instance), recomputing the hash did not help an attacker without the private key. In general this follows from Ed25519 EUF-CMA (established), not from this experiment." |
| RT-E001.md Interpretation | "'SHA-256 and Ed25519 provide these properties' is established (FIPS 180-4, RFC 8032)" | RFC 8032 states a target security level. It does not prove EUF-CMA. | Cite Brendel et al. 2021 for EUF-CMA once it is in the literature map. Until then: "(FIPS 180-4, L-001; RFC 8032, L-002, ~128-bit design target)". |
| RT-E001.md G4 note | "'RT-E001 supports RT-H001'" | "Supports" overstates a non-falsification by an implementation test of an established mechanism | "'RT-H001 (as scoped) was not falsified by RT-E001'" |
| README.md (root) | "Its flagship initiative is **Provenance**: vendor-neutral identity, integrity attestation and authorization infrastructure for autonomous machines." | Reads as existing infrastructure. Nothing in the repository performs attestation (charter rule 5). | "Its flagship initiative, **Provenance**, aims to build vendor-neutral identity, integrity-evidence and authorization infrastructure for autonomous machines. Today it consists of a research prototype for release authenticity (C2/C3), which is not attestation." |
| README.md (root) | "From a fresh clone… These are the commands CI runs" | A fresh clone of HEAD lacks the library, tests and harness. CI has not run on GitHub (log, H3-infrastructure). | "Once the working tree is committed (HEAD 41e2451 does not yet contain them), these commands reproduce… CI is configured to run them but has not yet run on GitHub." |
| README.md (root) | "The agent organization is *specified*, not deployed." | Stale. Run day001-live executed tool-using agents. Not an overclaim, but inaccurate. | "Run day001-live executed agents as Claude tool-using sub-sessions (provider `claude-agent-tool`; model recorded as 'inherited'). See `runs/day001-live/log.jsonl`." |
| projects/robottrust/README.md | "Authenticated software-release verification for robot software artifacts." | Covers only files listed in the manifest | "…for the robot software artifacts listed in a signed manifest." |
| projects/robottrust/README.md | "8. Reject modification, path traversal, malformed input" | Added files are rejected only with `--strict` | "8. Reject modification of listed files, path traversal and malformed input; reject unlisted files only with `--strict`" |
| projects/robottrust/README.md | "does not prove freshness unless you pass `--min-sequence`" | A floor is not freshness (EV1-06) | "does not prove freshness. `--min-sequence` only rejects releases below a floor you supply. Without `--strict`, files not listed in the manifest are ignored." |
| projects/robottrust/README.md | "no hand-rolled cryptography" | `crypto.public_key_problem` is a hand-written check (EV-001) | EV-001 wording: "No hand-rolled cryptographic primitives; one reviewed ~20-line public-key validation check (EV-001 EV1-01)." |
| projects/robottrust/README.md | "306 tests pass, 1 skipped … not yet independently reviewed" | Stale | "371 passed, 1 skipped, 15 xfailed (xfails are open EV-001 findings). Reviewed in EV-001 and EV-002 (drafts)." |
| research/agenda.md §0.1 and claims row 2 | "v0.1 is also **not yet implemented** in this repo (observed…)" | Now false | "v0.1 was implemented during run day001-live (`projects/robottrust/src/`) and tested in RT-E001." |
| research/agenda.md §4 step 1 | "RT-E001 as pre-registered (v0.1 must first be implemented or imported)" | Stale | "RT-E001 done (non-falsified as scoped; see EV-002)." |
| research/agenda.md §5 | Defensible wording: "release-authenticity checks for ROS 2 artifacts built on TUF" | True only after v0.2 adopts python-tuf. v0.1 is not built on TUF. | Add "(applies from v0.2; v0.1 is a bespoke single-role TUF-like subset)". |
| research/formal/rt-h001-security-argument.md scope note, claim 16 | "RobotTrust v0.1 is specified but **not implemented**" | Stale | Add a dated note that it is now implemented. The argument remains about the spec. |

The agenda's novelty assessments ("appears unaddressed in the retrieved set", with stated confidence) are appropriately hedged and are **not** flagged.

## Citation check (RT-E001.md and the formal argument against `literature-map.yaml`, L-001 to L-022)

| Citing document | Source cited | In map? | Status |
|---|---|---|---|
| RT-E001.md | FIPS 180-4 | L-001 (landing page only read) | Accepted |
| RT-E001.md | RFC 8032 | L-002 | Accepted for what RFC 8032 says. **Not** accepted as the source of EUF-CMA. |
| Formal argument | FIPS 180-4; RFC 8032; RFC 8785 | L-001, L-002, L-022 | Accepted |
| Formal argument | NIST "Hash Functions" project page (security strengths), csrc.nist.gov/projects/hash-functions, retrieved 2026-12-01 | **No** | Not accepted until added to the map |
| Formal argument | Brendel, Cremers, Jackson, Zhao, "The Provable Security of Ed25519", IEEE S&P 2021, retrieved 2026-12-01 | **No** | Not accepted until added. This is the source the EUF-CMA claim actually needs. |
| Formal argument | Chalkias, Garillot, Nikolaenko, "Taming the many EdDSAs", SSR 2020 / ePrint 2020/1244, retrieved 2026-12-01 | **No** | Not accepted until added. EV-001 also relies on it, second-hand. |
| Formal argument | `novifinancial/ed25519-speccheck` cases.json and README | **No** | Not accepted until added (software and data source; record the commit) |
| Formal argument | RFC 8259 (JSON) | **No** (no retrieval recorded) | Not accepted until added |
| Formal argument | SP 800-107r1 (withdrawal note) | **No** | Not accepted until added |
| Formal argument | "Zebra-style" cofactored verifier | No citation | Mark it as an example only, or cite it |
| Formal argument | `rfc8785` 0.1.4, `jcs` 0.3.0 (PyPI) | n/a (tools, versions stated) | Acceptable as tools |

Outside the requested scope: agenda.md sources N-1 to N-12 are also absent from the map. Agent 02 should merge them before any of them is cited publicly.

## Novelty

The required statement is **missing from the experiment record** (S2). It appears only in `manifest-spec.md` line 16 ("Signed release manifests are established practice… KAV's contribution is limited to a minimal, exactly specified profile and the experiment that tests it"), with its own TUF citation still pending, and in `gaps.md` §1 and `agenda.md` §0 and §5 (established, L-010/L-011). RT-E001 is a **validation of an implementation** of an established mechanism: a single-role subset of TUF targets metadata with a single key and no freshness. Its result follows from established cryptography plus correct code. It is not new knowledge about the mechanism, and must not be presented as a KAV finding or placed in `knowledge/discoveries/`.

## Verdict and conditions

**accept-with-changes.**

Conditions for the founder's G4 decision on publicly stating "RT-H001 not falsified within scope". All are required:

1. **Scope fixed first.** Record RT-H001's Statement as a dated revision to the proposed scope above (or an equivalent the founder writes), citing EV-001 EV1-04/05/07 and EV-002 S1. Any public statement must name that narrowed scope. It must not use "can detect unauthorized modification of robot software artifacts" unqualified.
2. **Exact public form.** "not falsified (as scoped)". Never "supported", "proven", "secure" or "verified robot". Every public statement must carry the novelty sentence ("validates an implementation of an established, TUF-subset mechanism; not a new finding") and the non-guarantees: unlisted files in default mode, verify-to-use gap, rollback/freeze, cross-key substitution, key compromise, metadata, and C1/C4–C8.
3. **Clean commit.** Commit the code under test, harness, fixture generator, `results*.json` and RT-E001.md. Confirm that `code_under_test.aggregate_sha256 = 3e0a7d2b…a030d` at that commit, and cite the SHA.
4. **Record corrections.** Apply S2 (novelty), S5 (pre-declaration wording), S6 (run labels and timings) and the RT-E001.md rows of the overclaiming table.
5. **Approval provenance.** The founder confirms in their own words that the 16:16:20Z G4 approval was theirs. Record the exact time in `founder/approvals.md`, and archive `runs/day001-live/log.jsonl` and `approvals.json` outside the git-ignored path.
6. **Citations.** RT-E001.md does not cite RFC 8032 for EUF-CMA. None of the five unmapped formal-argument sources is cited publicly until it is in the literature map with a retrieval date.
7. **G1 hygiene.** Before anything is published, the README overclaims above are fixed. They are a precondition for G1, not for G4.

**Recommended, not a condition.** Pre-register a follow-up, RT-E001b (or RT-E002), *before running it*, with recorded expectations:

| Scenario | Options | Expected |
|---|---|---|
| Added unlisted file | default | ACCEPT (documented limitation) |
| Added unlisted file | `strict` | REJECT |
| Swap during verification (EV1-07c) | — | OK (documented limitation) |
| Cross-key substitution (EV1-05) | — | ACCEPT |
| Freeze above floor (EV1-06) | — | ACCEPT |

In the same pre-registration, add the test-1 validity condition (S3) and use several randomised instances per attack class.

## Claims and evidence

| # | Claim | Label | Evidence / source |
|---|---|---|---|
| 1 | RT-H001's prediction and falsification text were committed at 16:11:48Z and are unchanged in the working tree except the status comment | observed | `git show 6c2efdf:…RT-H001.md`; `git diff` |
| 2 | G4 approval was logged at 16:16:20Z, before the harness task began (≈16:31:46Z) and before the earliest result (16:33:39Z) | observed (log written by coordinator; founder authorship UNVERIFIED) | `runs/day001-live/log.jsonl`, `approvals.json`, `results-run2.json` |
| 3 | No pre-execution record defines tests 2–9 or shows 8a/8b/10b before execution | observed absence (repository only; founder's chat brief not examined) | commit 6c2efdf contents; harness mtime |
| 4 | `results.json` is the coordinator's third run, written after RT-E001.md was last saved; run-1 timings are not in any surviving file | observed | `started_utc`, mtimes, log note, JSON values |
| 5 | RT-E001 reproduces: same code digest, same 12 verdicts and codes, same outcome fingerprint | observed | Agent 13 run, `/tmp/rt-e001-results.agent13-repro.json` (sha256 fe52954f…b205) |
| 6 | RobotTrust suite: 371 passed, 1 skipped, 15 xfailed | observed | `PYTHONPATH=src python3 -m pytest -q`, 2026-12-01 UTC |
| 7 | On the RT-E001 fixture, an added unlisted executable is ACCEPTED with `strict=False` and rejected `UNLISTED_FILE` with `strict=True` | observed | `/tmp/a13/added_file_probe.py` output |
| 8 | Each REJECT row would turn into an ACCEPT if the corresponding check were missing | argument (code reading of `verify.py` order V1–V19; not tested by mutation) | spec §7; RT-E001 reason codes |
| 9 | The mechanism is a single-role subset of TUF targets metadata | established | L-010, L-011 (via gaps.md §1) |
| 10 | Ed25519 EUF-CMA | established (source not yet in the map) | Brendel et al., IEEE S&P 2021, as cited by Agent 04, not re-read by me |
| 11 | The 8a/8b split is strictly more demanding than one test 8 | argument | Both rows must REJECT to pass |
| 12 | Narrowing the Statement to the locked operationalisation is a correction, not a post-hoc rescue | argument (judgement) | The accept rule "every listed artifact" was locked at 16:11:48Z |
| 13 | EV-001 findings EV1-04/05/06/07/08/10 as summarised | observed by Agent 11 (not re-run by me, except EV1-04 via claim 7 and the suite count) | EV-001 |

## Open questions for the founder

1. Do you accept the proposed narrowed Statement? Or do you prefer to keep the broad Statement and make strict mode part of RT-H001, which requires a new pre-registered run?
2. Did your original brief enumerate tests 1–10? If so, please attach it, so that §2 and S4 can be closed.
3. Will you confirm the 16:16:20Z approval in your own words and have `runs/day001-live/` archived as evidence?
4. Should the commit that makes RT-E001 reproducible happen before any G4 decision? I recommend yes (condition 3).
5. Given that the outcome was largely determined by established cryptography, is "RT-H001 not falsified" worth stating publicly at all? Or should public material lead with the non-guarantees and the follow-up questions (agenda lines A, B and C)?
