---
evaluation: EV-004
subject: RT-H001 v1.1 (research/hypotheses/RT-H001.md, revision dated 2026-12-02) and RT-E002 (experiments/RT-E002/RT-E002.md, run_experiment.py, results-baseline.json, results-treatment.json); status of EV-002 conditions 1–7
reviewer: "13"                       # Scientific Reviewer; authored none of the subject
reviewer_run: day002 (task D2-scientific-review)
date: 2026-12-02
verdict: accept-with-changes         # RT-E002 as an experiment; the claim "RT-H001 v1.1 not falsified" is NOT permitted as worded (finding S1)
task: D2-scientific-review
agent: "13"
run: day002
provider: claude-agent-tool
model: claude-opus-5-5
status: draft
claims_reviewed_by: null
---

# Review of RT-H001 v1.1 and RT-E002

Status: **draft for founder G4.** This review judges method, evidence and wording. It approves nothing.

**Verdict: accept-with-changes.**

- **RT-E002 is correctly pre-registered.** The ordering is anchored by the commit graph and by GitHub CI timestamps from a third party.
- **Both arms reproduce exactly.**
- **The added-file clause of RT-H001 v1.1 was not falsified.** The added-file clause says the default verifier rejects any release directory with a file the manifest does not list.
- **v1.1 as worded has a falsified clause.** Its second falsification clause ("accepts a trust root containing a published RFC 8032 test key") is **met** by a review probe. v0.1.1 refuses only the five §7.1 keys. It loads both RFC 8032 §7.2 (Ed25519ctx) published keys and accepts a release signed with their published secrets (S1).
- **Consequence.** "RT-H001 v1.1 not falsified" must not be stated without qualification. A narrower wording is permitted (last section).

## Claims under review

| # | Claim (verbatim or exact paraphrase) | Source | Author's label |
|---|---|---|---|
| R1 | v1.1 Statement: a verifier meeting (a)(b)(c) "will reject any release directory that differs — by an added, removed or modified file — from the file set in a manifest signed by a trusted key", assuming "a trust root that contains no published test key" | RT-H001 v1.1 | hypothesis |
| R2 | v1.1 is falsified if, with default options, the verifier "accepts any release directory that has an added, removed or modified file…; or accepts a trust root containing a published RFC 8032 test key; or if any RT-E001 locked row changes outcome" | RT-H001 v1.1 | falsification criterion |
| R3 | Locked predictions table (8 scenarios × 2 arms) | RT-E002.md | prediction |
| R4 | "pre-registered in RT-E002.md before any implementation change" | RT-H001 v1.1, commit 5f0bdc5 message | process claim |
| R5 | "all 43 predictions matched" (baseline); "43/43 predictions matched" (treatment) | commits baf352a, 4239c47 | observed |
| R6 | "trust roots containing RFC 8032 section 7.1 test public keys -> TRUST_ROOT_INVALID" | commit e961400, robottrust README | observed / design |

## Method check

### 1. Pre-registration: **Yes. The ordering is established. One provenance blemish has no effect on the outcome.**

| Commit (SHA-256, short) | Committer time (IST) | GitHub CI run created (UTC, third-party) | Contents |
|---|---|---|---|
| 5f0bdc5 | 17:01:31 | **11:31:36Z** (run 46872077222) | RT-E002.md (predictions), RT-H001 v1.1, approvals, brief |
| baf352a | 17:02:37 | 11:32:42Z (run 46872258472) | harness `run_experiment.py` and `results-baseline.json` |
| e961400 | 17:04:31 | no separate run (pushed together with 4239c47) | v0.1.1 code change |
| 4239c47 | 17:04:32 | 11:34:37Z (run 46872567419) | `results-treatment.json` |
| 684aeb3 | 17:05:30 | 11:35:35Z | RT-E001.md corrections |

All rows observed: `git log --format='%h %ci %s' -- <file>`, `git show --stat`, `gh api repos/…/actions/runs`.

- **Order.** RT-E002.md was first committed in 5f0bdc5. The harness, baseline results, code change and treatment results all live in descendant commits. The commit hashes chain the order. RT-E002.md has not been modified since 5f0bdc5.
- **The baseline run happened after the predictions were committed.** `results-baseline.json` records `git.commit = 5f0bdc5…` (a SHA-256 commit id, which cannot be known before that commit exists). The treatment run records `e961400…`, `dirty: false`.
- **Committer times are self-asserted.** The GitHub CI creation times are independent. They show the predictions were public at 11:31:36Z, 66 s before the baseline results were pushed.
- **PREDICTIONS dict = RT-E002.md table.** All 16 cells and all instance counts (1/20/5/5/5/1/3/3 = 43 rows; E2-5 compresses the 12 RT-E001 rows into one fingerprint check) agree. The harness's `ACCEPT` omits the table's `` `OK` ``. That is equivalent, because `VerifyResult.ok` is true only with reason `OK` (verify.py, V19).
- **Minor deviation.** RT-E002.md says results go to `experiments/RT-E002/results.json`. They went to `results-baseline.json` and `results-treatment.json`. This has no effect, but it should be noted in the record.
- **UNVERIFIED.** Nothing shows whether the harness or the v0.1.1 change was trial-run before 5f0bdc5. The v0.1.1 commit reports 380 passing tests, so that suite ran at some point before 17:04:31. This matters little here. The baseline predictions restate known observations (EV1-04, EV-002 S1). The treatment predictions are the design intent of a fix the same team wrote. They are therefore **low-risk predictions**, and RT-E002 is a conformance test of a fix, not a test of a risky conjecture.
- **Dirty baseline.** The committed baseline was produced from a working tree that was dirty relative to 5f0bdc5. The diff is not recorded, so it is UNVERIFIED whether the dirty files were only the harness and results or also the library. **The dirty state does not matter for the outcome.** My run from the clean commit baf352a (`dirty: false`, robottrust 0.1.0) gives the identical outcome fingerprint and identical inputs, expectations and verdicts on all 43 rows (§2). **It does matter for provenance.** The committed baseline JSON was not produced from any commit. The reproducible baseline is baf352a. Future harnesses should refuse to run on a dirty tree, or should record `git diff | sha256sum`.

### 2. Reproduction: **both arms reproduced exactly (observed).**

| Arm | Code | Command | Result |
|---|---|---|---|
| baseline | `git worktree add --detach /tmp/rt-base baf352a` (worktree since removed) | `PYTHONPATH=/tmp/rt-base/projects/robottrust/src python3 experiments/RT-E002/run_experiment.py --arm baseline --out /tmp/a13-ev004/baseline-repro.json` | exit 0, 43/43, fingerprint `b69e1c36b27c82bf…f63b` = committed; 0 row differences |
| treatment | HEAD 684aeb3 (library identical to e961400; `git diff e961400 HEAD` touches only RT-E001.md and the treatment results) | same with `--arm treatment --out /tmp/a13-ev004/treatment-repro.json` | exit 0, 43/43, fingerprint `cc74c611cc5bf2b4…f649` = committed; 0 row differences |

- **E2-5 (RT-E001 re-run inside each arm).** The fingerprint was `068f9bd1…191513` in both arms.
- **Separate check of EV-002 condition 3.** RT-E001 at public commit 398a5a5 gives `aggregate_sha256 = 3e0a7d2b…a030d` and fingerprint `068f9bd1…191513` (`/tmp/a13-ev004/rt-e001-398a5a5.json`).
- **Test suite at HEAD.** 380 passed, 1 skipped, 11 xfailed, which matches the e961400 commit message.
- **Environment.** Python 3.13.18, cryptography 50.0.1, Linux. The committed results were also produced on Linux.
- **Working tree.** It was not modified, and the committed results were not overwritten.

### 3. Is v1.1 a legitimate revision, and can it fail?

**Legitimate in form (observed).**
- It is dated 2026-12-02.
- v1.0 is kept verbatim. `git show 5f0bdc5 -- RT-H001.md` changes only the front-matter `status` and `experiment` and appends the revision.
- It cites findings committed earlier (EV-001 and EV-002 in 398a5a5).
- It was recorded before the fix and before any RT-E002 result.
- v1.0's RT-E001 result is not re-labelled as support for v1.1.

**Narrowing plus re-specification, not goal-shifting.**
- v1.1 narrows the claim: scope boundaries 1–6 remove what the mechanism does not cover.
- v1.1 also adds two obligations that v0.1.0 did not meet: reject added files by default, and refuse test keys. The team then implemented both.
- That is legitimate engineering, but it turns RT-H001 into a **design specification checked by a conformance test**. Results must be worded as "the fix behaves as specified", not as evidence for a conjecture.
- The overlap with v1.0 (removed and modified files) is what makes v1.1 more than a relabel.

**The falsification criterion can fail, and here it does.**
- The baseline arm is a working control. On v0.1.0, the same harness observes ACCEPT on all 25 added-file and package instances and on all 5 test-key trust roots. Clauses 1 and 2 therefore can trigger.
- **Clause 2 does trigger as worded (S1).** Probe `/tmp/a13-ev004/probes/probe_v011.py`, run against HEAD, observed:
  - RFC 8032 §7.2 public keys `dfc9425e…8292` (contexts foo/bar/foo2) and `0f1d1274…d772` (foo3) **load** as trust anchors in v0.1.1.
  - A release that adds `evil_node` and is re-signed with the **published** secret returns **ACCEPT** under default options.
  - I confirmed the key values by deriving each public key from the RFC's printed secret with pyca/cryptography (all 7 RFC 8032 key pairs match: `/tmp/a13-ev004/probes/rfc_keys.py`). The RFC is L-002 in the literature map; the §7.2 values were read on 2026-12-02 from https://www.rfc-editor.org/rfc/rfc8032 through a fetch tool.
- RT-E002 as pre-registered tested only §7.1 (E2-4), so the **pre-registered result is unaffected**. The **hypothesis as worded** is falsified on clause 2 by an exploratory, non-pre-registered probe.
- **Recommended handling.** Record clause 2 as falsified in `knowledge/failures/`. Extend `PUBLISHED_TEST_KEYS` (or the approach; see S1). Then pre-register and re-run.
- **Not acceptable.** Do **not** re-read "published RFC 8032 test key" as "§7.1 only" after the fact. That would be post-hoc narrowing in response to a counterexample.
- **Root cause.** The set of "published" keys is open-ended (other RFCs, Wycheproof, library docs). The Statement correctly treats "no published test key" as an **assumption**, but the falsification criterion turns it into a **verifier obligation**. The two parts of v1.1 contradict each other. A denylist is hygiene, not a provable property.

**Always-reject verifier excluded: yes, adequately for this purpose.**
- v1.1 and RT-E002 declare a treatment rejection of E2-V an invalid run (closes EV-002 S3).
- In addition, default-options ACCEPT was observed on 7 instances across 4 distinct trees: E2-V, E2-B1 ×3, and E2-B2 ×3 on different fixture seeds.
- Not measured: the false-reject rate on realistic install spaces, for example `__pycache__/*.pyc` created at runtime or logs written into the tree. Under strict-by-default these would be rejected. That is an operational validity question for deployment, not for this claim.

**Statement (c) does not describe v0.1.1 (S2).**
- (c) requires "no regular file, **directory entry** or link absent from the manifest".
- The manifest lists only files, so read literally every subdirectory is "absent" and (c) can never be satisfied.
- Read charitably, (c) forbids unlisted directories, but v0.1.1 **accepts** an empty unlisted directory at the root and nested (probe P2, P3: ACCEPT).
- This does not trigger the falsification criterion, which counts files only. It is a wording defect.

### 4. Are 20/5/5 randomised instances adequate?

- **For the pre-registered predictions: yes.** Each scenario is deterministic, and the instances vary name, depth (0–3), extension and size, as EV-002 S10 asked.
- **For the Statement's wording ("will reject *any* release directory…"): no number of random instances is adequate.**
  - The adversary chooses the input, so sampling from the harness's own generator gives no bound on adversarial inputs. Zero accepts in 25 draws bounds the per-draw accept rate under *that generator* at about 11% (95%, rule of three), which says nothing about worst-case input.
  - The universal claim rests on a code argument: `_strict_walk` rejects every non-directory entry that is not a listed regular file, except the manifest's and signature's own inodes (EV1-11). The random instances show only that names and depths do not matter.
  - Public wording must therefore say "all N instances tested" and give the argument separately.
- **Equivalence classes that RT-E002 did not cover.** I probed them once each at HEAD, default options:

  | Case | Result |
  |---|---|
  | unlisted file inside an existing listed directory (`firmware/evil_node`; E2-1 put depth > 0 files only in new directories) | REJECT `UNLISTED_FILE` |
  | hidden file | REJECT |
  | symlink | REJECT |
  | zero-byte file | REJECT |
  | modified listed file | REJECT `ARTIFACT_SIZE_MISMATCH` |
  | removed listed file | REJECT `ARTIFACT_MISSING` |
  | empty unlisted directory | **ACCEPT** (S2) |
  | setuid mode change | ACCEPT (excluded, EV1-10) |

  These are single exploratory instances, not pre-registered.
- **Removed and modified files under default options.** RT-E002 covers these only through E2-5, and RT-E001 calls the verifier with `strict=False` explicitly. Clause 1's "with the default options" is therefore met for those two classes only by code order (V17 runs before V18) and by my probes P7 and P8.
- **E2-4's five instances.** They are exhaustive over §7.1 only, not over "published RFC 8032 test keys" (S1).

**What RT-E002 does not show.**
- Changes during or after verification (EV1-07).
- Metadata changes (EV1-10).
- The hard-link exemption (EV1-11).
- Key compromise and revocation.
- Empty directories.
- Non-Linux filesystems, such as case-insensitive ones.
- The CLI path (RT-E002 calls the library only; the CLI default is covered by unit tests, not by the experiment).
- Real ROS 2 install spaces (the fixture is a synthetic 25-file tree).
- Operational false-reject rates.
- Anything about what a robot runs or does (C4, C5, C8).
- E2-B1 and E2-B2 **demonstrate** that cross-key substitution and freeze above the floor are accepted. Any public text must say so.

## Security check

| Item | Bearing |
|---|---|
| Trust-root configuration | The §7.1 denylist works. The §7.2 keys are not refused (S1). A denylist cannot be complete. Keep it as hygiene, and keep "no published key" as an assumption. |
| Unlisted entries | Files, symlinks and hidden files are rejected by default. Empty directories are accepted (S2). |
| Rollback, freeze, substitution | Shown accepted (E2-B1, E2-B2). Correctly outside v1.1's claim. |
| Verify-to-execute gap | Not tested. Excluded by v1.1. |
| Opt-out | `--allow-unlisted` or `strict=False` restores the v0.1.0 behaviour (E2-3). Any public claim must say "default options". |
| Overclaiming | See below. |

## Findings

| # | Severity | Finding | Evidence | Required change |
|---|---|---|---|---|
| S1 | **high** (claim) | v1.1 falsification clause 2 is met as worded. v0.1.1 accepts trust roots with the RFC 8032 §7.2 published keys, and a release forged with the published secret is ACCEPTED under default options. The pre-registered E2-4 (§7.1 only) is unaffected. | `/tmp/a13-ev004/probes/probe_v011.py` output P1; `rfc_keys.py` derivations; `crypto.PUBLISHED_TEST_KEYS` lists five §7.1 keys | Record clause 2 as falsified in `knowledge/failures/`. Do not re-read it as "§7.1 only" after the fact. Either add the §7.2 keys and pre-register a re-test, or in a dated v1.2 move "no published key" entirely into the assumptions and describe the denylist as hygiene. |
| S2 | medium (wording) | Statement (c), "no … directory entry … absent from the manifest", is unsatisfiable as written, and v0.1.1 accepts empty unlisted directories. | probes P2, P3 | Reword (c) to "no entry other than directories and the listed regular files", and list empty directories as not covered. Alternatively, reject them and test that. |
| S3 | medium (provenance) | The baseline JSON was produced on a dirty tree (`dirty: true`, diff not recorded). The outcome is unaffected (reproduced from clean baf352a). | `results-baseline.json` `git` field; §2 | Note in RT-E002.md that the reproducible baseline is baf352a. Optionally commit a clean re-run. In future, refuse dirty runs or record the diff hash. |
| S4 | low | The results file names deviate from the pre-registration. | RT-E002.md "Design" | Add a one-line deviation note. |
| S5 | medium (scope) | "Any" in R1 rests on a code argument, not on the 25 instances. Removed and modified files under default options are not directly exercised in RT-E002. | §4 | Public wording says "all N instances"; the code argument is labelled *argument*. A future pre-registration should add default-options removed and modified rows. |
| S6 | low | RT-E002 predictions are low-risk (a conformance test of the team's own fix). | §1 | Describe as "validates a fix", never as evidence for a conjecture. |

## Overclaiming check

| Location | Statement | Problem | Suggested wording |
|---|---|---|---|
| RT-H001 v1.1 Statement | "will reject any release directory that differs — by an added … file" | Universal. Rests on an argument. Empty directories accepted. | "…that contains a regular file, symlink or other non-directory entry not listed in the manifest, or lacks or alters a listed file (argument from the V17/V18 code; observed on all instances in RT-E002). Empty unlisted directories are not detected." |
| RT-H001 v1.1 falsification clause 2 | "a published RFC 8032 test key" | Met by §7.2 keys (S1) | See S1 |
| commit e961400; robottrust README "Changes in v0.1.1" | "Published test keys refused" | Only the five §7.1 keys | "The five RFC 8032 §7.1 test public keys are refused (other published keys, e.g. §7.2, are not)." |
| commit messages baf352a and 4239c47 | "43 predictions matched" | Accurate, but one of the 43 rows (E2-5) stands for 12 RT-E001 rows | Fine internally. In public, say "43 pre-registered rows (one aggregating the 12 RT-E001 outcomes)". |
| RT-E001.md Interpretation (still present at HEAD) | "Every tampering, **substitution**, missing-input and malformed-input case was rejected" | Now contradicted by RT-E002 E2-B1: substitution by another trusted key is ACCEPTED | EV-002's wording: "Each of the nine pre-registered reject scenarios (one instance each…) was rejected…" |

## Status of EV-002 conditions after today's commits (HEAD 684aeb3)

| # | Condition | Status | Evidence |
|---|---|---|---|
| 1 | Scope fixed first (dated revision) | **Met in form.** The content needs S1 and S2. | RT-H001 v1.1 in 5f0bdc5 |
| 2 | Exact public form ("not falsified (as scoped)" plus novelty plus non-guarantees) | **Partly met.** Drafts in `publications/social/` use the form. RT-E001.md (public) still says "Every tampering, substitution…", which RT-E002 now contradicts. | grep in publications/; RT-E001.md Interpretation |
| 3 | Clean commit with the code digest | **Met (observed).** 398a5a5 reproduces `3e0a7d2b…a030d` and `068f9bd1…`. Residual: RT-E001.md front-matter `git_commit: 41e2451…` names an object absent from this repository. | my run; `git cat-file -t 41e2451` fails |
| 4 | Record corrections (S2, S5, S6, S11 plus the RT-E001.md overclaim rows) | **Partly met.** S2, S5, S6 and S11 applied in 684aeb3. Not applied: "Every tampering, substitution…", "Test 4 is the scenario that matters most…" and the RFC 8032 citation (see 6). New S5 text states as fact that the brief was "pasted before any agent ran". This is the founder's statement (approvals.md), and should be attributed as such. | `git show 684aeb3` |
| 5 | Approval provenance | **Met, with a caveat.** approvals.md records 16:16:20Z and a quoted founder confirmation (16:59 IST). `runs/day001-live/{log.jsonl,approvals.json}` are tracked since 398a5a5. Caveat: the quote was transcribed by the coordinator session (commits carry the Claude co-author trailer), so the repository cannot show founder authorship. | approvals.md; `git ls-files runs/` |
| 6 | Citations (no RFC 8032 for EUF-CMA; no unmapped sources in public) | **Not met.** RT-E001.md still cites "(FIPS 180-4, RFC 8032)" for the properties. Brendel et al., Chalkias et al., speccheck, the NIST page, RFC 8259 and SP 800-107r1 are still absent from `literature-map.yaml`. The formal argument that cites them is now public. | grep |
| 7 | G1 hygiene before publication | **Not met, and G1 has already been exercised.** The repository is public (GitHub `visibility: public`, pushed 11:35:32Z). Still present: root README line 3 ("flagship… integrity attestation… infrastructure"); `projects/robottrust/README.md` line 5 ("306 tests… not yet independently reviewed"), line 15 and line 19; `research/agenda.md` lines 17, 130 and 151 ("not yet implemented"); `research/formal/rt-h001-security-argument.md` lines 15 and 248. The root README's "From a fresh clone… CI runs" is now accurate (CI green on 684aeb3). | grep; `gh api` |

## Verdict and conditions

**accept-with-changes** for RT-E002 as an experiment. The statement "RT-H001 v1.1 not falsified" is **not permitted**.

Conditions for the founder's G4 decision. All are required:

1. **S1 disclosed and handled.** Record that v1.1 clause 2, as worded, is falsified by the §7.2 keys (`knowledge/failures/`). Choose the remedy: (a) extend the denylist and pre-register a re-test, or (b) a dated v1.2 that makes "no published key" an assumption only. Do not re-interpret clause 2 after the fact.
2. **Public claims limited to the added-file clause.** Use the wording below, or narrower. It must include the novelty sentence, "default options", the opt-out, and the shown-accepted boundaries (E2-B1, E2-B2).
3. **S2 fixed.** Reword Statement (c), with a dated note, and list empty directories as not covered.
4. **Record notes in RT-E002.md:** the dirty baseline and its clean reproduction at baf352a (S3), the file-name deviation (S4), and this review as the reviewer pointer.
5. **RT-E001.md:** replace "Every tampering, substitution…" (contradicted by E2-B1), apply the remaining EV-002 rows, fix the `git_commit` front-matter, and attribute the brief-timing statement to the founder.
6. **EV-002 conditions 6 and 7 closed now.** The repository is already public, so these are corrections to published material, not pre-publication hygiene.

### Permitted public wording (if conditions 1–3 are met)

> In RT-E002, a pre-registered experiment (predictions committed and pushed before the harness, the results and the code change), RobotTrust v0.1.1 with default options rejected all 25 tested release directories containing an attacker-added file or ROS 2 package; v0.1.0 accepted all 25. It refused trust roots containing any of the five RFC 8032 §7.1 test keys, and left all 12 RT-E001 outcomes unchanged. Both arms were independently reproduced (EV-004). The added-file part of RT-H001 v1.1 is not falsified (as scoped). This validates a fix to an implementation of an established, TUF-subset mechanism; it is not a new finding. Not covered: empty directories, the `--allow-unlisted` opt-out, changes during or after verification, file metadata, replay or freeze of older releases and substitution by another trusted key (both shown accepted), key compromise, and anything about what a robot runs or does. Other published RFC 8032 keys (§7.2) are not yet refused [update when fixed].

Words that must not be used: "RT-H001 v1.1 supported", "proven", "secure", "any added file", "published test keys refused" (unqualified), "verified robot".

## Claims and evidence

| # | Claim | Label | Evidence / source |
|---|---|---|---|
| 1 | RT-E002.md was committed (5f0bdc5) before the harness and baseline (baf352a), the v0.1.1 change (e961400) and the treatment (4239c47) | observed | `git log`, `git show --stat`; GitHub CI run times 11:31:36Z / 11:32:42Z / 11:34:37Z |
| 2 | The baseline run happened after 5f0bdc5 existed | observed (inference from the embedded SHA-256 commit id) | `results-baseline.json` `git.commit` |
| 3 | PREDICTIONS dict equals the RT-E002.md table | observed | side-by-side reading |
| 4 | Both arms reproduce: identical fingerprints `b69e1c36…` and `cc74c611…`, 0 row differences | observed | `/tmp/a13-ev004/{baseline,treatment}-repro.json` (scratch; sha256 ae059a89…, d4adc51e…) |
| 5 | RT-E001 at 398a5a5: aggregate `3e0a7d2b…`, fingerprint `068f9bd1…` | observed | `/tmp/a13-ev004/rt-e001-398a5a5.json` |
| 6 | Suite at HEAD: 380 passed, 1 skipped, 11 xfailed | observed | `PYTHONPATH=src python3 -m pytest -q` |
| 7 | v0.1.1 loads the RFC 8032 §7.2 keys and accepts a release forged with their published secrets | observed (exploratory probe, not pre-registered) | `/tmp/a13-ev004/probes/probe_v011.py` P1 |
| 8 | The §7.2 key values are as printed in RFC 8032 | observed (derivation consistency) plus established source | `rfc_keys.py`; L-002 (rfc-editor.org, read via fetch tool 2026-12-02) |
| 9 | v0.1.1 accepts empty unlisted directories; rejects unlisted files in existing directories, hidden files, symlinks and zero-byte files; rejects modified and removed files under default options | observed (one instance each) | probe P2–P9 |
| 10 | v0.1.1 rejects every non-directory unlisted entry (except EV1-11) | argument (code reading of `_strict_walk`) | verify.py lines 216–229 |
| 11 | 25 random instances bound nothing about adversarial inputs | argument | §4 |
| 12 | The mechanism is a TUF-targets subset | established | L-010, L-011 (as in EV-002) |
| 13 | The repository is public; README and agenda overclaims remain | observed | `gh api repos/…` (`visibility: public`); grep line numbers above |

## Open questions for the founder

1. S1: will you record clause 2 as falsified as worded and choose remedy (a) or (b)? I recommend (b) plus extending the denylist as hygiene, because a complete list of "published" keys cannot exist.
2. Should empty unlisted directories be rejected (a code change and a new pre-registered row) or listed as not covered?
3. The repository went public before EV-002 conditions 6 and 7 were met. Do you want a dated correction note in the README when the fixes land?
4. Should the next pre-registration (for the S1 fix) include default-options removed and modified rows, a CLI-path row and an empty-directory row?
