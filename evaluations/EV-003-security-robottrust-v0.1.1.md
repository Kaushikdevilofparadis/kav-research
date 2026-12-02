---
evaluation: EV-003
subject: RobotTrust v0.1.1, commit e961400 (diff baf352a..e961400 -- projects/robottrust), plus the callers and documents that depend on its defaults (RT-E001 and RT-E002 harnesses, README "Changes in v0.1.1", RT-H001 v1.1)
reviewer: "11"                       # Adversarial Security Researcher; authored none of the subject
reviewer_run: day002 (task D2-security-review)
date: 2026-12-02
verdict: accept-with-changes
task: D2-security-review
agent: "11"
run: day002 (subagent session; this agent wrote no runs/<run-id>/log.jsonl record, so the caller must record the run)
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# Review of RobotTrust v0.1.1: strict by default and the published-test-key denylist

Status: **draft, G4**. This is input for the founder. It does not support or falsify RT-H001 v1.1 by itself. Finding EV3-06 bears on the wording of the v1.1 falsification criterion, and the founder has to rule on it.

## Scope and method

- **Reviewed:** `git show e961400`, `git diff baf352a e961400 -- projects/robottrust`, the whole of `src/robottrust/verify.py`, `cli.py`, `crypto.py` and `manifest.py`, the RT-E001 and RT-E002 harnesses, `experiments/RT-E002/results-treatment.json`, RT-H001 v1.1, and README "Changes in v0.1.1". I also grepped the whole repository for `strict` and `verify_release` to find every caller.
- **Environment:** Python 3.13.18, pyca/cryptography 50.0.1, Linux, uid 0, `ulimit -n` 20000.
- **Targets:** KAV-owned code, the KAV fixture (`experiments/fixtures/generate_fixture.py`) and pytest `tmp_path` only. I fetched the RFC 8032 text once to check the §7.2 key values. No third-party system was tested.
- **New attack tests:** `projects/robottrust/tests/adversarial/test_adv_v011.py` (25 tests: 13 pass, 12 `xfail(strict=True)`). I ran every xfail with `--runxfail` and confirmed it fails at the intended assertion, not during setup. No private key or seed is stored: the §7.2 keys appear as public keys only, and the negation forgery uses a fresh throwaway key.
- **No library code was modified.**

**Observed test counts** (2026-12-02, `cd projects/robottrust && PYTHONPATH=src python3 -m pytest -q`):

| Suite | Result |
|---|---|
| Full suite, before this review (e961400 as committed) | 380 passed, 1 skipped, 11 xfailed |
| Full suite, with `test_adv_v011.py` | **393 passed, 1 skipped, 23 xfailed** (same in 3 consecutive runs) |
| `tests/adversarial/` | 87 passed, 23 xfailed |
| Remaining EV-001 xfails | 11 (EV1-03, EV1-05 ×2, EV1-06 ×2, EV1-07 ×2, EV1-10, EV1-11, EV1-14, EV1-15) |

## Claims under review

| Claim | Source | Author's label |
|---|---|---|
| "`verify` now rejects any file in the release directory that the manifest does not list (`UNLISTED_FILE`)" | README "Changes in v0.1.1" | (doc claim) |
| "`--strict` is kept and is a no-op; `--allow-unlisted` (library: `strict=False`) is the explicit opt-out" | README "Changes in v0.1.1" | (doc claim) |
| "A trust root containing any RFC 8032 §7.1 test public key is `TRUST_ROOT_INVALID`, and `robottrust trust-root` refuses to write one" | README "Changes in v0.1.1" | (doc claim) |
| "EV1-04, EV1-08 and the EV1-07 mid-verification swap no longer xfail" | commit message e961400 | observed (by author) |
| Statement (c): "the release directory contains no regular file, directory entry or link absent from the manifest" | RT-H001 v1.1 | hypothesis |
| v1.1 is falsified if the verifier "accepts a trust root containing a published RFC 8032 test key" | RT-H001 v1.1 | pre-registered criterion |
| C2 is "Addressed … for unlisted files by default since v0.1.1 (strict walk)" | spec §9 | (design claim) |

## Method check

- **Pre-registration.** RT-E002 was committed in `5f0bdc5` before the treatment commit, and `results-treatment.json` records commit e961400 with `dirty: false` and 43/43 matches. Good.
- **Operationalisation is narrower than the criterion, in two places.** (1) RT-E002 E2-4 tests only the five §7.1 keys, but the v1.1 criterion says "a published RFC 8032 test key" (EV3-06). (2) E2-1 and E2-2 add only regular files, but Statement (c) also covers "directory entry" (EV3-05). This repeats the v1.0 pattern that EV-001 flagged.
- **Harness provenance.** Re-run on v0.1.1, the RT-E001 harness writes `strict=False` into every `operation` field, but it actually runs with the new default `strict=True` (EV3-03). The outcome fingerprint is unaffected: I re-ran it and got `068f9bd1…1513`, 11/11 locked rows, matching RT-E002 E2-5.

## Security check summary

| Area | Result |
|---|---|
| EV1-04 (unlisted files), default library call and CLI | **Closed** (observed). Residual low findings: EV3-01, EV3-02, EV3-05 |
| Other entry points | No other production caller exists. The orchestrator, `kavos` and the docs do not call `verify_release`. The RT-E001 harness uses the default but records `strict=False` (EV3-03). The demo script, `x-posts.md` and `commercial/offer.md` are stale (EV3-09) |
| False rejects from strict by default | No false reject for empty directories, `.keep` files listed at build time, or an in-root manifest/signature. False reject for run-time `__pycache__` and for a manifest kept in-root while a different copy is verified (EV3-04). Symlink-install trees were already refused by the builder |
| DoS from the walk | Linear cost. Too-deep trees fail closed (EV3-08) |
| EV1-08 denylist placement | Cannot be bypassed by upper-case hex, whitespace or a `\u` escape, on either the loader path or the CLI path. **Incomplete:** RFC 8032 §7.2 keys and the negations of listed keys pass (EV3-06). Treat it as defence in depth only |
| EV1-07 (verify-to-execute gap) | **Still open.** The converted test passes only because its race fires before V18 (EV3-07) |
| Canonicalization, path traversal, crypto core | Unchanged by the diff. EV-001 tests still pass |
| Rollback, substitution, revocation | Unchanged and open (EV1-05, EV1-06, EV1-09) |

## Findings

Severity scale as in EV-001. Critical: forgery under a correctly configured verifier. High: realistic compromise in the default configuration. Medium: needs a plausible misconfiguration, or is a documented-but-unmitigated gap. Low: limited impact. Info: positive or theoretical.

| ID | Severity | Finding | Evidence | Required change |
|---|---|---|---|---|
| EV3-01 | low | The library tests `strict` for **truthiness**. `strict=None`, `0`, `""` and `[]` all silently switch off the walk and ACCEPT an added backdoor. The realistic trigger is a wrapper that passes `strict=cfg.get("strict")` or keeps a v0.1.0-era `args.strict` that defaults to `None`. `min_release_seq` gets a type check; `strict` does not. | `test_adv_v011.py::test_ev3_01_non_bool_strict_does_not_silently_disable_the_walk[*]` (4, **xfail strict**) | `if type(strict) is not bool: raise UsageError(...)` in `verify_release`. The README should then say "`strict=False` (exactly) is the only opt-out". |
| EV3-02 | low | **The opt-out is invisible.** An ACCEPT under `--allow-unlisted` or `strict=False` is byte-identical to a strict ACCEPT: same JSON, nothing on stderr. Anyone reading a logged verdict cannot tell which guarantee was checked. EV1-04's required change asked for an opt-out "whose output names the risk", and that part is not done. Also, `--strict --allow-unlisted` together is accepted silently and resolves to **non-strict**. | `test_ev3_02_opt_out_is_visible_in_the_cli_output`, `test_ev3_02_contradictory_flags_are_a_usage_error` (both **xfail strict**) | Add `"strict": true/false` to the §7.3 result object (or put the mode in `detail`), and print a stderr warning when the walk is off. Make `--strict` with `--allow-unlisted` a usage error (exit 2). |
| EV3-03 | low | **Record integrity.** `experiments/RT-E001/run_experiment.py::operation_string` hard-codes `{"strict": False, **opts}`, but `Release.verify` passes no `strict`. Under v0.1.1 every re-run (including RT-E002 E2-5) therefore records `strict=False` for calls that ran strict. Outcomes are unchanged, but the record misstates the call. | `test_ev3_03_rt_e001_harness_records_the_mode_it_actually_ran` (**xfail strict**); re-run output `/tmp/rte001-v011.json` (not kept) | Build the operation string from the effective arguments (`inspect.signature(verify_release)` defaults merged with `opts`), or pass `strict` explicitly. Note in RT-E002 that E2-5 ran RT-E001 under the strict default. |
| EV3-04 | low (operational) | **The opt-out is all or nothing.** Strict by default rejects a deployed release after normal operation. Running the fixture's Python node once writes `__pycache__/*.pyc` into the install space, and re-verification then fails with `UNLISTED_FILE`. A manifest kept inside the root while CI verifies a separately downloaded copy of the same bytes also fails (different inode). The only remedy offered is `--allow-unlisted`, which reopens EV1-04 entirely. This creates pressure to disable the control. Not false rejects: empty directories, `.keep` files listed at build time, and an in-root manifest/signature verified in place, including after a copy that gives them new inodes. Symlink-install trees are refused by the **builder** (pre-existing, so nothing new here). | `test_ev3_q2_python_bytecode_written_at_run_time_rejects`, `test_ev3_q2_in_root_manifest_but_verifier_given_another_copy_rejects`, `test_ev3_q2_manifest_and_signature_inside_root_accept`, `test_ev3_q2_symlink_install_tree_cannot_even_be_signed` (all pass, documenting behaviour) | Document that verification targets an immutable staging copy before install, or a read-only install, or a tree run with `PYTHONDONTWRITEBYTECODE=1`. If a narrower opt-out is ever added, it must be a signed, publisher-side ignore list inside the manifest, never a verifier-side glob, and it must be reviewed before use. |
| EV3-05 | low | **Unlisted empty directories are accepted**, as spec §7.2 permits. RT-H001 v1.1 Statement (c) says the directory holds no "directory entry … absent from the manifest". The manifest lists no directories, so every added empty directory contradicts that wording. Impact is small but real. An empty `evil_ns/` in `site-packages` becomes importable as a PEP 420 namespace package (observed), so code that probes `import X` changes behaviour. An ament-index-shaped directory is also accepted; whether ament tooling enumerates directory entries there is **UNVERIFIED** (ament_index source not checked). | `test_ev3_05_unlisted_empty_directories_are_accepted` (passes, documents behaviour) | Either narrow v1.1 (c) to "no regular file, symlink or special file absent from the manifest; unlisted empty directories are permitted", or reject directories that are not a prefix of a listed path. A wording change is the minimum. |
| EV3-06 | **medium** (technical impact low; pre-registration impact) | **The denylist is incomplete and easy to evade. It is defence in depth, not a control.** (a) RFC 8032 **§7.2** (Ed25519ctx) prints secret and public keys `dfc9425e…8292` and `0f1d1274…d772`. pyca derives exactly these **pure** Ed25519 public keys from the printed secrets (observed off-repo), so anyone can sign as them. Both load as trust roots. (b) Flipping the x sign bit of a listed key (−A) evades the exact-encoding match, and the holder of A's private half signs as −A with scalar −a. I demonstrated this end to end with a fresh key: ACCEPT under −A. The −TEST 1 trust root loads. (c) Any other published seed (the all-zero seed, other libraries' test vectors) is not covered and cannot all be listed. **Placement is sound:** the loader check runs on the decoded JSON string, after which the lowercase-hex rule rejects upper-case or padded variants. A `d…` spelling is still caught. The CLI compares the normalised raw key. Both paths go through `load_trust_root`. **Claims impact:** RT-H001 v1.1's falsification criterion says "accepts a trust root containing a published RFC 8032 test key", not "§7.1". On the literal wording, (a) meets that criterion. RT-E002 tested only §7.1. Whether this counts as falsification or as a wording defect is a **G4 founder decision**; I do not declare it. | `test_ev3_06_rfc8032_section_7_2_keys_refused[*]` (2), `test_ev3_06_negated_published_key_refused` (all **xfail strict**); `test_ev3_06_knowing_a_gives_accept_under_minus_a` (passes, demonstrates the principle); `test_ev3_q3_uppercase_whitespace_and_escaped_forms_still_refused` (passes, placement closed) | (1) Add the two §7.2 keys and the negations of all listed keys to `PUBLISHED_TEST_KEYS`. (2) Label it in code, spec §6.2 and README as "defence in depth against copy-paste of documentation keys; not a security control". (3) The real controls are provenance: only `robottrust keygen` keys, key_id confirmed out of band. (4) Founder rules on the v1.1 criterion. Either amend it to "§7.1" with a dated note, or count (a). If it is amended, add §7.2 to RT-E002's successor rather than editing RT-E002. |
| EV3-07 | medium (EV1-07 carried over) | **The converted EV1-07 test is coincidental to its race placement.** `test_ev1_07_directory_swap_during_verification` now passes only because its swap fires during V17 and the V18 walk, which runs later, sees the symlink. Any change after the walk has passed the relevant entry still returns **OK** while the path names attacker bytes. (a) A same-name `rename()` of a listed file after it was hashed and before V18: the walk sees a listed regular file and returns OK. (b) The same directory→symlink swap fired when the walk reaches `share/`, after `config/`: OK. (c) Control: the original swap with `strict=False` gives OK again. The walk checks **names**, never re-binds them to the bytes that were hashed. What stays open is everything in EV1-07: any change after V17 hashes an entry (rename-over, rewrite through a hard link, swap after the walk) and everything after `verify()` returns. RT-H001 v1.1 scope boundary 1 already excludes this, so it is not a v1.1 falsification, but the commit message's "no longer xfail" must not be read as a fix. | `test_ev3_07_rename_over_listed_file_between_v17_and_v18`, `test_ev3_07_directory_swap_after_walk_passed_it` (both **xfail strict**); `test_ev3_07_the_converted_test_only_passes_because_its_race_precedes_v18` (passes) | As EV1-07: install from held fds into a verifier-owned destination. Re-word the comment on the converted test to "passes only because the race precedes V18; EV1-07 open", or restore it as xfail with a race placed after V18. |
| EV3-08 | info (positive) | **DoS from the walk is bounded.** 100 000 unlisted empty directories take 1.79 s and are accepted (about 18 µs each, 12 MB peak Python memory). 100 000 unlisted files in one listed directory are rejected in 0.27 s. A 1 200-deep chain gives `RecursionError` → `IO_ERROR`, which fails closed. The walk runs after hashing, so it adds no hashing work. An attacker with write access can already force a reject by deleting a file, so strict mode gives no new reject capability. | `test_ev3_q2_many_empty_dirs_cost_linear_time_then_accept`, `test_ev3_q2_deep_tree_fails_closed`; timing script `/tmp/ev3/dos.py` (not kept) | None. Optionally cap walk entries or depth and return a distinct reason code. |
| EV3-09 | low | **Stale or overclaiming documents after the change.** See the overclaiming check below. | Document review | Apply the wording below before any G1 use. |

## Status of each EV-001 finding after e961400

| EV1 | Severity (EV-001) | Status now | Evidence |
|---|---|---|---|
| 01 | info + | Unchanged; holds | `test_ev1_01_*` pass |
| 02 | info + | Unchanged; holds | `test_ev1_02_*` pass |
| 03 | low | **Open** (mixed-order keys) | xfail |
| 04 | high | **Closed for the default library call and the CLI.** Residuals EV3-01, 02, 04, 05 (all low) | `test_ev1_04_*` passes; `test_ev3_q1_*` |
| 05 | medium | **Open**, and not touched by the diff. `--release-id` is still optional and there is no multi-key warning | 2 xfails |
| 06 | medium | **Open.** README still says "does not prove freshness unless you pass `--min-sequence`" | 2 xfails |
| 07 | medium | **Open.** One test was converted for a reason unrelated to a fix (EV3-07) | 2 EV1 xfails + 2 EV3 xfails |
| 08 | medium | **Partly closed.** The spec example key is replaced and the §7.1 keys are refused on both paths. The denylist is incomplete (EV3-06) | `test_ev1_08_*` pass; EV3-06 xfails |
| 09 | medium | Open (no revocation, threshold or expiry), as documented | passing documentation tests |
| 10 | low | Open | xfail |
| 11 | low | **Open, and now on the default path.** The inode exemption runs in every default verification | xfail |
| 12 | info + | Holds | 37 pass |
| 13 | info | Unchanged (rule (c) not case-folded) | passes |
| 14 | low | Open | xfail |
| 15 | info | Open; **exposure up**, because unlisted on-disk names are now echoed raw in `details["path"]` on the default path | xfail |
| 16 | low | Partly addressed (spec §6.2/§9 updated); the remaining items are in EV3-09 | below |
| 17 | info + | Holds; the strict-walk race tests still pass | pass |
| 18 | info | Unchanged (theoretical) | n/a |

## Overclaiming check

README "Changes in v0.1.1", line by line:

| Statement | Assessment | Suggested wording |
|---|---|---|
| "`verify` now rejects any file in the release directory that the manifest does not list (`UNLISTED_FILE`)" | Accurate for regular files, symlinks and special files **as walked at verification time**. Unlisted empty directories are accepted (EV3-05), and changes after the walk are not seen (EV3-07). | "…rejects any unlisted regular file, symlink or special file present when the walk runs. Empty directories are permitted. Changes during or after verification are out of scope (EV1-07)." |
| "`--strict` is kept and is a no-op" | Not quite: combined with `--allow-unlisted` it is silently overridden (EV3-02). | "…a no-op on its own; do not combine with `--allow-unlisted`" (until that becomes a usage error). |
| "`--allow-unlisted` (library: `strict=False`) is the explicit opt-out" | **Overclaim:** any falsy value opts out (EV3-01), and the opt-out leaves no trace in the output (EV3-02). | After the EV3-01 and EV3-02 fixes: "…the only opt-out; the result records `strict: false`." |
| "A trust root containing any RFC 8032 §7.1 test public key is `TRUST_ROOT_INVALID`…" | Accurate as worded (§7.1, five keys). It invites the reading "published test keys are refused", which is false (EV3-06). | Add: "This is a copy-paste guard, not a security control; §7.2 keys and other published keys are not covered." (Or list §7.2 too.) |
| "Measured in pre-registered experiment RT-E002" | Accurate; the treatment results are tied to e961400, clean. | Add "E2-4 covers §7.1 keys only". |

Elsewhere, still open or made stale by this change:

| Location | Problem | Suggested change |
|---|---|---|
| README status line | Still says "306 tests pass, 1 skipped" and "not yet independently reviewed" | Update to the current count and cite EV-001 and EV-003. |
| README "What ACCEPT means" | "does not prove freshness unless you pass `--min-sequence`" (EV1-06/16, unfixed). It also still says "the listed files", and does not mention the opt-out. | "does not prove freshness; `--min-sequence` only rejects releases below a floor you supply." Add: "With `--allow-unlisted`, unlisted files are ignored." |
| README line 19, architecture.md §1 | "no hand-rolled cryptography" (EV1-16, unfixed) | As EV-001. |
| RT-H001 v1.1 Statement (c) | "directory entry" contradicts the implementation (EV3-05) | As EV3-05. |
| RT-H001 v1.1 falsification criteria | "a published RFC 8032 test key" is broader than both the code and RT-E002 (EV3-06) | Founder decision (G4). |
| Test comment on the converted EV1-07 test, and the commit message | Reads as a partial fix | As EV3-07. |
| `commercial/offer.md` lines 66, 103, 198, 214 | Says the CLI is still non-strict by default and that "(4) … REJECT, only because `--strict` is on" | Update to v0.1.1 (G6 document; founder). |
| `publications/social/x-posts.md` claims 5–6, `demo-script.md` | Describe EV1-04 as open; the demo script already carries an out-of-date banner | Rewrite before any G1 use, as the file's own note says. |

## Verdict and conditions

**accept-with-changes.** v0.1.1 does what its commit says for the **default** library call and CLI: EV1-04 is closed there (high → closed), and the §7.1 keys are refused on both trust-root paths. I found **no critical or high finding** and no forgery under an honest trust root.

Conditions before any G4 claim or G1 use:

1. **EV3-06:** the founder rules on the v1.1 criterion wording ("published RFC 8032 test key" vs §7.1), then extends the denylist (§7.2 keys plus negations) and labels it defence in depth.
2. **EV3-07:** fix the converted EV1-07 test's comment, or restore it as xfail. No claim may say v0.1.1 narrows the verify-to-execute gap.
3. **EV3-05:** narrow RT-H001 v1.1 Statement (c) or reject unlisted directories.
4. **EV3-01, EV3-02, EV3-03:** small code and harness changes. None blocks the prototype, but EV3-02 is part of EV1-04's original required change.
5. The README overclaim corrections above.

The 12 new strict-xfail tests are the acceptance tests for these changes.

## Claims and evidence

| # | Claim | Label | Evidence / source |
|---|---|---|---|
| 1 | Full suite 393 passed, 1 skipped, 23 xfailed (3 runs); 380/1/11 before the new file | observed | `PYTHONPATH=src python3 -m pytest -q`, 2026-12-02 |
| 2 | Default library call and CLI reject an added file | observed | `test_ev3_q1_default_library_and_cli_reject_added_file`, `test_ev1_04_*` |
| 3 | Falsy non-bool `strict` disables the walk | observed | `test_ev3_01_*` |
| 4 | An opt-out ACCEPT is indistinguishable from a strict ACCEPT; contradictory flags resolve to non-strict | observed | `test_ev3_02_*`; `cli.py` `cmd_verify` |
| 5 | The RT-E001 harness records `strict=False` while running strict; its fingerprint is unchanged | observed | `test_ev3_03_*`; re-run on 2026-12-02 gave fingerprint `068f9bd1…1513`, 11/11 |
| 6 | Run-time `__pycache__` causes `UNLISTED_FILE`; an in-root manifest verified in place is accepted | observed | `test_ev3_q2_*` |
| 7 | Unlisted empty directories are accepted, and an empty dir is importable as a namespace package | observed (code); established (PEP 420) | `test_ev3_05_*`; PEP 420 |
| 8 | ament tooling ignores or uses directory entries in `resource_index/packages` | UNVERIFIED | Not checked: needs ament_index source |
| 9 | Walk cost is about 18 µs per empty directory; deep trees fail closed | observed | `/tmp/ev3/dos.py` run (not kept); `test_ev3_q2_*` |
| 10 | RFC 8032 §7.2 prints secret and public keys `dfc9425e…8292` and `0f1d1274…d772`, and pyca derives these pure Ed25519 public keys from the printed secrets | established (RFC 8032 §7.2, rfc-editor.org text, fetched 2026-12-02) + observed (off-repo derivation, not persisted) | RFC 8032 §7.2 |
| 11 | The §7.2 keys and −TEST 1 load as trust roots | observed | `test_ev3_06_*` xfails |
| 12 | Knowing a gives an ACCEPT under −A | observed (fresh key) + established (Ed25519 algebra) | `test_ev3_06_knowing_a_gives_accept_under_minus_a` |
| 13 | Denylist placement resists case, whitespace and `\u` spellings on both paths | observed | `test_ev3_q3_*`; `verify.py` `load_trust_root`, `cli.py` `cmd_trust_root` |
| 14 | The converted EV1-07 test passes only because its race precedes V18; swaps after the walk still give OK | observed | `test_ev3_07_*` |
| 15 | Mixed-order keys give no outsider forgery | hypothesis (unchanged from EV-001) | EV-001 EV1-03 |

## Open questions for the founder

1. **EV3-06 / G4:** RT-H001 v1.1's criterion says "a published RFC 8032 test key". The §7.2 keys are published RFC 8032 key pairs and load in v0.1.1. Do you treat this as falsification of v1.1 as worded, or amend the criterion to §7.1 with a dated note (and test §7.2 in a new experiment)?
2. Should unlisted empty directories be rejected (code change) or permitted (wording change to Statement (c))?
3. Do you want a publisher-signed ignore list (for example for `__pycache__`) in a v2 schema, or is the documented rule "verify an immutable staging copy" enough for pilots?
4. Should the §7.3 result object gain a `strict` field? That changes the CLI output format in the spec.
