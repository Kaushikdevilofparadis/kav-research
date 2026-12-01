---
task: H2-crypto-implementation
agent: "07"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H2 — RobotTrust v0.1 library: crypto, manifest, verifier

Implements `projects/robottrust/docs/manifest-spec.md` (draft v1) as a library. The CLI is not included; it belongs to Agent 09. Nothing here is new cryptography. SHA-256 comes from `hashlib`. Ed25519 comes from pyca/cryptography 50.0.1, which is the version installed in this workspace. The one exception to "library only" is a check on public-key encodings, described in F1 below.

## Files

| File | Contents |
|---|---|
| `projects/robottrust/src/robottrust/__init__.py` | `__version__ = "0.1.0"`, module map |
| `.../robottrust/crypto.py` | Streaming SHA-256 over a file descriptor (1 MiB chunks, optional limit). `key_id`. Raw-hex public keys with an encoding check. Keygen. PKCS#8 PEM private-key file (0600, O_EXCL, no symlink follow). Sign and verify |
| `.../robottrust/canonical.py` | **New module** (not in the task's file list). Holds the shared, signing-free logic: §4.3 strict parser, §3 path rules and collisions, §2 schema checks (V7–V11), the KAV-C14N-1 serializer, and `parse_manifest` (V6–V12) |
| `.../robottrust/manifest.py` | Builder: walks directories with no-follow fds and refuses symlinks, special files and non-portable names. Signer: re-validates the manifest and checks the key binding first |
| `.../robottrust/verify.py` | `load_trust_root` (§6.2). `verify_release` runs V1–V19 in spec order and returns a frozen `VerifyResult(ok, reason, message, details)` plus `to_json_dict()` (§7.3). `UsageError` covers `min_release_seq` without `expected_release_id` |
| `projects/robottrust/tests/conftest.py` | `Release` helper. Keys are generated in `tmp_path` only. Also a fixture loader for `experiments/fixtures/generate_fixture.py` |
| `tests/test_crypto.py`, `test_canonical.py`, `test_manifest.py`, `test_verify.py`, `test_rt_e001.py` | 249 tests in total |

`canonical.py` is separate so that `verify.py` does not import the builder or signer (architecture.md §1 dependency rule). `crypto.py` still holds the keygen and sign wrappers, as the task asked, so a verifier-only build would carry those thin wrappers. See Q4.

## Test run (observed)

```
cd /home/claude/kav-research/projects/robottrust && PYTHONPATH=src python3 -m pytest -q
248 passed, 1 skipped in 2.58s
```

- The skip is `test_unreadable_artifact_is_io_error`, because the workspace runs as uid 0 and root ignores file permissions. `IO_ERROR` is still covered by a missing root, a root that is a file, and an injected unexpected exception.
- The repo-level `tests/test_repo_hygiene.py` passed (2 passed). No `.pem` or `.key` files exist under `projects/robottrust`.
- Python 3.13.18, pytest 9.1.1, cryptography 50.0.1, Linux.
- One iteration failed and was fixed in the code: depth counting treated scalars as a nesting level. Two failures were bugs in tests, not in the code: a backslash path cannot go through the canonical serializer, and an under-sized manifest in the 8 MiB test. No test or spec was weakened.

Coverage:
- **Reason codes.** Every one of the 19 §7.4 codes is expected by at least one test. A static test enforces this.
- **RT-E001.** Scenarios 1–10 run on the 25-file simulated ROS 2 fixture:
  - 1 → OK
  - 2 → ARTIFACT_DIGEST_MISMATCH (bit flip, and a same-length velocity edit)
  - 3 → SIGNATURE_INVALID
  - 4 (recomputed digest, old signature) → SIGNATURE_INVALID
  - 5 → KEY_UNTRUSTED (attacker key). The variant where the attacker claims the trusted key_id → SIGNATURE_INVALID
  - 6 → ARTIFACT_MISSING
  - 7 → SIGNATURE_INVALID
  - 8 → SIGNATURE_INVALID (unsigned garbage) or MANIFEST_MALFORMED (malformed but signed by a trusted key)
  - 9 → TRUST_ROOT_MISSING
  - 10 → OK without policy (as predicted), ROLLBACK_DETECTED with `expected_release_id` + `min_release_seq`
- **Paths.** Traversal, absolute paths, backslash, drive letters, `//`, `.`, overlong segments, non-ASCII. Symlinks as the final segment, an intermediate segment, a dangling link and an escape out of the root. A directory or FIFO standing in for a file. Duplicates (a), (b) (including `A.bin`/`a.bin`) and (c).
- **Canonicalization.**
  - The round trip is the identity on 200 random valid manifests.
  - The §8 worked example reproduces 473 bytes, SHA-256 `dfe1c2fa…6459` and message SHA-256 `72279a73…4c21`.
  - The RFC 8032 TEST 1 key_id matches §8.
- **JCS comparison.** Done without new dependencies, against a JCS serializer written in the test from RFC 8785's rules: UTF-16 key sort, JCS string escaping, integer-only numbers. It agrees on 301 manifests. **Limitation:** I wrote both sides, so this is not an independent-implementation check. That part stays open (Q3).

These results check the library's logic. They are not the official RT-E001 run: Agent 12 owns that harness and `experiments/RT-E001/results.json`. RT-H001 is neither supported nor falsified by this document (G4).

## Spec ambiguities and findings

**F1 (HIGH, raised by Agent 04 and reproduced here): low-order and non-decodable trust-root keys.**
- pyca 50.0.1 `Ed25519PublicKey.from_public_bytes` accepts any 32 bytes, including off-curve encodings such as y=2 and the identity point.
- Observed: with the identity key, the forgery R = identity, S = 0 verified under pyca alone. The `-s` output of `test_identity_key_forgery_is_blocked_at_trust_root_load` printed `True`.
- Fix, in `crypto.public_key_problem`. Before a key can enter the trust root, the loader rejects:
  - non-canonical y ≥ p;
  - any of the 8 small-order points, matched on y ∈ {0, 1, p−1, y8, p−y8} with either sign bit;
  - off-curve encodings (Euler's criterion on (y²−1)/(dy²+1));
  - x=0 with the sign bit set.
- The y8 constant was checked independently: [4]P = (0, −1) and [8]P = identity, computed in a separate script.
- 500 freshly generated keys and the RFC 8032 TEST 1 key pass the check.
- This is ~20 lines of modular arithmetic on public data. It is a deliberate, documented exception to "no hand-rolled crypto": it can only add rejections, and it implements a spec MUST (§6.2) that pyca does not provide.
- **Remaining gap:** mixed-order keys (a prime-order point plus torsion) are not detected, because that needs a scalar multiplication. → Q1.

**F2 (spec §2/§3/§6.1 regexes).** Every regex is applied with `re.fullmatch`, and no pattern uses `$`. Tests show that a trailing `\n` fails for `release_id`, `release_version`, `publisher_key_id`, `created`, `sha256`, paths and the signature file.

**F3 (Agent 04 F4, TOCTOU).**
- The manifest is read once into one buffer. The same bytes go through V5, V6 and V12.
- The artifact root is opened once. Every artifact is opened with openat + O_NOFOLLOW from that handle, and size and digest come from the same fd.
- Remaining limit, documented in the `verify.py` docstring: an OK covers the bytes as read (verify-then-use gap). Strict mode's walk is a second pass after V17.

**F4 (Agent 04 F6, limits).** 65,536 entries can exceed 8 MiB, because entries can be ~1.1 KB each. The 8 MiB limit is the binding one. `parse_manifest` enforces it too, so the builder and signer refuse output that the verifier would reject. Tested with 10,000 entries (> 8 MiB) → `SignError`.

**F5 (Agent 04 F7).** Case-insensitive duplicates are rejected as §3(b) in the verifier (`DUPLICATE_PATH`) and in the builder (`BuildError`). §3(c) file/dir conflicts are applied byte-wise, as written, not case-folded. On a case-insensitive filesystem such pairs fail at V17 anyway.

**F6 (spec §6.2).** The spec does not say what an **unreadable** trust root (permission error, or a directory) maps to. My implementation: absent → `TRUST_ROOT_MISSING`; other OS errors → `IO_ERROR`. Both reject. A whitespace-only file → `TRUST_ROOT_INVALID`; only 0 bytes counts as "empty".

**F7 (spec §4.3, "trailing data").** I read this as non-whitespace trailing data, because Python's json accepts surrounding whitespace. Manifests still reject any whitespace through V12. Trust roots, which are human-edited, accept a trailing newline.

**F8 (spec §4.3, depth).** "Nesting depth" is not defined. I count containers only, so a manifest has depth 3 and a depth of 5 is rejected. Very deep input raises RecursionError, which becomes a reject.

**F9 (spec gap: private-key file format).** The spec and ADR-0004 fix only the 0600 mode and the location. I chose unencrypted PKCS#8 PEM. The writer uses O_CREAT|O_EXCL|O_NOFOLLOW, then fchmod 0600, so it refuses to overwrite a file or follow a symlink. Tested with umask 0. → Q2.

**F10 (spec §2 `created`).** Year `0000` is rejected, because Python's datetime starts at year 1. ISO 8601 proleptic year 0 would be valid. This is irrelevant in practice but noted.

**F11 (architecture.md dependency rule).** Satisfied for builder and signer through `canonical.py`. Not satisfied for the keygen and sign wrappers in `crypto.py`. → Q4.

**F12 (spec §7.1).** On Linux, `O_DIRECTORY|O_NOFOLLOW` on a symlink returns ENOTDIR, not ELOOP. After any failed open, the verifier lstat-classifies the segment so a symlink always reports `PATH_UNSAFE`, never `ARTIFACT_MISSING`. Tested for an intermediate symlinked directory.

**F13.** The architecture.md claim "pyca rejects S ≥ L" (marked UNVERIFIED) is now **observed** for the RFC 8032 TEST 1 vector and for a fresh signature with S+L substituted.

**F14 (test vector).** The worked-example signature was not generated, because that would mean storing the RFC 8032 TEST 1 private seed in the repo. The task said never to write keys into the repo, so I treated it that way even though the seed is public. → Q5.

## Claims and evidence

| Claim | Label | Evidence |
|---|---|---|
| The library passes 248 tests, with 1 skipped (root-only permission test) | observed | Command above, run 2026-12-01 in the cloud workspace |
| All 19 §7.4 reason codes are produced by the verifier under test | observed | `tests/test_verify.py` and `test_every_reason_code_has_an_expecting_test` |
| RT-E001 scenarios 2–9 reject and 1 and 10 accept, at library level, on the simulated fixture | observed | `tests/test_rt_e001.py`. Not the official harness run |
| pyca 50.0.1 accepts non-decodable and low-order Ed25519 public keys, and an identity-key forgery verifies | observed | `test_identity_key_forgery_is_blocked_at_trust_root_load` (pyca accepts printed True). Probe script in this session |
| pyca rejects S+L malleated signatures | observed | `test_signature_with_s_plus_l_is_rejected`, `test_signature_invalid_s_plus_l_malleation` |
| The 8 small-order points of edwards25519 have y ∈ {0, 1, p−1, y8, p−y8} | established (RFC 7748 / curve structure; libsodium uses the same blocklist) plus observed for y8 | Independent [8]P computation in this session. Primary-source citation not re-read: UNVERIFIED at citation level |
| KAV-C14N-1 equals RFC 8785 for valid v1 manifests | hypothesis, supported by a non-independent check | `test_canonical_equals_jcs_reference_for_valid_manifests`. Needs an independent JCS implementation |
| The §8 worked-example numbers are reproduced by the serializer | observed | `test_worked_example_bytes_match_spec` |
| No private key was written into the repository | observed | Hygiene test passed. `find` found no `.pem` or `.key` files. Keys exist only in pytest `tmp_path` |
| An OK verdict proves C2/C3 only, and nothing about runtime state, safety or freshness | established consequence of spec §9 | manifest-spec.md §9 |

## Open questions for the founder

1. **Hand-rolled point check (F1).** Do you accept the ~20-line encoding check in `crypto.py` as an exception to "no hand-rolled crypto"? The alternative is a library that validates points, which would be a new dependency. Should mixed-order (torsion) keys also be rejected? That needs a scalar multiplication and would be more custom math. Agent 11 should review either way.
2. **Private-key format (F9).** Should the spec fix the format as unencrypted PKCS#8 PEM, as implemented? Or a raw 32-byte seed in hex, or encrypted PKCS#8 with a passphrase?
3. **Independent JCS check.** May an agent fetch an independent RFC 8785 implementation, or the RFC's published examples, for a one-off comparison outside the dependency set?
4. **Dependency rule (F11).** Should the signing wrappers move out of `crypto.py` (for example to `signing.py`) so the verifier build carries no signing code at all?
5. **Signed test vector (F14).** May the public RFC 8032 TEST 1 private seed be stored in tests, to produce the §8 worked-example signature and one negative vector per reason code? The alternative is a vector file produced on your machine.
6. **Spec edits.** Should Agent 06 fold F6, F7, F8 and F10 into the spec, so independent implementations agree on unreadable trust roots, surrounding whitespace, the depth definition and year 0000?
