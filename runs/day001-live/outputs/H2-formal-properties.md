---
task: H2-formal-properties
agent: "04"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H2-formal-properties — summary

Deliverable: `research/formal/rt-h001-security-argument.md`. Classification: **completed but unverified**. It is a proof sketch, not a proof, and it needs review by Agent 11.

## Summary

1. **Accept predicate formalised** from spec §7 (V1–V19). The document defines a release-substitution game in which the attacker wins if the verifier accepts bytes that differ from every release the publisher signed. A reduction-style argument (**sketch**) gives `Adv ≤ Adv_EUF-CMA(Ed25519) + Adv_SPR/CR(SHA-256)` under six stated engineering assumptions: trust-root integrity, key secrecy and dedication, single-buffer/single-handle implementation, read-view = use-view, filesystem semantics, and parser determinism. Only EUF-CMA is needed, not SUF-CMA.
2. **Canonicalization.** The serializer is injective on valid manifests, because the parse∘ser round trip holds with no escapes and integer-only numbers. The **V12 byte-equality check** is what makes the interpretation of accepted bytes unique, whatever parser quirks exist.
3. **JCS claim.** The architect's argument is sound for the v1 value space. Observed: the from-spec serializer, `rfc8785` 0.1.4 and `jcs` 0.3.0 agree on the §8 example (473 bytes, SHA-256 `dfe1c2fa…6459`) and on 5 000 random valid manifests. Six non-canonical encodings of the same value are all rejected by V12. The general claim remains a hypothesis until a permanent test, including a non-Python JCS, is committed.
4. **Ed25519 in pyca 50.0.1 / OpenSSL 4.0.2 (observed):** cofactorless, rejects S ≥ L, does **not** reject small-order keys. The identity public key accepts a fixed signature on every message tried. Spec §6.2 would admit such a key into the trust root, so that configuration gives a universal forgery (finding **F1, high**).
5. **Domain separation.** The prefix is adequate, but the spec needs a prefix-free prefix format and a key-dedication rule (F3).
6. **Quantified.** SHA-256 collision ≈ 2^128 work (Pr ≤ 2^−129 at 2^64 queries). Multi-target second preimage ≈ 2^230. Ed25519 nominal 128 bits minus ≤ 6 bits for 64 trusted keys. The realistic risks are engineering, not cryptographic.
7. **Nine findings for Agent 06** (F1–F9), listed in §9 of the deliverable. The spec was not edited.

## Claims and evidence

| Claim | Label | Evidence |
|---|---|---|
| SHA-256 strengths: collision 128, second preimage 256 − L(M). FIPS 180-4 security statement | established | FIPS 180-4; csrc.nist.gov/projects/hash-functions (retrieved 2026-12-01) |
| Ed25519 EUF-CMA (ROM + ECDLP); RFC 8032 variant SUF-CMA | established | Brendel, Cremers, Jackson, Zhao, IEEE S&P 2021 |
| RFC 8032: cofactored equation specified, cofactorless "sufficient, but not required", S < L, ~128-bit | established | RFC 8032 §5.1.7, §1, §8.4, §8.5 |
| OpenSSL/PyCA are cofactorless and do not reject small-order points | established + observed | Chalkias et al., SSR 2020 (ePrint 2020/1244) and speccheck README; local run 2026-12-01 |
| Identity public key → universal forgery in pyca 50.0.1 | observed | Local run, deliverable Appendix B |
| KAV-C14N-1 = RFC 8785 on tested inputs | observed | Deliverable Appendix A |
| KAV-C14N-1 = RFC 8785 for all valid manifests | hypothesis | Argument in deliverable §5.4. Needs permanent test |
| Reduction `Adv_SUBST ≤ Adv_EUF-CMA + Adv_SPR/CR` | argument (proof sketch) | Deliverable §4. Not reviewed |
| pyca exposes no Ed25519ctx; count of small-order encodings incl. non-canonical | UNVERIFIED | Deliverable claims 13–14 |

Scratch work was done in `/tmp/h2f` in the cloud workspace and is not persisted. The scripts are reproduced in the deliverable's appendices. Nothing was committed.

## Open questions for the founder

1. Should F1 (reject low-order and non-canonical trust-root keys) block RT-E001, or be added as test 11? I recommend making it a blocker.
2. F5: should RT-H001 say "a trusted key" rather than "the publisher key", or should v1 scope keys to release lines? (G4 wording.)
3. Does the attacker model include a malicious contributor who influences what is signed? If so, the governing assumption is collision resistance (128-bit), not second preimage.
4. Will the publisher key be dedicated to RobotTrust (F3)?
5. Should a non-Python JCS implementation be required before the "JCS migration without re-signing" claim leaves the repository?
