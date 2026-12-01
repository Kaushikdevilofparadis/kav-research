---
evaluation: EV-001
subject: RobotTrust v0.1 (projects/robottrust: manifest-spec.md draft v1, architecture.md, src/robottrust/*.py incl. cli.py, README.md)
reviewer: "11"                       # Adversarial Security Researcher; authored none of the subject
reviewer_run: day001-live (task H3-adversarial-review)
date: 2026-12-02
verdict: accept-with-changes
---

# Review of RobotTrust v0.1: design and implemented library

Status: **draft, G4**. This is the founder's input for deciding which security claims may be made. It does not by itself support or falsify RT-H001.

## Scope and method

- **Reviewed:** the spec, the architecture, the formal argument (Agent 04), the H2 crypto report (Agent 07), all of `src/robottrust/` (`canonical.py`, `crypto.py`, `manifest.py`, `verify.py`, and `cli.py`, which appeared during the review), and the existing tests.
- **Environment:** Python 3.13.18, pyca/cryptography 50.0.1 linked against OpenSSL 4.0.2, Linux (ext4/overlay, case-sensitive), running as uid 0.
- **Targets:** KAV-owned code and pytest `tmp_path` fixtures only. One read-only probe opened `/proc/self/status` of the test process itself. No third-party systems were tested.
- **Attack tests:** `projects/robottrust/tests/adversarial/` (4 test files plus a test-only Edwards25519 reference, `_ed25519_ref.py`). A test that demonstrates an unfixed weakness asserts the *desired* behaviour and is marked `xfail(strict=True)` with its finding id, so a fix turns it into XPASS→FAIL and forces this record to be updated. Each xfail was checked with `--runxfail` to confirm it fails at the intended assertion and not during setup.
- **Off-repo comparison:** PyNaCl 1.6.2 (libsodium), installed in a throwaway venv in `/tmp`. It is not a repository dependency.
- **No library code was modified.**

**Observed test counts** (2026-12-02, `cd projects/robottrust && PYTHONPATH=src python3 -m pytest -q`):

| Suite | Result |
|---|---|
| Full suite | **371 passed, 1 skipped, 15 xfailed** |
| Pre-existing tests only | 306 passed, 1 skipped (the root-only permission test) |
| `tests/adversarial/` | 65 passed, 15 xfailed |

The adversarial suite gave the same result in 4 consecutive runs.

## Claims under review

| Claim (verbatim or close paraphrase) | Source | Author's label |
|---|---|---|
| "An authenticated software-release manifest can detect unauthorized modification of robot software artifacts when the verifier possesses a trusted publisher public key…" | RT-H001 | hypothesis |
| "C2 Artifact integrity: Addressed for the listed files at read time" / "C3 Release authenticity: Addressed, conditional on the trust root and key secrecy" | spec §9 | (design claim) |
| The public-key check "can only add rejections"; "Remaining gap: mixed-order keys … Honestly generated keys never have torsion" | crypto.py, H2 report | observed / assumption |
| "There is no hand-rolled cryptography" / "no hand-rolled cryptography" | architecture.md §1, README | (design claim) |
| V12 byte-equality makes any parser differential irrelevant (Lemma 2) | formal argument §5.3 | argument |
| Single buffer at V2, single root fd at V16, openat+O_NOFOLLOW per segment | verify.py docstring | observed (by author) |
| "does not prove freshness unless you pass `--min-sequence`" | README "What ACCEPT means" | (doc claim) |

## Method check

- **Pre-registration.** RT-H001's prediction (tests 1 and 10 accept; 2–9 reject) was recorded before the experiment, and the falsification criteria are explicit. Good.
- **Can the tests falsify the claim?** For C2/C3 on *listed* files, yes. The hypothesis *statement* ("detect unauthorized modification of robot software artifacts"), however, is broader than its operationalisation ("every listed artifact"). An attacker who adds files is not covered in the default mode (EV1-04). The statement needs to be narrowed (see the overclaiming check).
- **Reproducibility.** Everything below is reproducible from the current working tree with the command above. The library sources were unchanged while the review ran; `cli.py`, the README and `pyproject.toml` were added or edited by other agents during it.

## Security check summary

| Area | Result |
|---|---|
| Key compromise | Total for the affected key; manual removal is the only remedy (EV1-09) |
| Trust-root configuration | The point check is correct (EV1-01/02). Gaps: published test key (EV1-08), mixed-order keys (EV1-03), file hygiene (EV1-14), unscoped keys (EV1-05) |
| Canonicalization | Closed: 25 signed variants all rejected (EV1-12) |
| Rollback, replay, freeze | Open by design (EV1-06) |
| Path traversal and symlinks | Closed, including simulated races (EV1-17) |
| Verify-to-execute gap | Open (EV1-07), including a swap *during* verification that still returns OK |
| Runtime compromise | Out of scope, theoretical (EV1-18) |
| Revocation | None (EV1-09) |
| Overclaiming | See EV1-16 and the overclaiming check |

## Findings

Severity scale:
- **Critical:** forgery under a correctly configured verifier.
- **High:** realistic compromise reachable in the default configuration.
- **Medium:** compromise requiring a plausible misconfiguration, or a documented-but-unmitigated design gap.
- **Low:** limited impact, or requires a strong attacker.
- **Info:** no weakness (a positive result) or theoretical.

| ID | Severity | Finding | Evidence | Required change |
|---|---|---|---|---|
| EV1-01 | info (positive) | Agent 07's public-key check (`crypto.public_key_problem`) is arithmetically correct. The field prime p and curve constant d are right. The sign bit and y are split correctly. y ≥ p is rejected, and so is x = 0 with the sign bit set. The 5 small-order y values were confirmed against the 8 torsion points, which the test derives itself from the group structure (via [L]·Q) rather than from constants. Euler's criterion on (y²−1)/(dy²+1) is correct, because dy²+1 is never 0 (d is a non-square). Exhaustive and random checks agree with a reference RFC 8032 §5.1.3 decoder. | `tests/adversarial/test_adv_ed25519_keys.py::test_ev1_01_*`: all 8 torsion encodings plus their aliases, all 38 encodings with y ≥ p, 3 000 random encodings. Off-repo: over 20 000 random encodings, the check disagrees with libsodium's `crypto_core_ed25519_is_valid_point` only on mixed-order points (8 632 cases, 0 other disagreements). | None. Keep the check. Its existing tests copy the y₈ constant from the implementation; add these independent derivation tests to the main suite. |
| EV1-02 | info (positive) | The check is load-bearing for **all 8** small-order points, not only the identity. With it disabled (monkeypatched), an outsider with no private key grinds `release_version` until R = identity, S = 0 verifies under pyca. The verifier then **ACCEPTS** an attacker-chosen release (`rate: 9999`) for every one of the 8 keys. With the check enabled, the result is `TRUST_ROOT_INVALID`. | `test_ev1_02_every_small_order_key_gives_universal_forgery_without_the_check[*]` (8 cases) | None. Record as the regression test for Agent 04 F1. |
| EV1-03 | low | **Mixed-order keys** (A = aB + T, with T of order 8) pass the check. **No outsider forgery was found.** The low-order tricks (R in {all 8 torsion points, −[j]·torsion(A)}, S in {0, 1}, 64 messages) produced **0/2 048** successes under pyca; the same harness succeeds against a pure order-8 key. *Argument:* under cofactorless verification [S]B = R + [k]A, the [k]·aB term has prime order L and is unknown until R is fixed, so forging still requires knowing a. A mixed-order key gives an outsider no advantage beyond that of the prime-order key aB (hypothesis, consistent with Chalkias et al. 2020; not proven here). *What it does enable, for the key holder only:* honest-form RFC 8032 signatures that a cofactored verifier accepts and pyca rejects about 7/8 of the time, so two conforming verifiers disagree on the same input. That breaks the cross-implementation determinism RT-E001 relies on, not unforgeability. pyca itself loads mixed- and small-order keys without complaint. | `test_ev1_03_mixed_order_key_rejected_at_trust_root` (**xfail strict**); `test_ev1_03_no_outsider_forgery_under_mixed_order_key`; `test_ev1_03_same_tricks_do_succeed_against_a_pure_order8_key` (control); `test_ev1_03_key_holder_can_make_verdicts_diverge_across_implementations`; `test_ev1_03_pyca_itself_loads_*` | (a) Keep the hand-written check; do not add more hand-written scalar arithmetic to production code. (b) Preferred: if the founder accepts a dependency, replace the check with libsodium's `crypto_core_ed25519_is_valid_point` (PyNaCl). Observed off-repo, it rejects all small-order, non-canonical and off-curve encodings, rejects 50/50 mixed-order keys, and accepts 200/200 honest keys. Otherwise keep pyca-only at runtime and use PyNaCl as a **test-only oracle**. (c) Either way, pin cofactorless verification for v1 in the spec (Agent 04 F9) and state that mixed-order trust-root keys are out of contract. |
| EV1-04 | **high** | **The default (non-strict) mode accepts attacker-added files.** With an unchanged signed manifest, an attacker who can write to the artifact root (inside the RT-H001 attacker model) adds an ament index marker and an executable node. Library `verify()` and CLI `verify` without `--strict` both return **ACCEPT**. ROS 2 tooling discovers packages, plugins and launch files by directory scanning, so this is arbitrary installation in the default configuration. Spec §9 documents it, but documenting it does not mitigate it. | `tests/adversarial/test_adv_filesystem.py::test_ev1_04_default_mode_rejects_added_ros2_package` (**xfail strict**); also the existing `test_rt_e001.py::test_extra_executable_detected_only_in_strict`; on-disk Unicode and case lookalikes in `test_adv_canonical.py::test_ev1_12_*_only_caught_in_strict` | Make strict mode the default in the library and CLI, with an explicit opt-out (`--allow-unlisted`) whose output names the risk. Add an RT-E001 scenario "added file, default options". Narrow the RT-H001 wording (see the overclaiming check). |
| EV1-05 | medium | **Release substitution.** (i) `expected_release_id` is optional, so an authentic release of another product line from the same publisher (`debug-tools`, carrying `allow_teleop_without_estop: 1`) is ACCEPTED in place of the nav stack. (ii) Trust-root keys are **unscoped**. With two trusted vendors, the camera vendor's key (or a thief of it) signs `example-nav-stack` seq 99, which is ACCEPTED even with `expected_release_id` and `min_release_seq` set. This confirms Agent 04 F5 concretely. TUF: "wrong software installation". | `test_adv_trust_policy.py::test_ev1_05_other_release_line_*`, `::test_ev1_05_cross_publisher_*` (both **xfail strict**) | v1: make `expected_release_id` mandatory in the CLI (and in the library unless explicitly waived), and have the CLI warn when the trust root holds more than one key. v2: add a per-key `release_ids` allow-list to `kav.robottrust.trustroot/2`. Spec §9 and RT-H001 must say "a key in the trust root", not "the publisher". |
| EV1-06 | medium | **Rollback and freeze.** An older authentic release is ACCEPTED by default; this is RT-E001 test 10, predicted and accepted, and so documented. More importantly, **even with** `--release-id` and `--min-sequence`, an authentic release above the floor but older than the newest (seq 3 while seq 5 exists) is ACCEPTED (indefinite freeze). The verifier keeps no state, there is no timestamp or expiry, and nothing can prove "newest". | `test_ev1_06_rollback_rejected_by_default`, `test_ev1_06_freeze_attack_rejected` (both **xfail strict**) | Document that `--min-sequence` is a floor, not freshness (the README currently implies otherwise). Track as RT-H00x (freshness): a verifier-local monotonic state store, plus signed expiry or a TUF-style timestamp role. Do not widen any claim to freshness before then. |
| EV1-07 | medium | **Verify-to-execute gap.** OK covers the bytes as read; the library returns only a verdict, with no handle or verified copy. Demonstrated three ways: (a) a same-size rewrite after OK; (b) a hard link to an attacker-writable file outside the root, which verifies in **strict** mode and is then changed through the other name; (c) during verification, after the verifier holds the `config/` fd, the attacker swaps `config` for a symlink to their own directory. The verifier correctly hashes the original bytes and returns **OK**, but the path already resolves to attacker content when the caller sees OK. A root-path swap after V16 behaves the same way. | `test_adv_filesystem.py::test_ev1_07_*` (3, **xfail strict**), `::test_ev1_17_root_dir_swapped_after_open_*` | Keep it out of the C2/C3 claim, as architecture §2 already does. Add an API that installs from the held fds into a verifier-owned destination (copy while hashing, then rename into a directory that only the installer can write), and document that consumers must not load from an attacker-writable root. RT-E001 should record this scenario. |
| EV1-08 | medium | **Published test key accepted as a trust root.** The spec's own §6.2 example trust root, copied verbatim, holds the RFC 8032 §7.1 TEST 1 key, whose private seed is printed in the RFC. Both `load_trust_root` and `robottrust trust-root` accept it. Anyone who copies the example can be sent a release signed by anyone. | `test_adv_trust_policy.py::test_ev1_08_spec_example_trust_root_*`, `::test_ev1_08_cli_refuses_*` (both **xfail strict**). The forgery step itself is established (RFC 8032 §7.1 publishes the secret key) and was not executed, so no seed is stored in the repo (honours H2 Q5). | Replace the §6.2 example key with a clearly invalid placeholder that fails loading, or keep it only inside a fenced "do not use" block. Add a denylist of published test keys (at least the RFC 8032 §7.1 vectors) to the trust-root loader and the CLI. |
| EV1-09 | medium (partly theoretical) | **Key compromise and revocation (C6).** A single key, with no threshold, expiry or revocation. A stolen key signs any release line at any `release_seq`, including 2⁵³−1 (fast-forward). If a future stateful floor ever learns from accepted manifests, that locks out real updates. Manual removal from the trust root works (`KEY_UNTRUSTED`). The signature key_id hint cannot select an untrusted key. | `test_adv_trust_policy.py::test_ev1_09_*` (passing; they document the behaviour); TUF comparison below | No change for v0.1 beyond stating it. Before any deployment claim: plan rotation and revocation (ADR), consider threshold signing, and never let a floor ratchet automatically from unauthenticated "newest seen". |
| EV1-10 | low | File **metadata** is not covered: a listed file chmod'ed to 06777 (setuid, setgid, world-writable) passes **strict** verification. Owner, xattrs (for example `security.capability`) and ACLs are also uncovered. World-writable bits also widen the EV1-07 window. | `test_adv_filesystem.py::test_ev1_10_*` (**xfail strict**) | State it in spec §9. Optionally reject group/other-writable, setuid and setgid in strict mode, or add a `mode` field in schema v2. |
| EV1-11 | low | Strict mode exempts any regular file whose (dev, inode) equals the manifest or signature, wherever it sits and whatever it is named. A hard link to an out-of-root manifest placed at `lib/plugin.xml` is not reported. The content is fixed signed bytes, so impact is low, but it is an unlisted name a scanner will see. | `test_ev1_11_hard_link_alias_of_manifest_is_unlisted` (**xfail strict**) | Exempt only the manifest and signature at their configured paths, i.e. inode *and* expected relative path, and only when they are inside the root. |
| EV1-12 | info (positive) | **Canonicalization and parser differentials are closed.** Each of 25 non-canonical variants was signed by the trusted key and every one was rejected (`MANIFEST_MALFORMED` or `PATH_UNSAFE`), with `release_id` not echoed. The variants cover duplicate keys (including a `path` shadowing entry), `\u` escapes in keys, `\/`, trailing LF and CRLF, leading space, BOM, pretty-printing, key order, `3.0`, `3e0`, `03`, `-0`, NaN, 2⁵³, `true`, uppercase hex, NFC and NFD non-ASCII paths, an Arabic-Indic digit, a lone surrogate, `\u0000`, an extra member, and trailing garbage. Duplicate-member shadowing in the trust root and 6 signature-file variants are also rejected. The parser *does* accept surrounding whitespace (a trust-root design choice), so V12 is the load-bearing check for manifests, as Lemma 2 says. | `test_adv_canonical.py::test_ev1_12_*` (37 passing) | None. Keep V12 and these vectors permanently. |
| EV1-13 | info | Collision rule (c) is not case-folded (`A` and `a/b` both pass V10). On case-sensitive file systems this verifies; on case-insensitive ones it fails closed at V17 (argued, not tested: no case-insensitive FS was available). This re-confirms Agent 04 F7. | `test_adv_canonical.py::test_ev1_13_rule_c_is_not_case_folded` | Apply (c) after ASCII lower-casing (one line), to make verdicts consistent across file systems. |
| EV1-14 | low | Trust-root **file hygiene**: a world-writable trust root (mode 0666) is used silently. Owner, mode and symlinks along the path are not checked. The trust root is "the single point of trust" (architecture §2). | `test_adv_trust_policy.py::test_ev1_14_*` (**xfail strict**) | At minimum, warn in the CLI when the trust root or a parent directory is group- or other-writable or not owned by root or the current user. Consider refusing. |
| EV1-15 | info | Unlisted on-disk names are echoed raw in `VerifyResult.details["path"]`, including terminal escape sequences. The CLI is **not** affected, because `json.dumps` escapes them (code read, not tested). Library integrators who log `path` directly could be misled. | `test_adv_filesystem.py::test_ev1_15_*` (**xfail strict**) | Escape non-printables when building the result, or document that `path` is untrusted text. |
| EV1-16 | low | **Overclaiming and stale documents.** See the next section. | Document review | Apply the wording changes below before any G1 publication. |
| EV1-17 | info (positive) | **Path, symlink and special-file attacks are closed.** These tests all pass: a symlink swapped in at an intermediate segment just before `openat` (`PATH_UNSAFE`); a directory swapped for a symlink after `listdir` in the strict walk (reject, never OK); a hard link of a listed file under a new name (strict `UNLISTED_FILE`); a `/proc` file reporting `st_size` 0 with real content (caught by the limit+1 read, `ARTIFACT_SIZE_MISMATCH`); a 1 TiB sparse replacement (rejected on size in < 2 s, no hashing); a character device (`PATH_UNSAFE`); TUF mix-and-match across two signed releases (rejected, because one manifest covers all files). The existing suite also covers traversal, absolute paths, backslash, drive letters, `..`, final, intermediate, dangling and escaping symlinks, and FIFOs. | `test_adv_filesystem.py::test_ev1_17_*`, `test_adv_trust_policy.py::test_ev1_17_mix_and_match_*` | None. |
| EV1-18 | info (theoretical) | Not tested here: (a) **runtime compromise** of the verifier host (a patched verifier, `LD_PRELOAD`, an edited trust root), which no software-only verifier can resist (C4/C5); (b) case-insensitive or normalising file systems (APFS, NTFS, ext4 casefold), FUSE and NFS; (c) **key dedication**: nothing stops the publisher key being reused for another protocol (Agent 04 F3); (d) DoS by a *publisher-listed* very large file, which is bounded by the signed size, and very deep paths, which hit `RecursionError` and become `IO_ERROR` (fail closed). | Scenario only | (a) Belongs to C4/C5 programs. (b) Add a CI job on a casefold FS before claiming portability. (c) Add Agent 04 F3's key-dedication rule to the spec. |

### Line-by-line notes on `crypto.public_key_problem` (priority 1)

| Line(s) | Code | Assessment |
|---|---|---|
| `_P` | `2**255 - 19` | Correct. |
| `_D` | `-121665 * pow(121666, _P-2, _P) % _P` | Correct (RFC 8032 §5.1). Python's `%` gives a non-negative result. |
| `_Y8` | `26e8958f…53fc05` (little-endian) | Correct. The test derives the order-8 points independently and compresses them to exactly this value and to p−y₈ (observed). |
| `_SMALL_ORDER_Y` | `{0, 1, p−1, y8, p−y8}` | Complete. y=1 is the identity, y=p−1 is order 2, y=0 is order 4 (x=±√−1), and ±y₈ is order 8 (4 points). Matching on y alone with either sign rejects all 8 points plus the 2 non-canonical "x=0, sign=1" encodings. |
| `y = int.from_bytes(raw,'little') & ((1<<255)-1)`; `sign = raw[31] >> 7` | | Correct split per RFC 8032 §5.1.3. |
| `if y >= _P` | | Rejects all 19×2 non-canonical y encodings, including the y=p and y=p+1 aliases of small-order points (observed exhaustively). |
| `x2 = (y*y-1) * pow(_D*y*y+1, _P-2, _P) % _P` | | Correct. The denominator is never 0 because −1/d is a non-square. |
| `if x2 == 0` | | Unreachable after the small-order filter (x2=0 ⇔ y=±1). Harmless defence in depth. |
| `pow(x2, (_P-1)//2, _P) != 1` | | Correct quadratic-residue test (x2≠0 here). |
| Return `None` | | The point is canonical, on the curve and not small-order. It is **not** proven to be prime-order (EV1-03). |
| `public_key_from_hex` | | Runs the check, then `Ed25519PublicKey.from_public_bytes`. It can only add rejections: observed for 50 + 200 + 500 honest keys and the RFC TEST 1 key. |

**Recommendation on priority 1:** keep the check. It is correct, small and now independently tested. Do **not** extend it with hand-written scalar multiplication. To close EV1-03, either move to libsodium's vetted validator, or keep pyca at runtime and use libsodium as a test oracle. Trust roots should in any case contain only keys produced by `robottrust keygen` and distributed with their key_id out-of-band. Mixed-order keys are a determinism concern, not a forgery concern: no outsider forgery was observed, and the reasoning above (hypothesis) explains why none is expected.

### Comparison with the TUF attack list

TUF specification v1.0.37, "Goals to protect against specific attacks" (raw.githubusercontent.com/theupdateframework/specification/master/tuf-spec.md, retrieved 2026-12-02):

| TUF attack | RobotTrust v0.1 status |
|---|---|
| Arbitrary installation | Blocked for *listed* files under an honest trust root (EV1-02/12/17). **Open for added files by default** (EV1-04). |
| Rollback | Open by default; manual floor only (EV1-06). |
| Indefinite freeze | Open, even with the floor (EV1-06). |
| Fast-forward | Not applicable yet (no state); a stolen key can set seq = 2⁵³−1 (EV1-09). |
| Endless data | Bounded: 8 MiB manifest, 202-byte signature, size-checked before hashing, limit+1 read (EV1-17). |
| Mix-and-match | Blocked within a release, because one manifest covers all files (EV1-17). |
| Extraneous dependencies | Out of scope (no dependency metadata). |
| Wrong software installation | Open across release lines and across trusted keys (EV1-05). |
| Malicious mirrors preventing updates | Not addressed (no update protocol). |
| Vulnerability to key compromise | No threshold, expiry or revocation (EV1-09). |

## Overclaiming check

| Location | Statement | Problem | Suggested wording |
|---|---|---|---|
| RT-H001 Statement | "can detect unauthorized modification of robot software artifacts" | In the default mode, an added file is an unauthorized modification that is not detected (EV1-04). | "…can detect unauthorized modification of the artifacts **listed in** the manifest (and, in strict mode, unlisted additions under the artifact root)…" |
| spec §9, C3 row; RT-H001 "What acceptance would prove" | "signed by the holder of the trusted private key" | With more than one trusted key, *any* of them suffices for any `release_id` (EV1-05). | "signed by the holder of **some** private key in this verifier's trust root; keys are not bound to release lines" |
| README "What ACCEPT means" | "does not prove freshness unless you pass `--min-sequence`" | `--min-sequence` never proves freshness; freeze still works above the floor (EV1-06). | "does not prove freshness. `--min-sequence` only rejects releases below a floor you supply." Also add: "without `--strict`, files not listed in the manifest are ignored." |
| README and architecture.md §1 | "no hand-rolled cryptography" / "There is no hand-rolled cryptography." | `crypto.py` contains a hand-written point-validation check (reviewed and correct here, but it exists). | "No hand-rolled cryptographic primitives. One ~20-line public-key validation check (crypto.py) is a reviewed exception (EV-001 EV1-01)." |
| spec §6.2 | example trust root containing the RFC 8032 TEST 1 key | Invites copy-paste of a key whose private half is public (EV1-08). | Use a placeholder that fails loading. |
| spec §6.2 | "MUST reject … any `public_key` that does not decode as an Ed25519 point" | Weaker than both the implementation and the requirement. | "MUST reject non-canonical, off-curve and small-order encodings; mixed-order keys are out of contract (see EV-001 EV1-03)." |
| spec §7 | signature-before-parse "shrinks the unauthenticated attack surface to a size check and one regex" | Ed25519 verification (OpenSSL) and file opens also run on attacker input. Minor. | "…to bounded reads, one regex and one Ed25519 verification." |
| `__init__.py` docstring | "verify.py never imports manifest.py, so the verifier carries no builder/signer" | The verifier still imports `crypto.py`, which holds `sign` and keygen (Agent 07 F11). | "…carries no builder; thin signing wrappers remain in crypto.py (H2 Q4)." |
| architecture.md §6 | "pyca rejects S ≥ L: UNVERIFIED" | Now observed (`test_signature_with_s_plus_l_is_rejected`). Understated, not overclaimed. | Mark as observed with that evidence. |
| README status line | "306 tests pass, 1 skipped" | Accurate for the non-adversarial suite. The full suite is now 371 passed, 1 skipped, 15 xfailed. | Update the count and mention that the xfails are known findings. |

Statements that were checked and found **accurate**: the CLI docstring and README "not attestation / not safety" disclaimers; spec §9 C1, C4–C8 "not addressed"; the verify.py TOCTOU notes (a file added between V17 and V18 is caught, after V18 is not); and the H2 report's claim that the check "can only add rejections".

## Verdict and conditions

**accept-with-changes** for RobotTrust v0.1 as a **research prototype for C2/C3 on listed files under a correctly provisioned trust root**. Across the whole review, **no critical finding** and no forgery under an honest trust root: the cryptographic core, canonicalization and no-follow file handling held up under every attack tried.

Conditions before any G4 security claim or G1 publication:

1. **EV1-04:** strict by default, or the RT-H001 and README wording narrowed exactly as above. The wording change is the minimum.
2. **EV1-05 and EV1-06:** claims say "some trusted key" and "no freshness"; the CLI requires or prompts for `--release-id`.
3. **EV1-08:** remove the published test key from the spec example, and add a denylist.
4. **EV1-07:** no claim may imply that what runs equals what was verified.
5. **Low items** (EV1-03, 10, 11, 14, 16) are tracked; none blocks the prototype.

The 15 strict-xfail tests are the acceptance tests for these changes.

## Claims and evidence

| # | Claim | Label | Evidence / source |
|---|---|---|---|
| 1 | Full suite 371 passed, 1 skipped, 15 xfailed; adversarial 65 passed, 15 xfailed (4 stable runs) | observed | `PYTHONPATH=src python3 -m pytest -q`, 2026-12-02 |
| 2 | The point check rejects every small-order, aliased and y ≥ p encoding, and agrees with a reference decoder | observed | `test_adv_ed25519_keys.py::test_ev1_01_*` |
| 3 | The 8 torsion points have y ∈ {0, 1, p−1, ±y₈}, with y₈ as in crypto.py | observed (independent derivation) + established (curve structure) | `_ed25519_ref.torsion_points`; RFC 8032 §5.1 |
| 4 | The check differs from libsodium only on mixed-order points | observed | Off-repo script with PyNaCl 1.6.2, 20 000 random encodings plus 50 mixed and 200 honest keys (not persisted; reproducible from the description) |
| 5 | Without the check, each of the 8 small-order trust-root keys gives universal forgery and an ACCEPT | observed | `test_ev1_02_*` |
| 6 | Mixed-order keys give an outsider no forgery advantage | hypothesis (argument plus 0/2 048 empirical) | EV1-03; Chalkias, Garillot, Nikolaenko, "Taming the many EdDSAs", SSR 2020 (as cited by Agent 04; not re-read by me: UNVERIFIED at citation level) |
| 7 | A mixed-order key holder can make cofactored and cofactorless verifiers disagree | observed (pyca vs the test reference cofactored verifier) | `test_ev1_03_key_holder_*` |
| 8 | pyca 50.0.1 loads small- and mixed-order public keys | observed | `test_ev1_03_pyca_itself_loads_*` |
| 9 | Default mode accepts attacker-added files | observed | `test_ev1_04_*` (xfail strict) |
| 10 | Cross-line and cross-publisher substitution are accepted | observed | `test_ev1_05_*` |
| 11 | Rollback (default) and freeze (with floor) are accepted | observed | `test_ev1_06_*` |
| 12 | OK is returned while the path already resolves to attacker content | observed | `test_ev1_07_directory_swap_during_verification`, `test_ev1_17_root_dir_swapped_*` |
| 13 | The spec example trust root and the CLI accept the RFC 8032 TEST 1 key | observed | `test_ev1_08_*` |
| 14 | The RFC 8032 TEST 1 private key is published, so the forgery is trivial | established | RFC 8032 §7.1 |
| 15 | All 25 signed non-canonical manifest variants are rejected | observed | `test_ev1_12_signed_noncanonical_variant_is_rejected[*]` |
| 16 | The TUF attack list as quoted | established | TUF spec v1.0.37, retrieved 2026-12-02 |
| 17 | ROS 2 tooling discovers packages, plugins and launch files by directory scanning | assumption (domain knowledge; not re-checked against ROS 2 docs today: UNVERIFIED) | Severity of EV1-04 rests partly on this |
| 18 | The CLI escapes control characters in its JSON output | observed by code reading (`json.dumps` default `ensure_ascii=True`), not tested | cli.py `cmd_verify` |
| 19 | Behaviour on case-insensitive file systems | theoretical | No such FS available |

## Open questions for the founder

1. **EV1-03:** add PyNaCl (libsodium) as a runtime dependency to replace the hand-written check, or keep pyca-only at runtime and add PyNaCl as a **test-only** oracle? My recommendation is the test-only oracle now and a runtime switch later only if mixed-order rejection becomes a requirement.
2. **EV1-04:** make strict the default (a behaviour change before RT-E001 is final), or only narrow the claim for v0.1?
3. **EV1-05:** make `--release-id` mandatory in the CLI for v0.1?
4. **EV1-08:** may the denylist store only the RFC 8032 test *public* keys? That needs no secret material and stays within H2 Q5.
5. Should RT-E001 gain scenarios 11 (added file, default options), 12 (cross-publisher substitution) and 13 (freeze above the floor) as recorded expected-accepts, the same way as test 10?
