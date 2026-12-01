---
task: H4-founder-lesson
agent: "20"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# L-001 answer key: the verification pipeline

> **STOP. Open this file only after you have written your own answers to all the §7 questions you attempted in `L-001-verification-pipeline.md`, and recorded your predictions for the §6 exercises.**
> If you read this first, the assessment no longer measures anything, and Agent 20 will set fresh questions instead.

How grading works: for each question there are **must-hit points** and a **level guide**. Agent 20 grades against the must-hit points. An answer that contains the right words but cannot be defended in a follow-up conversation is scored one level lower. Levels use the scale in `founder/competency-record.md`.

---

## Part 1: Exercise expected outcomes (observed in Agent 20's dry-run, 2026-12-01)

| Ex. | Command | Verdict / exit | Reason code | Step | Why |
|---|---|---|---|---|---|
| 1 | honest verify | ACCEPT / 0 | OK | V19 | All checks pass. `.key` is mode 0600 and `.pub` is 0644: the private key is secret and the public key is meant to be shared. Manifest is 4,316 bytes, one line, keys alphabetical. Sig is 202 bytes. key_id = SHA-256(raw pub) because `crypto.key_id` defines it that way (spec §1) |
| 2 | bit flip | REJECT / 1 | ARTIFACT_DIGEST_MISMATCH, `path` = `…/base_controller_node` | V17 step 4 | A flipped bit leaves the length unchanged, so the size check passes. Any change to the input changes the SHA-256 output (a second preimage is infeasible), so the digest check fails |
| 3 (m3) | recomputed manifest, old sig | REJECT / 1 | SIGNATURE_INVALID, `release_id` null | V5 | The manifest bytes changed, so the old signature does not cover them. Release fields are null because V12 never ran |
| 3 (m) | original manifest, edited file | REJECT / 1 | ARTIFACT_DIGEST_MISMATCH, `path` = `…/base_params.yaml` | V17 | Signature OK, but the file no longer matches its listed digest. Size was unchanged because `1.2` → `9.9` has the same length, which is exactly why the digest is needed |
| 4a | attacker signs m3 | exit 1, "refusing to sign: publisher_key_id is not this key's key_id" | n/a | `manifest.py:115` | m3 names the *publisher's* key_id. This is a **convenience** check in an honest tool: an attacker using `crypto.sign` directly (as in the Exercise 5 insider script) skips it |
| 4b | attacker key, own manifest | REJECT / 1 | KEY_UNTRUSTED, `key_id` null | V4 | The attacker's key_id is not in the trust root, so there is no public key to verify against and V5 is never reached |
| 5a | pretty-printed, old sig | REJECT / 1 | SIGNATURE_INVALID | V5 | Different bytes, so the signature does not match, even though the value is the same |
| 5b | `manifest sign` on m5 | exit 1, "MANIFEST_MALFORMED: … not canonical" | n/a | `manifest.py:111` | The honest signer refuses non-canonical input |
| 5c | insider-signed m5 | REJECT / 1 | MANIFEST_MALFORMED ("not canonical") | V12 (`canonical.py:277`) | The signature is genuinely valid, so V5 passes. The bytes are not the canonical encoding of the value they parse to, so V12 rejects. This proves V12 does real work behind V5 |
| 6a | replay, no policy | ACCEPT / 0 | OK, release_seq 1 | V19 | Correct by spec: the release is authentic. v0.1 has no freshness policy |
| 6b | replay + floor | REJECT / 1 | ROLLBACK_DETECTED | V15 | 1 < 2. The "2" came from *you*. On a robot, something must store the last-installed sequence |
| 6c | floor without release-id | exit 2, usage error | none | lines 239-240 | A floor without a release line is meaningless, so there is no verdict |
| 7A | f1_demo | `verifies: True` ×3; check says "low-order (small-subgroup) point" | n/a | n/a | pyca alone accepts the identity key and the forged signature on every message |
| 7B | CLI trust-root | exit 1, "unacceptable Ed25519 public key: low-order…" | n/a | `cli.py:93-108` → `crypto.py:109-122` | |
| 7B | verify with hand-made root | REJECT / 1 | TRUST_ROOT_INVALID | V1 (`verify.py:147`) | |
| 7C | check disabled, forged release | **ACCEPT**, release_seq 99, over the 9.9 m/s tampered tree | OK | V19 | With no private key at all, a tampered release is accepted. One line of key validation is all that separates this from a total break |
| 8 | extra `backdoor.sh` | non-strict ACCEPT / 0; strict REJECT / 1 UNLISTED_FILE | | V18 | RT-H001's accept rule covers listed artifacts only, so non-strict ACCEPT is consistent with the hypothesis. Strict mode catches the extra file |
| 9 | pytest | 361 passed, 1 skipped, 1 xfailed (observed 2026-12-01) | | | One intermittent failure was seen once and not reproduced. See the run output file |

---

## Part 2: Assessment answers

### Q1 (Tier A, incremental hashing and binary data)
Must-hit:
- (a) **Same digest.** SHA-256 processes its input in 64-byte blocks with internal state. `update(a); update(b)` is defined to equal hashing `a‖b`, so chunk boundaries do not matter.
- (b) Memory stays flat (1 MiB) for any file size, including the 1 MB model weights or multi-GB real releases. `sha256_fd` also stops at size+1 bytes, which bounds work if a file grows during the read.
- (c) A bit flip preserves length, so size cannot see it. Any change to the input yields an unrelated digest, and finding a *different* input with the *same* digest is second-preimage hard (A2).

Level guide: (a)+(c) unaided = 3. Adding the internal-state/block explanation = 4.

### Q2 (Tier A, the problem)
Must-hit: SHA-256 is **unkeyed**, so anyone can recompute it. An attacker who controls the channel replaces both the file and the digest. You need the digest list to be **authenticated**: a digital signature over it, made with a private key the attacker lacks. The verifier must have obtained the **correct public key out of band** beforehand (the trust root). Better answers mention that an HMAC would let every verifier forge.

### Q3 (Tier A, keys and trust roots)
Must-hit: `key_id = lowercase hex(SHA-256(32-byte raw public key))`. It is a fixed-length name for a key. The value in the file is just text a person (or attacker) typed. If it were believed, a trust root could label key B with key A's id, so the verifier would report the wrong signer and V13 would bind manifests to the wrong identity. Recomputing makes the id a *function* of the key, so it cannot lie.

### Q4 (Tier B, canonical serialization)
Must-hit:
- A signature covers a **byte string**. Many byte strings parse to the same **value**.
- If non-canonical bytes were accepted, the signed bytes would not uniquely determine the value. Worse, two different **parsers** might read the same signed bytes as *different* values (for example duplicate keys, where Python keeps the last and another library keeps the first), so a publisher could sign something that robot A reads as one file list and robot B reads as another.
- V12 (`canonical.py:277`) re-serialises and demands byte equality. After that, exactly one value matches the bytes, whichever parser is used (Lemma 2).
- It is rejected even when the trusted key signed it (Exercise 5c), because the threat includes a careless or compromised **signing pipeline**, not just outsiders.

Level 3 needs the "two parsers, two values" point, not just "formatting must match".

### Q5 (Tier B, check order)
Must-hit: changing `release_seq` changes the manifest bytes, so the signature fails at V5, and V5 runs before parsing (V6) and before the rollback check (V15). Those later checks never run. Two reasons for the order:
1. **Attack surface.** The JSON parser runs only on bytes a trusted key signed. Before V5, untrusted input touches only a size cap, a regex and a dict lookup.
2. **Nothing unauthenticated is interpreted or reported.** No decision and no output field depends on unsigned content.

Acceptable third reason: determinism, since one mechanism handles every outsider tamper.

### Q6 (Tier B, fail-closed)
Must-hit: line **311** `return VerifyResult(True, "OK", ...)` is outside the `try` and is reached only if no exception was raised. An unexpected exception in `_check_artifact` propagates out of the loop, is caught at line 309 and returns `ok=False, IO_ERROR`. It can never fall through to 311.
Fail-open change, for example:
```python
except Exception as e:
    return VerifyResult(True, "OK", "verified with warnings", details)
```
(or a `pass` that then falls through to 311). Attack: any input that triggers an unexpected error *before* the failing check, such as a FIFO, a huge file, deep nesting or a permission error, would become an ACCEPT. The attacker no longer needs to defeat a check, only to crash one.

### Q7 (Tier B, EUF-CMA and threat model)
Must-hit: EUF-CMA means that even if the attacker can get the key holder to sign as many messages as they like, of their choosing, they still cannot produce a valid signature on **any message that was not signed**. In Exercise 3 the edited manifest is a new message, so producing a signature for it would be a forgery. Recomputing hashes makes the *manifest consistent with the files* but not *signed*. Assumptions that would let the attacker in: the **private key is compromised** (RT-H001 attacker model: "cannot obtain the publisher private key"), or Ed25519 is broken (A3), or the trust root was tampered with (E1). Name at least the key one.

### Q8 (Tier C, why test 10 is not a falsification)
Must-hit:
- (i) RT-H001 claims detection of **unauthorized modification**. A replayed older release is *authentic and unmodified*: it was signed by the trusted key, and its bytes match. The hypothesis says explicitly that acceptance would *not* prove "that the release is the newest or intended one (rollback/replay — see test 10)". The **falsification criterion** is "any of tests 2–9 accepted". Test 10 is outside it by construction.
- (ii) The prediction "test 10 accepts" was **locked and founder-signed before the run** (approvals.md G4; RT-E001 `prediction_digest`). An outcome that matches a pre-registered prediction cannot falsify the hypothesis it came with. Changing the scope *after* seeing results would be the problem, and that did not happen.
- (iii) If the claim were widened to "detects unauthorized modification **or stale releases**", then test 10 accepting **would falsify** the widened claim. Scope is part of the hypothesis.
- 10b: rollback is caught **only when an operator supplies** `--release-id` and `--min-sequence`. v0.1 stores no state and nothing supplies the floor automatically, and freeze attacks (withholding newer releases) are untouched. So "can be told to reject a known-older sequence" ≠ "prevents rollback". Also, 10b is an extension outside the locked prediction and is labelled so.

Level 3 requires (i)+(ii) in his own words. Level 4 also requires (iii) and the 10b nuance.

### Q9 (Tier C, artifact verification vs remote attestation)
Must-hit:
- **Artifact verification (C2/C3):** a *software verifier* (any machine, possibly not the robot) checks that *files on a disk*, as read at one moment, match a manifest signed by a trusted publisher key. The evidence is the publisher's signature plus file hashes. It is about **what was released**, not about any machine's state.
- **Remote attestation (C4/C5):** the *device itself*, via a **hardware root of trust** (TPM, TEE or secure boot measurements), produces signed **measurements of what it actually booted and loaded**, often with a **fresh nonce** from the remote verifier. A remote party appraises them against reference values (e.g. the IETF RATS architecture). It is about **the running machine's state now**.
- Additional mechanisms attestation needs that v0.1 lacks: a hardware-protected attestation key bound to the device, a measured boot/load chain, freshness (a nonce), and a verifier that appraises evidence remotely.
- Correction to the customer (model): "Not quite. RobotTrust v0.1 proves that the release files we checked are exactly the ones your vendor's key signed. It says nothing about what the robot actually loaded or is running now, and the files could change after the check. Proving the running state needs hardware-rooted attestation, which RobotTrust does not do today."

Red flag (score ≤ 2): any answer implying that an ACCEPT says something about the robot's runtime state.

### Q10 (Tier C, F1 and result fields)
Must-hit:
- (a) A = identity, so [k]A = identity for every k, whatever the message (the message enters only via k). With R = identity and S = 0: [0]B = identity = identity + identity. The equation holds for every message.
- (b) EUF-CMA is proved for keys from honest KeyGen, which lie in the prime-order subgroup with a secret scalar. The identity point has no secret, so it was never a key the theorem covers. "Valid signature" means "evidence that the holder of the private key signed" **only if the public key is honest**. A bad key makes "valid" vacuous.
- (c) `verify.py:147` → `crypto.public_key_from_hex` → `public_key_problem` (`crypto.py:90-106`) rejects non-canonical, small-order and off-curve encodings. Residual gap (`crypto.py:112-114`): **mixed-order** keys (prime-order point plus a torsion component) are not detected, since that needs a scalar multiplication. Honest keys never have torsion.
- (d) `key_id`/`key_label` come from the **trust root**, which is trusted local configuration selected by the lookup, not from manifest content. `release_id` comes from the **manifest**, and is reported only after V5 *and* V12 pass. Showing it after a V5 failure would echo attacker-controlled content as if it were fact.

Level 4 requires (a) worked algebraically and (b) stated in terms of "the assumption that the key is honest".

---

## Part 3: Topic → evidence mapping (for Agent 20's grading)

| Competency-record topic | Assessed by |
|---|---|
| Cryptographic hashing | Q1(c), Q2, Ex. 2 |
| Binary data & file representation | Q1(c), Ex. 2, Ex. 5 |
| Incremental hashing | Q1(a)(b) |
| Public/private keys | Q3, Ex. 1, Ex. 4 |
| Digital signatures (Ed25519) | Q7, Q10(a)(b) |
| Authenticated manifests | Q2, Q5, Q6, Ex. 3 |
| Canonical serialization | Q4, Ex. 5 |
| Trust roots | Q3, Q10, Ex. 7 |
| Threat modelling | Q7, Q6 (fail-open attack), Ex. 3–4 |
| Hypotheses & falsification | Q8, Ex. 6 |
| Experimental reproducibility | Q8(ii) (only partly) |
| Artifact verification vs attestation | Q9 |
