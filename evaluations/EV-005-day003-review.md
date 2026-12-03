---
evaluation: EV-005
subject: every commit after 3a97140 (8261941..75bccfa) — RobotTrust v0.1.2 (denylist extension, boolean-only strict), robottrust.identity (machine identity statements) and tests/test_identity.py, RT-E003 (pre-registration, harness, both arms), RT-H001 v1.2, docs/threat-model.md, publications/drafts/what-a-signature-proves.md
reviewer: independent                # security + scientific method; authored none of the subject
reviewer_run: day003 (subagent session; this agent wrote no runs/<run-id>/log.jsonl record, so the caller must record the run)
date: 2026-12-03
verdict: accept-with-changes
task: D3-independent-review
agent: independent
run: day003
provider: claude-agent-tool
model: claude-opus-5-5
status: draft
claims_reviewed_by: null
---

# Review of Day 003: RobotTrust v0.1.2, machine identity statements, RT-E003 and RT-H001 v1.2

Status: **draft. Input for the founder at G4 and G1.** This review approves nothing.

**Verdict: accept-with-changes.**

- **v0.1.2's two fixes do what they say.** EV3-01 and the enumerated part of EV3-06 are fixed.
- **RT-E003 reproduces exactly in both arms.**
- **The new identity module has a key-binding gap.** Its threat-model entry states the binding, but the code does not have it (EV5-01, **high**).
- **The identity module has a key-role gap.** It shares the release trust root without key roles (EV5-02, medium).
- **The denylist still misses torsion-shifted encodings** of the keys it lists (EV5-03, low).
- **Documents need fixes before G1 use.** The threat model and the draft post overclaim in places (EV5-05, EV5-07).

## Scope and method

- **Reviewed:**
  - `git log 3a97140..HEAD` (7 commits) and `git diff 3a97140 HEAD` (19 files).
  - All of `crypto.py`, `verify.py`, `identity.py` and `canonical.py`, plus the changed parts of `cli.py`.
  - `tests/test_identity.py` and the diff to `tests/adversarial/test_adv_v011.py`.
  - `experiments/RT-E003/*`, RT-H001 v1.2, `docs/threat-model.md`, README "Changes in v0.1.2", `manifest-spec.md` §6.2 and §9, `founder/approvals.md`, and the draft post.
  - Prior reviews EV-003 and EV-004, and F-001.
- **Environment:** Python 3.13.18, pyca/cryptography 50.0.1, Linux (cloud workspace).
- **Targets:** KAV code, pytest `tmp_path` and the KAV fixture only. No network was used and no third-party system was tested.
- **RT-E003 reproduction:**
  - I ran `git worktree add --detach <scratch>/base 830786d` and `git worktree add --detach <scratch>/treat d055ab1`.
  - In each worktree, `git status --porcelain` was empty. I then ran `python3 experiments/RT-E003/run_experiment.py --arm baseline|treatment --out <scratch>/<arm>.json`.
  - I compared the outputs row by row with the committed JSON.
  - Both worktrees were removed afterwards (`git worktree list` shows only the main tree).
- **New attack tests:** `projects/robottrust/tests/adversarial/test_adv_v012.py` has 22 tests: 11 pass and 11 are `xfail(strict=True)`. I ran the file with `--runxfail`. All 11 xfails fail at their intended assertion: 7 × `DID NOT RAISE Reject`, 3 × `assert not True` on an OK result, and 1 list-equality failure ("Left contains 98 more items"). None fails in setup. No private key or seed is stored. The torsion forgery demonstration uses a fresh throwaway key.
- **No existing file was modified. Nothing was committed.**

**Observed test counts** (`cd projects/robottrust && python3 -m pytest -q -p no:cacheprovider`):

| Suite | Result |
|---|---|
| At 75bccfa, before this review | **430 passed, 1 skipped, 16 xfailed** |
| With `test_adv_v012.py` | **441 passed, 1 skipped, 27 xfailed** (identical in 3 consecutive runs) |
| `test_adv_v012.py` alone | 11 passed, 11 xfailed |

## Pre-registration and reproduction (RT-E003)

**Commit order (observed, `git show --stat`):**

| Commit | Time (+0530) | Content |
|---|---|---|
| 1ccfcb4 | 16:08:53 | RT-E003.md predictions + RT-H001 v1.2 |
| 830786d | 16:09:42 | harness only |
| 949eb94 | 16:09:53 | results-baseline.json only (records commit 830786d, robottrust 0.1.1) |
| d055ab1 | 16:10:39 | v0.1.2 code + tests + README/spec; touches no RT-E003 file |
| 2522382 | 16:10:50 | results-treatment.json (records d055ab1, robottrust 0.1.2) + a results section appended to RT-E003.md |

- `git diff 1ccfcb4 HEAD -- experiments/RT-E003/RT-E003.md` only adds lines after "Not tested here". The prediction table and the interpretation rules are unchanged (observed).
- `run_experiment.py` has exactly one commit, 830786d (observed). The harness was not edited after the baseline run.
- **Harness vs pre-registration:**
  - Row counts match: 1+2+7+5+20+4+2+2+20+5+5+5+1+3 = 82.
  - Every `PREDICTIONS` entry matches the .md table in meaning, though not verbatim. The harness encodes "ACCEPT `OK`" as `ACCEPT`, and "same as baseline" as an explicit list (EV5-11, info).
  - Scenarios are operationalised as described. "Default options" is a call with no `strict` argument (`Release.verify()`). E3-8b picks a non-empty file. E3-9 compares the RT-E001 fingerprint and exit code.
- **Reproduction (observed):**

| Arm | Commit | Matched | Fingerprint (mine) | Committed fingerprint | Row-level diff (input, expected, actual) |
|---|---|---|---|---|---|
| baseline | 830786d | 82/82 | `b74a3a38691895184aa9f498558922b4740d3f65c9fc663958f7a4c37f837d13` | identical | none |
| treatment | d055ab1 | 82/82 | `edfbf122f21f6da56965eeb8f8687e59d0c3a838ffc9d31785f7ad99d400e9f0` | identical | none |

In both arms E3-9 reported `RT-E001 re-run (exit 0); fingerprint 068f9bd1…1513`.

**What the commit graph does and does not show.** It shows the committed order. It does not show the order in which the work was done.

- The seven commits span 5 min 18 s, and the harness-to-baseline gap is 11 s (observed).
- The commits are unsigned (`%G?` = `N`, observed).
- The branch is `ahead 7` of `origin/main` (observed, `git status -sb`), so no third-party timestamp exists yet.
- RT-E002's ordering was anchored by GitHub CI timestamps (EV-004). RT-E003's is not (EV5-04).

## Security check summary

| Area | Result |
|---|---|
| EV3-01 (`strict` truthiness) | **Closed** (observed). `type(strict) is not bool` is the first statement of `verify_release` (verify.py:241–242), before any I/O. It rejects `None`, `0`, `0.0`, `""`, `b""`, `()`, `[]`, `"False"`, `1`, `"yes"` and a custom object whose `__bool__` returns False (`test_ev5_strict_rejects_every_non_bool`, `test_ev3_01_*`). `verify_release` is the only function that calls `_strict_walk` (grep). The CLI passes `strict=not args.allow_unlisted`, which is always a bool (cli.py:236). The experiment harnesses are the only other callers. EV3-02 (the opt-out is invisible, and `--strict --allow-unlisted` silently resolves to non-strict) remains open and deferred, as recorded. |
| EV3-06 (a) §7.2 keys, (b) −A | **Closed for the 14 enumerated encodings** (observed: RT-E003 E3-1/E3-2, `test_ev3_06_*`). Placement is unchanged and sound. The loader compares the decoded JSON string before the lowercase-hex rule (verify.py:146). The CLI compares the normalised raw key (cli.py:157) and re-runs the loader. `identity.verify_statement` goes through the same `load_trust_root` (identity.py:103; `test_published_key_trust_root_refused`). |
| Denylist completeness | **Not complete for the keys it lists:** ±A + T for T in E[8] gives 16 encodings per key, and the denylist holds 2 of them. 98 of 112 load (EV5-03). |
| identity: parse-before-verify | **Sound.** Ed25519 runs over `IDENTITY_PREFIX + data` (I5) before `strict_parse` (I6). `test_signature_checked_before_parsing` passes. |
| identity: canonicalisation | **Sound.** Byte equality with `canonical_bytes(obj)` is checked after parsing. Pretty-printed JSON and a trailing newline give `STATEMENT_MALFORMED` (`test_non_canonical_statement_rejected`, `test_ev5_identity_trailing_newline_is_malformed_after_signature`). |
| identity: cross-protocol (message level) | **Sound in both directions.** The prefixes are distinct, both 27 bytes, and neither is a prefix of the other. A manifest-prefixed signature gives `SIGNATURE_INVALID` as an identity signature (`test_manifest_signature_cannot_pose_as_identity`). An identity-prefixed signature gives `SIGNATURE_INVALID` as a manifest signature (`test_ev5_identity_signature_cannot_pose_as_manifest_signature`, new; it backs the docstring's "and the other way round"). |
| identity: key binding | **Statement key_id ↔ signer: sound** (I7, `test_statement_naming_another_key_rejected`). **machine_id ↔ key: absent** (EV5-01). **Key role (release vs identity): absent** (EV5-02). |
| identity: freshness | None, as documented (`test_replay_is_accepted_documented_limit`). `issued` is not checked against any clock. A year-9999 statement verifies (`test_ev5_identity_issued_is_not_checked_against_any_clock`), which is consistent with "informational only". |

## Findings

Severity scale as in EV-001 and EV-003:
- **Critical:** forgery under a correctly configured verifier.
- **High:** realistic compromise in the default configuration.
- **Medium:** needs a plausible misconfiguration, or is a documented-but-unmitigated gap.
- **Low:** limited impact.
- **Info:** positive or theoretical.

| ID | Severity | Finding | Evidence | Required change |
|---|---|---|---|---|
| EV5-01 | **high** (library-only draft; no deployed user) | **The identity check does not bind a machine_id to a key.** The trust root has no machine field (verify.py:142, entries are exactly `key_id, label, public_key`), and `verify_statement` compares `machine_id` only to the optional caller-supplied `expected_machine_id` (identity.py:134). Take a fleet trust root holding robot-001's key A and robot-002's key B. B signs `{"machine_id":"robot-001","key_id":<B>}` and gets **OK even with `expected_machine_id="robot-001"`**. The OK result's `details["machine_id"]` is whatever the signer chose. One compromised robot can therefore impersonate every other robot in the same trust root. This contradicts the threat model's §1 ("signed by a key the verifier already trusts **for that machine**", threat-model.md:18) and its §6 row "Claim to be robot X with another key → `KEY_UNTRUSTED`" (threat-model.md:60). That row holds only for an *untrusted* key, which is all `test_wrong_key_rejected` (test_identity.py:53) tests. The docstring's formal "What an OK proves" (identity.py:6–7) is accurate. The opening sentence (identity.py:4) and the README line (README.md:103, "I am machine X, and this is my key") invite the stronger reading. | `test_adv_v012.py::test_ev5_01_another_trusted_robot_cannot_claim_robot_001` (**xfail strict**). Probe output: `robot-002 key claims robot-001: OK {'machine_id': 'robot-001', …}` | Bind the identity in the verifier's own configuration, never in the signed statement. Either add a per-key `machine_id` to a separate identity trust root, or require `expected_key_id` and look the key up from a verifier-side machine→key map. Make the binding mandatory. Until then: (1) state in identity.py, the README and threat-model §1/§6 that "an OK says some trusted key made this claim; it does not say the key belongs to that machine"; (2) correct the §6 row to "untrusted key → `KEY_UNTRUSTED`; another trusted key → **OK (open, EV5-01)**"; (3) add a §7 row. |
| EV5-02 | medium (invited by the README) | **No key roles: release and identity keys are interchangeable within one trust root.** README.md:103 says identity statements use "the same trust root". `load_trust_root` gives every key every power. (a) A release-publisher key produces an OK identity statement for any machine. (b) A robot's identity key, which lives on a field device and is more exposed than a publisher key, signs a release manifest that `verify_release` **ACCEPTs** with default options. Domain separation stops signature reuse at the message level, but it cannot stop a key from signing a fresh message of the other kind. RT-H001 v1.2 assumption 2 says only that keys were "generated by its publisher". It does not say that every trusted key is authorised to sign releases. So (b) breaks the intent of the hypothesis without meeting any falsification clause. | `test_ev5_02_release_publisher_key_cannot_make_identity_statement`, `test_ev5_02_robot_identity_key_cannot_sign_a_release` (both **xfail strict**) | Either use separate trust-root schemas (`kav.robottrust.identityroot/1` vs `trustroot/1`), each refused by the other loader, or add a mandatory `role` per key. Until then, change README.md:103 to say "use a **separate** trust root file for robot keys; never put a robot key in a release trust root". Add a §7 threat-model row. Add an RT-H001 assumption, as a dated note or v1.3: "every key in the release trust root is a release-publisher key". |
| EV5-03 | low | **The denylist misses 98 of the 112 encodings that the 7 published secrets can sign under.** For any T in the 8-element torsion group E[8], whoever knows a can produce a pyca-accepted signature under A′ = A + T. They retry the nonce until k = H(R‖A′‖M) mod L ≡ 0 mod ord(T): an expected 2 tries for the order-2 point, 8 for order 8. Then [k]T = 0 and S = r + k·a verifies. The code comment "an exact-match denylist must hold both encodings" (crypto.py:130–131) therefore undercounts: there are 16 per key, not 2. These keys are the EV1-03 mixed-order keys, which `public_key_problem` does not detect (crypto.py:144–146). Technical impact is low. Copy-pasting a documentation key never yields A + T, so this needs someone who deliberately writes a crafted key into a trust root, which is outside the attacker model (threat-model §3), and RT-H001 v1.2 assumption 2 already covers it. The v1.2 implementation requirement ("refuses every key it enumerates") is met as worded. | `test_ev5_03_published_key_plus_order2_torsion_refused[*]` (7, **xfail strict**), `test_ev5_03_every_torsion_and_sign_variant_refused` (**xfail strict**, 98/112 load), `test_ev5_03_knowing_a_gives_accept_under_a_plus_order8_torsion` (passes: an ACCEPT under A + T8 with a fresh key; the probe needed 3 tries) | Close EV1-03 by rejecting any trust-root key with [L]A ≠ identity: one scalar multiplication, or compare against the canonical prime-order point. That closes all 98 variants and EV1-03 together. Otherwise reword crypto.py:130–131 and the README's "14 encodings" to "the 14 exact encodings; torsion-shifted forms are not covered (EV5-03)". |
| EV5-04 | low (method) | **RT-E003's ordering rests on local, unsigned commits made within 5 min 18 s, not yet pushed.** The commit DAG does show predictions → harness → baseline → code → treatment, and I verified that order. But commit order is not evidence of when the work was done: the v0.1.2 change could have been written before 1ccfcb4 and committed afterwards. RT-E002 had a third-party anchor (GitHub CI, EV-004). RT-E003 has none: the branch is `ahead 7` of `origin/main`. I found no sign that anything was out of order. Whether it was is an assumption either way. | `git show --stat` table above; `git log --format=%G?` → `N`; `git status -sb` → `ahead 7` | Push the pre-registration commit (and the CI run) before the harness and the code change. For RT-E003, add one sentence to RT-E003.md: "ordering evidenced by the local commit graph only". |
| EV5-05 | medium | **Threat model: rows not backed, rows missing, rows out of date.** (1) §1 item 2 and the §6 row at line 60: see EV5-01. (2) §7 has no row for "any trusted key may claim any machine" (EV5-01), for key-role confusion (EV5-02), or for mixed-order and torsion-shifted keys (EV1-03, still xfail in `test_adv_ed25519_keys.py`; EV5-03). §9 says every open finding has a §7 row, so these omissions break the document's own rule. (3) §8 (threat-model.md:80) says v0.1.2 has "the verifier remembering what it has seen (a stored floor) … only the first, optional". The verifier stores nothing: `min_release_seq` is supplied by the caller on each call (verify.py:239, 293–295). This is the EV1-06/EV3-09 overclaim in a new place. (4) §5 says "~1,300 lines of `robottrust` library code (`canonical`, `crypto`, `manifest`, `verify`, `identity`)". Those five files are 1,062 lines (`wc -l`). The 1,401 total includes `cli.py` and `__init__.py`, and `cli.py` is not in the TCB list even though it writes trust roots. (5) §6 row "Modify a listed file → `ARTIFACT_SIZE_MISMATCH` / …" cites RT-E003 E3-8b, which only exercises the digest code. The size code is covered by RT-E001 and unit tests, so this is acceptable. The other §6 rows match their cited evidence (checked against RT-E001.md rows 2–6 and RT-E003 E3-1..E3-3, E3-7, E3-8). | threat-model.md lines cited; `wc -l src/robottrust/{canonical,crypto,manifest,verify,identity}.py` → 1062 total | Apply (1)–(4). For §8: "v0.1.2 has none of these built in. A caller may pass a floor (`min_release_seq`) that it stores itself." |
| EV5-06 | low | **identity.py: layering and small inconsistencies.** (a) identity.py imports `manifest.signature_file_bytes` (the publisher side, line 31) and a private helper `verify._read_capped` (line 32) into a module that is also a verifier. That breaks the module-map rule "the verifier carries no builder/signer" (`__init__.py:12`), and the module map does not list identity.py. (b) A statement path that is a directory gives `STATEMENT_MISSING` (identity.py:107 catches every `OSError`), but a signature path that is a directory gives `IO_ERROR` (only `FileNotFoundError` is mapped). Both fail closed, but the reason codes are inconsistent (observed in probe). (c) "can never verify" (identity.py:18) rests on Ed25519 EUF-CMA. Label it as an assumption, not a property. | identity.py:18, 31–32, 105–113; `__init__.py:7–12`; probe: `dir as statement: STATEMENT_MISSING`, `sig path is dir: IO_ERROR` | Split identity signing and verifying, or move `signature_file_bytes` to a neutral module. Update the module map. Map `IsADirectoryError` / `PermissionError` the same way for both files. |
| EV5-07 | medium (G1 draft) | **The draft post overclaims in two places.** (1) Line 13: "In our tests, RobotTrust rejected every change we tried: a modified file, a removed file, an added file…". The repository's own tests record accepted changes: a listed file renamed-over between V17 and V18 gives OK (EV3-07 xfail); an added empty directory gives OK (RT-E003 E3-B, scope boundary 7); mode-bit changes are not covered (EV1-10 xfail); and an old release replays (RT-E001 test 10). (2) Line 23: "It proves the statement came from a trusted key". True, but read with "I am robot-001" it implies a binding that does not exist (EV5-01). Line 17 ("a counter the verifier remembers … We haven't built that yet") is accurate, but it contradicts the threat model §8 wording (EV5-05 (3)). Correct one of them so the two agree. The rest is backed: line 15 matches EV-003 EV3-06, EV-004 S1 and F-001, and the TUF line matches `founder/approvals.md` (2026-12-03, python-tuf). | publications/drafts/what-a-signature-proves.md:13, 17, 23 | Line 13: "In our pre-registered experiments, RobotTrust rejected every added, removed and modified file we tried. Changes made while it is verifying, empty folders and file permissions are not covered yet." Line 23: add "…from a key we trust. It does not yet prove that the key belongs to robot-001, and it says nothing about when." |
| EV5-08 | low | **Stale documents.** `manifest-spec.md:287` still says "C1 Machine identity: Not addressed", while the threat model now lists identity as "C1, first step". The README status line (README.md:5: "306 tests pass … not yet independently reviewed") is unchanged since 2026-12-01 (EV3-09 carry-over); the observed count is 430/1/16 before this review. The `__init__.py` module map omits identity.py. | file:line cited | Update all three. |
| EV5-09 | low (G4 process) | **A hypothesis-status sentence is written against text the founder has not read.** RT-H001 v1.2 says it "awaits the founder's read (G4) before any public use" (RT-H001.md:87). RT-E003.md:77 nonetheless states "RT-H001 v1.2: not falsified (as scoped)". It is labelled "coordinator; pending independent review", so this is acceptable as a draft. This review confirms the numbers behind it. | RT-H001.md:87; RT-E003.md:74–81 | Keep the sentence marked draft until the founder signs v1.2 (G4), and record the signature in `founder/approvals.md`. |
| EV5-10 | info (positive) | **v0.1.2 code changes are minimal and correct.** The diff touches only the denylist set, an error message and the bool check. No regression: all 430 pre-existing tests still pass, and the RT-E001 fingerprint is unchanged in both RT-E003 arms. The identity verifier order (I1–I8) is fail-closed, checks the signature before parsing, enforces canonical form and checks the key_id binding. | Test counts above; RT-E003 E3-9 | None. |
| EV5-11 | info | **RT-E003 operationalisation.** Predictions are faithful but not byte-verbatim (encoding only). The predictions were near-certain conformance checks written by the author of the fix. RT-E003.md:81 already says so ("validates a fix"). E3-2 operationalises "sign-flipped" exactly as the denylist defines it, so it cannot detect EV5-03 by design. That is in line with "Not tested here: any other published key". | run_experiment.py:60–75 vs RT-E003.md:29–44 | None required. In the next experiment, pre-register the torsion variants (EV5-03) if the denylist or the EV1-03 check changes. |

## RT-H001 v1.2 coherence

- **Statement, assumptions, scope and falsification are consistent with each other and with the code.**
  - Statement (c) "no regular file, symlink or other non-directory entry absent from the manifest" matches `_strict_walk` (verify.py:226–230), which rejects every non-directory that is not listed.
  - Scope boundary 7 matches E3-B.
  - The falsification criteria cover added non-directory entries, removed files and modified files, and those are what E3-7a/b and E3-8a/b test.
- **The move of "no published key" into the assumptions is handled honestly.** v1.1 clause 2 stays recorded as falsified (RT-H001.md:79, 87). The denylist is called hygiene everywhere it appears (crypto.py:109, README.md:100, manifest-spec.md:169, threat-model.md:40).
- **The price of the move is that v1.2 has no risky prediction left.** Every v1.2 clause concerns the team's own fix of a known gap. RT-E003 says so itself (RT-E003.md:81).
- **One gap:** assumption 2 does not say which keys may sign releases. Once identity keys can share the trust root (EV5-02), that needs saying.
- **EV5-03 does not falsify v1.2.** A torsion-shifted published key has a published secret, so assumption 2 already excludes it.

## Overclaiming check

| Location | Statement | Assessment | Suggested wording |
|---|---|---|---|
| README.md:100 | "the sign-flipped encoding (−A) of every listed key: 14 encodings in all" | Accurate as a count of exact encodings. Read with "more published keys refused", it suggests the listed keys are now fully refused, which is false (EV5-03). | "…14 exact encodings; torsion-shifted forms of the same keys still load (EV5-03, EV1-03)." |
| README.md:101 | "the library now refuses any non-boolean" | Accurate (observed). | — |
| README.md:103 | "signs and verifies 'I am machine X, and this is my key' with the same trust root" | **Overclaim plus unsafe advice:** there is no machine↔key binding (EV5-01), and sharing the trust root creates role confusion (EV5-02). | "…verifies that *some* key in the trust root signed a claim to be machine X. It does not check that the key belongs to X (EV5-01). Use a separate trust root for robot keys (EV5-02)." |
| identity.py:3–4 | "a verifier that already trusts the robot's public key checks it" | Implies a per-robot binding that the code lacks. | "…a verifier that trusts a set of keys checks that one of them signed it." |
| identity.py:17–19 | "a manifest signature can never verify as an identity statement, and the other way round" | Correct under the EUF-CMA assumption; now tested in both directions. | Add "(assuming Ed25519 unforgeability)". |
| threat-model.md:18, 60 | "a key the verifier already trusts for that machine"; "Claim to be robot X with another key → KEY_UNTRUSTED" | **Not backed** (EV5-01). | See EV5-01. |
| threat-model.md:80 | "the verifier remembering … (a stored floor) … v0.1.2 has only the first" | **Overclaim** (EV5-05 (3)). | See EV5-05. |
| RT-E003.md:77–79 | "not falsified (as scoped)", "Denylist requirement met for the 14 encodings it enumerates", "EV3-01 fixed" | Accurate and reproduced. Draft status pending G4 (EV5-09). | — |
| what-a-signature-proves.md:13, 23 | "rejected every change we tried"; "proves the statement came from a trusted key" | **Overclaim** (EV5-07). | See EV5-07. |

## Verdict and conditions

**accept-with-changes.**

- **Accepted as they stand:**
  - The v0.1.2 code changes (the EV3-01 and EV3-06 fixes as enumerated).
  - RT-E003 as an experiment. Its pre-registration order is visible in the commit graph and both arms reproduce exactly.
  - The statement "RT-H001 v1.2 not falsified (as scoped) by RT-E003", once the founder has signed v1.2.
- **Not accepted yet:** the machine-identity claims.

Conditions:

1. **Before any claim about machine identity, in the threat model, README, post or any G1 use:**
   - Fix the overclaiming wording for EV5-01 and EV5-02.
   - Then either implement a verifier-side machine↔key binding and separate key roles, or record both as open §7 rows.
   - The three EV5-01/02 strict-xfail tests are the acceptance tests.
2. **Threat model:** apply EV5-05 (1)–(4), so that §6 rows are backed and every open finding has a §7 row, as §9 requires.
3. **Draft post:** apply the EV5-07 wording before G1.
4. **EV5-03:** either close EV1-03 (reject keys with a torsion component), which also closes all 98 variants, or reword the "14 encodings" text. The 8 EV5-03 strict-xfail tests are the acceptance tests.
5. **EV5-04:** from the next experiment on, push the pre-registration commit before the harness and the code change. Note the RT-E003 limitation in RT-E003.md.
6. EV5-06 and EV5-08 are housekeeping. EV5-09 needs a founder signature.

## Claims and evidence

| # | Claim | Label | Evidence |
|---|---|---|---|
| 1 | Suite: 430/1/16 before this review, 441/1/27 with `test_adv_v012.py` (3 runs) | observed | `python3 -m pytest -q -p no:cacheprovider`, 2026-12-03 |
| 2 | Both RT-E003 arms reproduce: 82/82, fingerprints `b74a3a38…7d13` and `edfbf122…e9f0`, no row-level differences | observed | worktrees at 830786d and d055ab1, clean trees |
| 3 | Predictions committed before the harness, the baseline, the code change and the treatment run, in commit order | observed | `git show --stat` of each commit |
| 4 | …and authored in that temporal order | assumption | no external timestamp (EV5-04) |
| 5 | A second trusted key gets OK for another machine's identity, even with `expected_machine_id` | observed | `test_ev5_01_*` |
| 6 | A robot key in the release trust root gets ACCEPT on a release; a publisher key gets OK on an identity statement | observed | `test_ev5_02_*` |
| 7 | 98 of the 112 encodings ±A + T of the 7 listed keys load as trust anchors | observed | `test_ev5_03_every_torsion_and_sign_variant_refused` (xfail), probe output "112 loads: 98" |
| 8 | Knowing a gives an ACCEPT under A + T8 (pyca/OpenSSL, cofactorless check) | observed (fresh key) + established (Ed25519 group structure, RFC 8032 §5.1) | `test_ev5_03_knowing_a_gives_accept_under_a_plus_order8_torsion` |
| 9 | Identity signatures are domain-separated from manifest signatures in both directions | observed (tests) + assumption (EUF-CMA) | `test_manifest_signature_cannot_pose_as_identity`, `test_ev5_identity_signature_cannot_pose_as_manifest_signature` |
| 10 | Every non-bool `strict` value raises `UsageError`; the CLI always passes a bool | observed | `test_ev5_strict_rejects_every_non_bool`, cli.py:236 |
| 11 | The five library modules named in threat-model §5 total 1,062 lines | observed | `wc -l` |

## Notes for the main session

- **Memory:** nothing in memory was read or used for this review.
- **Possibly worth recording:** RT-E003 is the first experiment whose ordering has no third-party anchor (EV5-04). Source: this review's `git status -sb` observation.

---

## Addendum: re-check of the EV5-01 fix (commit e163272), same reviewer, 2026-12-03

- **EV5-01: closed** as worded. Another trusted robot's key claiming robot-001 now gets `MACHINE_MISMATCH`, with or without `expected_machine_id` (observed).
- **EV5-12 (medium, new):** the label became a security binding without rules. (a) Two keys with the same label loaded; (b) the spec (§6.2) still called the label free text; (c) the CLI defaults a label to the `.pub` file stem, so `robottrust-signing` or `--name robot-001` can become an identity grant. Impact is limited by the attacker model (the attacker cannot edit the trust root), but labelling mistakes become identity grants. Required: a dedicated identity trust-root schema, or document the meaning and refuse duplicates.
- **Over-claims in e163272:** "EV5-02 identity side closed" holds only while no publisher key carries a machine name as its label (observed counterexample in a shared trust root); the draft post's "that is fixed" needs the same condition; the README cited EV-005 for a commit EV-005 had not reviewed.

**Coordinator response (next commit):** duplicate labels for one machine_id are refused by the identity verifier (`MACHINE_MISMATCH`, new test); the three wordings are corrected; EV5-12 stays **open** in the threat model §7 until a dedicated identity trust-root schema exists (planned with week 2 / v0.2).

