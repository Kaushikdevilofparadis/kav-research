---
task: H2-architecture-spec
agent: "06"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H2-architecture-spec: run summary

## Files written

- `projects/robottrust/docs/manifest-spec.md`: the normative v1 spec. It covers the schema, path rules, canonical serialization, signed bytes, signature and trust-root formats, verification steps V1–V19, 19 reason codes, a worked example, and what an `OK` result proves and does not prove (C1–C8).
- `projects/robottrust/docs/architecture.md`: the 6 components, trust boundaries TB1–TB4, a Mermaid data-flow diagram, failure behaviour, and deferred features with reasons.
- This file.

No implementation code was written and nothing was committed. RT-E001 does not exist in the repo yet, so the test numbers used here come from RT-H001.

## Key design decisions

1. **Strict canonical profile instead of full JCS.** Paths are limited to the POSIX portable set plus `/`, all strings are ASCII with no escapes, numbers are integers ≤ 2^53−1, keys are sorted bytewise, and there is no whitespace or trailing newline. The manifest file must be byte-identical to its re-serialization. The argument (not yet tested) is that these bytes are what RFC 8785 would also produce, so moving to JCS later needs no re-signing. Because names are ASCII only, Unicode normalization (NFC) questions never come up.
2. **The signature is checked before any JSON parsing.** Signed message = `"KAV-ROBOTTRUST-MANIFEST-v1\n" ‖ manifest_bytes`, using pure Ed25519 with S < L enforced. The signature file holds a key_id lookup hint (key_id = SHA-256 of the 32-byte raw key) and the signature in lowercase hex. It is exactly 202 bytes. Hex was chosen over base64 because it has exactly one encoding per value.
3. **Fail-closed and deterministic.** The first failing step decides the reason code. Any unmapped error becomes `IO_ERROR`, which rejects. There is no trial verification against other keys and no fallback when the trust root is missing. Artifacts are opened without following symlinks (any symlink → `PATH_UNSAFE`), and size and digest are read from the same file handle. Strict mode rejects unlisted entries. `ROLLBACK_DETECTED` applies only when `min_release_seq` is given, and that option requires `expected_release_id`; otherwise an attacker could swap in a different release line.

**Reason codes added beyond the requested list:** `MANIFEST_MISSING`, `TRUST_ROOT_INVALID`, `KEY_ID_MISMATCH`, `RELEASE_MISMATCH`, `IO_ERROR`. Each one closes a path the requested list would otherwise leave unspecified.

**Consequence for RT-E001:** a tampered manifest now reports `SIGNATURE_INVALID`, not `MANIFEST_MALFORMED`, because the signature is checked first.

## Claims and evidence

| Claim | Label | Evidence |
|---|---|---|
| RFC 8785 details (status, UTF-16 key sort, ECMAScript numbers, raw UTF-8, I-JSON, no duplicate keys) | established | RFC 8785, read via rfc-editor.org 2026-12-01 |
| Ed25519 sizes, empty context, S < L rejection, cofactorless check permitted, TEST 1 key | established | RFC 8032 §5.1, §5.1.7, §7.1, read 2026-12-01 |
| Example values: key_id `21fe31dfa154a261626bf854046fd2271b7bed4b6abe45aa58877ef47f9721b9`; manifest 473 B, SHA-256 `dfe1c2fa…6459`; message 500 B, SHA-256 `72279a73…4c21`; prefix 27 B | observed | `sha256sum` / `wc -c` run in the cloud workspace this session (commands: `printf` the TEST 1 key bytes into a file and `sha256sum` it; `printf` the manifest into `m.json`, then `wc -c` and `sha256sum`; prepend the prefix and hash). The work was done in /tmp and nothing is persisted in the repo |
| KAV-C14N-1 output = JCS output for valid manifests | hypothesis | Argument in spec §4.2. Needs an independent JCS library test |
| POSIX portable filename set definition | established (secondary) | Boost.Filesystem portability guide citing IEEE 1003.1 ch. 3. The primary source was not read |
| pyca `cryptography` enforces S < L | UNVERIFIED | Needs a negative test vector |
| JSON-library pitfalls (NaN, keeping the last duplicate key), base64 non-canonicality, cofactor divergence | assumption / UNVERIFIED | Not re-checked this session |
| v0.1 achieves C2+C3 under the RT-H001 attacker model | hypothesis | To be tested by RT-E001 and reviewed by Agent 11 |
| The Mermaid diagram renders | UNVERIFIED | Not rendered. No Mermaid CLI was available or used |

## Open questions for the founder

1. **Restricting paths to ASCII.** Is ASCII-only acceptable for v0.1? Any real target artifact sets with non-ASCII or space-containing file names would make v1 unusable for them.
2. **Signature before parse.** Do you accept that a tampered manifest is reported as `SIGNATURE_INVALID` rather than `MANIFEST_MALFORMED`? RT-E001's expected codes should be updated to match.
3. **Extra reason codes.** Do you approve the five added codes (`MANIFEST_MISSING`, `TRUST_ROOT_INVALID`, `KEY_ID_MISMATCH`, `RELEASE_MISMATCH`, `IO_ERROR`)?
4. **`min_release_seq` requires `expected_release_id`.** Is this coupling acceptable, or should rollback stay entirely out of v0.1 to keep RT-H001's scope pure?
5. **Test vectors.** Who produces and reviews the signed test vectors (one positive, one per reason code)? Should a second, independent implementation (e.g. Go or Rust, by another agent) be required before any claim that the spec is implementable from text alone?
6. **Prior work on your machine.** Your earlier RobotTrust manifest exploration may use a different format. Should it be migrated to this spec or kept as historical record?
