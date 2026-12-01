---
task: H2-formal-properties
agent: "04"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# RT-H001: security properties and a reduction-style argument

*Program PR-002 · Categories: C2 (artifact integrity), C3 (release authenticity) · Type: formal argument (**proof sketch, not a proof**) · Spec under analysis: `projects/robottrust/docs/manifest-spec.md` (draft v1, Agent 06, run day001-live)*

Scope note (observed): RobotTrust v0.1 is specified but **not implemented** in this repository (no source files under `projects/robottrust/`). Everything below is about the **specification**. The cryptographic and JSON checks in §2.3 and §5.4 were run against third-party libraries in a scratch directory (`/tmp/h2f`, not persisted). They are not tests of KAV code.

Nothing here is new cryptography. SHA-256, Ed25519, EUF-CMA/SUF-CMA, RFC 8785 and the low-order-point issues are established results by others (cited where retrieved). The KAV contribution is limited to applying them to this profile and pointing out where the spec does not yet reduce to them.

---

## 1. Notation

- `B* `: finite byte strings. `‖`: concatenation. `H = SHA-256`. `P = "KAV-ROBOTTRUST-MANIFEST-v1\n"` (27 bytes).
- `V`: the set of **valid manifest values**, meaning abstract JSON values that meet spec §2 (exact members, types, regexes, ranges), §3 rules 1–5, §3 collisions (a)–(c), and strict ascending path order.
- `ser : V → B*`: KAV-C14N-1 (spec §4.1). `parse : B* → JSONValue ∪ {⊥}`: a strict parser meeting spec §4.3.
- A manifest value `v ∈ V` has entries `E(v) = {(p_j, n_j, h_j)}`, with paths that are pairwise distinct.
- `T`: the trust root, a finite map `key_id ↦ pk` (≤ 64 entries).
- `D`: the **read view** of the artifact root, a partial function `path ↦ B*`. `D(p)` is the byte sequence that V17 obtained by opening `p` with the §7.1 procedure and reading to EOF. `D(p) = ⊥` if the open failed in any way.
- `Vf_Ed(pk, m, σ)`: Ed25519 verification as implemented by pyca `cryptography` (§2.3).

## 2. Assumptions

### 2.1 Cryptographic assumptions (established primitives; assumed hard)

**A1. SHA-256 collision resistance.** No efficient adversary outputs `x ≠ x'` with `H(x) = H(x')`, except with negligible probability.
FIPS 180-4 states the design goal: it is "computationally infeasible … to find two different messages that produce the same message digest" (FIPS 180-4, Explanation section, retrieved 2026-12-01). NIST's hash-functions page lists a collision-resistance strength of **128 bits** for SHA-256 (csrc.nist.gov/projects/hash-functions, retrieved 2026-12-01).

**A2. SHA-256 second-preimage resistance.** Given a target `x` not chosen by the adversary, no efficient adversary finds `x' ≠ x` with `H(x') = H(x)`.
NIST lists the strength as **256 − L(M)** bits, with `L(M) = log2(len(M)/512)` for SHA-256 (same page). FIPS 180-4 limits messages to fewer than 2^64 bits and gives a 256-bit digest.
A2 is the relevant assumption when the attacker has **no influence** over the honest artifact bytes. A1 is needed when the attacker **can influence** what the publisher signs, for example a malicious contributor who plants one half of a colliding pair in the build.

**A3. Ed25519 unforgeability.** For a key pair generated honestly (`KeyGen` per RFC 8032 §5.1.5), no efficient adversary with a signing oracle outputs `(m*, σ*)` such that `Vf_Ed(pk, m*, σ*) = 1` and `m*` was never queried (**EUF-CMA**). The stronger variant also forbids a new `σ*` on a queried `m*` (**SUF-CMA**).
- Brendel, Cremers, Jackson and Zhao, "The Provable Security of Ed25519: Theory and Practice", IEEE S&P 2021 (retrieved via core.ac.uk and the CISPA publication page, 2026-12-01), prove EUF-CMA for Ed25519. The proof is in the random-oracle model for the internal hash (SHA-512), assumes ECDLP hardness on the curve, and is stated in their Theorems 1 and 3. They also prove that the RFC 8032 ("IETF") variant, which **rejects S ≥ L**, is SUF-CMA (Theorem 4). The original variant reduces S mod L and is therefore *not* SUF-CMA.
- RFC 8032 states the scheme "is intended to operate at around the 128-bit security level" (§1). It says signatures "are not malleable due to the verification check that decoded S is smaller than l" (§8.4). The verify procedure (§5.1.7) specifies the **cofactored** equation `[8][S]B = [8]R + [8][k]A'` and adds: "It's sufficient, but not required, to instead check `[S]B = R + [k]A'`" (the **cofactorless** equation).
- **Only EUF-CMA is needed for RT-H001.** An attack must make the verifier accept a *different message* (a different manifest). SUF-CMA only adds non-malleability of signature bytes, which matters if anyone uses signature bytes as identifiers. Nothing in v1 does.

**A3 is stated for honestly generated keys.** It says nothing about a public key that is a low-order point. See §2.3 and finding F1.

### 2.2 Engineering assumptions (no cryptographic argument possible)

| ID | Assumption | What breaks if it fails |
|---|---|---|
| **E1 Trust-root integrity** | `T` contains only public keys whose secret halves are held by intended publishers. Each key was generated by RFC 8032 KeyGen (so it has prime order L). | Anyone who controls an entry in `T` passes any release. A low-order entry lets *anyone* pass any release (§2.3). |
| **E2 Key secrecy and dedication** | The secret key is used only to sign `P ‖ ser(v)` for intended `v`. It is never used to sign other messages, in KAV or any other protocol. | EUF-CMA gives nothing if the attacker can obtain a signature on `P ‖ b*` through another oracle (§6). |
| **E3 Implementation conformance** | The verifier implements V1–V19 as specified. V5, V6, V12 and `manifest_sha256` all run on **one** in-memory buffer read once at V2. All V17/V18 opens are relative to **one** directory handle obtained at V16. | A re-read of the manifest file, or a re-resolution of the root path, creates a verification-internal TOCTOU (F4). |
| **E4 Read-view = use-view** | The bytes the consumer later loads for path `p` equal `D(p)`. | This is the verify-then-use gap (spec §2 of architecture, §9 of spec). It is out of scope for C2/C3 and belongs to C5. |
| **E5 Filesystem path semantics** | Opening `p` relative to the root with `O_NOFOLLOW` on every component names the same object that the consumer will open by `p`. | Case-insensitive or normalising filesystems, mount points, overlay or FUSE filesystems that return different bytes on different opens. Content is still verified, but only for the open that the verifier performed. |
| **E6 Parser determinism** | `parse` is a deterministic function and conforms to RFC 8259 on the restricted grammar of §5. | A parser that maps one byte string to different values on different runs or hosts would break Lemma 2. |

### 2.3 What pyca `cryptography` actually does (observed, 2026-12-01)

The environment used pyca `cryptography` **50.0.1**, whose wheel links **OpenSSL 4.0.2 (25 Aug 2026)**. That is a different OpenSSL from the system's 3.5.9. Commands were run in `/tmp/h2f`.

1. **S ≥ L is rejected.** I took a valid RFC 8032 TEST 1 signature (it reproduced the RFC value exactly) and replaced S with S + mL for m ∈ {1, 2, 7}. All three were rejected. *Observed.*
2. **Cofactorless equation; small-order components are not rejected.** I ran the 12 edge-case vectors of Chalkias, Garillot and Nikolaenko, "Taming the many EdDSAs" (SSR 2020, ePrint 2020/1244, retrieved 2026-12-01), from `novifinancial/ed25519-speccheck` `cases.json` (sha256 `08e47a36…0450`). The result was `0:V 1:V 2:V 3:V 4:X 5:X 6:X 7:X 8:X 9:X 10:X 11:V`. This is identical to the published rows for "PyCA" and "OpenSSL-3.0" in that repository's README. Vector 4 is "the main indicator for a cofactored verification equation", so a reject there means the implementation is **cofactorless**. Vectors 0–2 are accepted, so **small-order A and R are not rejected**. The paper's Table 5 marks OpenSSL-3.0 as SUF-CMA ✓ and SBS (strongly binding) ✗. *Observed (local run) + established (paper, README).*
3. **Universal forgery under a low-order trust-root key (observed).** `Ed25519PublicKey.from_public_bytes(01 00…00)` (the encoding of the neutral element) **loads without error**. The signature `R = 01 00…00, S = 0` then **verifies on every message tried** (3/3, including one that starts with `P`). Spec §6.2 only requires that `public_key` "decode as an Ed25519 point", and the neutral element does. **A trust root containing such a key accepts every release.** This does not contradict A3, because the key was not honestly generated. It shows that E1 must be enforced, not merely assumed (F1).

**Cofactored vs cofactorless nuance for RT-H001.** For an honestly generated (prime-order) A, an outside attacker cannot make the two equations disagree without already forging. A *publisher* can deliberately craft signatures with small-order components in R that one verifier accepts and another rejects. That affects cross-implementation **determinism**, which RT-E001 relies on when it compares reason codes. It does not affect unforgeability against outsiders (F9). The "for an honest A, an outsider cannot cause divergence" step is my argument (*hypothesis*). The paper's inconsistency examples all use mixed-order A or R, which is consistent with that argument but is not a proof of it.

---

## 3. The verifier's accept predicate (from spec §7)

Let `mb` be the manifest buffer (≤ 8 388 608 bytes) and `sb` the signature-file bytes. The inputs are `T`, `mb`, `sb`, the options `(strict, rid*, seq*)` and the read view `D`. Then:

```
Acc(T, mb, sb, D, opts) = 1  ⇔
  (V1)   T is valid per §6.2                                    and
  (V3)   sb ∈ L_sig = { "ed25519 " ‖ hex64(kid) ‖ " " ‖ hex128(σ) ‖ "\n" }   and
  (V4)   kid ∈ dom(T); let pk = T[kid]                          and
  (V5)   Vf_Ed(pk, P ‖ mb, σ) = 1                               and
  (V6–11) v := parse(mb) ≠ ⊥ and v ∈ V                          and
  (V12)  ser(v) = mb                                            and
  (V13)  v.publisher_key_id = kid                               and
  (V14)  rid* = null  or v.release_id = rid*                    and
  (V15)  seq* = null  or v.release_seq ≥ seq*                   and
  (V17)  ∀ (p, n, h) ∈ E(v):  D(p) ≠ ⊥ ∧ |D(p)| = n ∧ H(D(p)) = hex⁻¹(h)   and
  (V18)  strict ⇒ the walked tree contains no entry other than dirs, E(v) paths, and the manifest/sig inodes
```

Order and reason codes do not affect *whether* Acc holds. They only decide which code is reported. Two consequences follow directly from the predicate:

- **(C-a)** `Acc = 1 ⇒ mb = ser(v)` for a unique `v ∈ V` (Lemma 2, §5).
- **(C-b)** `Acc = 1 ⇒ ∃ pk ∈ T` (not necessarily "the publisher of `v.release_id`") with `Vf_Ed(pk, P ‖ ser(v), σ) = 1`. Keys in `T` are **not scoped** to release lines (F5).

## 4. Security game and reduction-style argument (proof sketch)

### 4.1 Game `SUBST` (release substitution)

1. The challenger runs KeyGen to obtain `(sk, pk)` and sets `T = {key_id(pk) ↦ pk}`. (The multi-key case is in §4.4.)
2. The adversary 𝒜 adaptively chooses artifact sets. For each one, the honest publisher builds `v_i ∈ V` from the bytes `A_i` (so `H(A_i(p)) = h` and `|A_i(p)| = n` for every entry) and returns `(mb_i = ser(v_i), σ_i)`, where `σ_i` signs `P ‖ mb_i`. Two sub-cases:
   - **SPR variant:** the `A_i` are sampled by the challenger; 𝒜 only sees them.
   - **CR variant:** 𝒜 chooses the `A_i` (a malicious contributor).
3. 𝒜 outputs `(mb*, sb*, D*)`, with `D*` the read view of a directory 𝒜 fully controls.
4. 𝒜 **wins** iff `Acc(T, mb*, sb*, D*, opts) = 1` **and** there is no `i` such that `mb* = mb_i` and `D*(p) = A_i(p)` for every `(p, ·, ·) ∈ E(v_i)`.

In words, 𝒜 wins if the verifier accepts bytes that differ from every release the publisher actually signed. That covers either a manifest that was never signed, or a signed manifest paired with different artifact bytes.

### 4.2 Claim (proof sketch only)

> Under E1–E6, for every 𝒜 in `SUBST` there are adversaries ℬ₁ and ℬ₂, with about the same running time, such that
>
> `Adv_SUBST(𝒜) ≤ Adv_EUF-CMA_Ed25519(ℬ₁) + Adv_X_SHA-256(ℬ₂)`
>
> where X = SPR (second preimage) in the SPR variant and X = CR (collision) in the CR variant.

**Sketch.** Suppose 𝒜 wins. By (C-a), `mb* = ser(v*)` for a unique `v* ∈ V`. There are two cases.

**Case 1: `mb* ∉ {mb_1, …, mb_q}`.** V5 passed, so `Vf_Ed(pk, P ‖ mb*, σ*) = 1`. Every oracle message has the form `P ‖ mb_i`, and `P ‖ x = P ‖ y ⇒ x = y`, so `P ‖ mb*` was never queried. ℬ₁ simulates the publisher with its EUF-CMA signing oracle on the messages `P ‖ ser(v_i)`, then outputs `(P ‖ mb*, σ*)`. This is a valid EUF-CMA forgery. *This step needs:* E1 (pk honestly generated, so A3 applies, unlike §2.3 item 3), E2 (no other oracle signs messages of the form `P ‖ ·`), and E3 (V5 verified exactly the buffer that V6/V12 interpreted).

**Case 2: `mb* = mb_i` for some `i`.** Then `v* = v_i`, because ser is injective (Lemma 1). By the win condition, some entry `(p, n, h)` has `D*(p) ≠ A_i(p)`. V17 passed, so `H(D*(p)) = h = H(A_i(p))`. That gives a SHA-256 collision `(D*(p), A_i(p))`. In the SPR variant `A_i(p)` was not chosen by 𝒜, so ℬ₂ (which embeds its SPR target as one artifact) wins the second-preimage game with probability ≥ Adv/(number of target files) under a guessing argument, or directly in the multi-target formulation of §7. In the CR variant ℬ₂ outputs the pair directly. The size check `|D*(p)| = n` adds nothing cryptographically. It only restricts the attacker to equal-length preimages.

**Where engineering takes over.** If E3–E5 fail, `D*` is not the bytes the consumer uses, or V5 and V12 saw different buffers. In that case 𝒜 can "win" in practice without breaking A1–A3. Those events are not bounded by the inequality, so they must be controlled by implementation review and tests, not by cryptography.

**What is *not* claimed.** This is not a machine-checked or peer-reviewed proof. In particular, (i) the A3 bound depends on the random-oracle model for SHA-512, as in Brendel et al.; (ii) "efficient" and "negligible" are informal here; and (iii) the reduction treats parse/ser as the mathematical functions defined in §5, not as any particular code.

### 4.3 Canonicalization as a separate failure mode

The task brief lists "canonicalization is non-injective" as a third escape. In the sketch above it enters Case 2 through the step `mb* = mb_i ⇒ v* = v_i`, and implicitly also the requirement that the verifier and publisher **interpret** `mb_i` identically. If `parse` could map `mb_i` to two different values on two different hosts (E6 fails), an attacker would not need to change any bytes. The same signed manifest would be read as listing different files. §5 argues that this cannot happen for the v1 grammar, provided V12 is enforced.

### 4.4 Several trusted keys

If `|T| = k` with independently generated keys, Case 1 yields a forgery under *some* key. A standard guessing reduction loses at most a factor `k ≤ 64 = 2^6`, which is 6 bits against a nominal 128-bit level. The more important point is semantic, not quantitative. `Acc = 1` proves that **some** trusted key signed, not that the key associated with this product signed. Any trusted publisher can sign any `release_id` (F5).

---

## 5. Is the canonical serialization injective?

### 5.1 Two directions

The task asks two questions:
(Q1) Can two distinct values `v ≠ v' ∈ V` give the same bytes? That is, is `ser` injective on V?
(Q2) Can one byte string be interpreted as two different manifests? That is, is the interpretation of *accepted* byte strings unique?

### 5.2 Lemma 1 (ser is injective on V). *Argument.*

For every `v ∈ V`, `ser(v)` is a JSON text (RFC 8259) in which:
- every string token is `"` + characters from printable ASCII minus `"` and `\` + `"`. This holds because the §2 regexes and the §3 alphabet admit only `[A-Za-z0-9._+/:-]` and the literal schema string. So the closing quote is the first `"` after the opening one, and the token's decoded value is its raw content;
- every number token matches `0|[1-9][0-9]*` and denotes exactly one integer;
- there is no whitespace, and object members appear once each.

The JSON grammar is unambiguous, so a conforming `parse` satisfies `parse(ser(v)) = v` (round trip). Hence `ser(v) = ser(v') ⇒ v = parse(ser(v)) = parse(ser(v')) = v'`. ∎ (sketch)

Two subtleties are covered by the definition of V. First, the `artifacts` *list* is in bijection with the *set* of entries, because V requires strictly ascending byte order. Two manifests that differ only in entry order cannot both be in V. Second, JSON objects are unordered, and ser fixes one order, so no two member orders are both produced.

### 5.3 Lemma 2 (unique interpretation of accepted bytes). *Argument.*

If V12 passes, `mb = ser(parse(mb))`, so `mb ∈ ser(V)`. By Lemma 1 and the round trip, every conforming parser returns the same `v` for `mb`. Any "parser differential" (duplicate keys, `\u` escapes, `\/`, whitespace, BOM, number spellings, NaN) produces a byte string that is **not** in `ser(V)`, and V12 rejects it whichever value a particular parser happened to return. V12 is therefore the load-bearing check. The §4.3 parser rules are useful defence in depth, but V12 alone forces uniqueness, *provided* the serializer itself is correct (E3) and never emits escapes.

Residual risk: a buggy serializer *shared* by builder and verifier (architecture §1 "Dependency rule") would make both sides agree on wrong bytes. Lemma 2 says nothing about that case. Hence the independent-implementation test below.

### 5.4 The JCS-compatibility claim (spec §4.2)

The architect claims that for every valid v1 manifest, KAV-C14N-1 bytes equal the RFC 8785 (JCS) output.

**Assessment of the argument.** It is sound for V. The three reasons given in §4.2 (ASCII keys, so UTF-16 order equals byte order; no string needs escaping; integers ≤ 2^53−1 print as plain digits) cover the three places where JCS differs from a naive sort-keys/no-whitespace dump. One further point is needed and holds: JCS emits printable ASCII other than `"` and `\` unescaped. All V-strings satisfy this. The argument applies **only to V**. It does not hold for the trust-root file, which is not canonical and whose `label` admits more characters, and it does not hold for any future schema with non-ASCII or floats.

**Test run (observed, 2026-12-01).** I wrote a serializer directly from §4.1 (not `json.dumps`) and compared it against two independent JCS libraries from PyPI, `rfc8785` 0.1.4 and `jcs` 0.3.0:
- spec §8 worked example: from-spec serializer = `rfc8785` = `jcs` = the 473 spec bytes. SHA-256 was `dfe1c2fa…6459`, matching the spec;
- 5 000 random valid manifests (seed 20261201; 1–30 entries; segment lengths up to 255; integers including 0, 1, 2^31, 2^32 and 2^53−1): all three outputs identical, and `parse(ser(v)) = v` and `ser(parse(b)) = b` held for all of them. The generator did not enforce collision rules (b)/(c) or calendar validity, which do not affect serialization;
- ordering edge case `- .a A Z _ a a-b a.b a_b z`: identical;
- six non-canonical encodings of the same value (space after colon, `e` escape, trailing LF, duplicate key, `\/`, reversed key order): Python `json` parsed **all six to the same abstract value**, and the V12 re-serialize-and-compare check **rejected all six**.

Label: **observed** for these inputs; the general claim is still a **hypothesis**, now strongly supported. The script is in Appendix A.

**Proposed permanent test (for Agent 07 / RT-E001):** commit (1) a vector file of N fixed manifests with their expected bytes, generated by the from-spec serializer *and* checked against `rfc8785` (and ideally a non-Python JCS such as the reference Java or JS implementation); (2) a property test that, for randomly generated `v ∈ V` including boundary integers and all 65 path characters, asserts `ser(v) == rfc8785.dumps(v)` and `ser(parse(b)) == b`; (3) negative vectors for each non-canonical variant above, expecting `SIGNATURE_INVALID` when signed over the original bytes and `MANIFEST_MALFORMED` when re-signed over the variant bytes (this exercises V12 behind V5).

## 6. Domain separation: `P = "KAV-ROBOTTRUST-MANIFEST-v1\n"`

**What it achieves.** If a publisher key signs only messages of the form `P_t ‖ x` for registered KAV types `t`, and the prefixes form a **prefix-free** set, then a signature on a type-t message cannot be valid as a type-t' message. If `P_t ‖ x = P_t' ‖ y` and neither prefix is a prefix of the other, then `P_t = P_t'`. The prefix also versions the format: a v2 prefix ensures v1-signed bytes are never interpreted under v2 rules.

**Assessment.**
1. The spec says only that future types "MUST use a **different** prefix" (spec §5). Different is not sufficient; prefix-freeness is. For example, `P' = "KAV-ROBOTTRUST-MANIFEST-v1\nX"` is different but overlaps. Requiring every prefix to match `^KAV-[A-Z0-9-]+-v[0-9]+\n$`, with no other LF, makes the set prefix-free automatically, because each prefix ends at its first LF (F3).
2. **Cross-protocol use of the same key is not addressed.** Pure Ed25519 with an empty context has no built-in domain tag. RFC 8032 §8.6 even notes that one key pair can be used across Ed25519/ctx/ph. If the publisher key is also used for, for example, git commit signing or another protocol that signs attacker-influenced raw bytes, that other protocol could act as a signing oracle on a message starting with `P{`. The prefix makes this unlikely in practice, but the guarantee requires a **key-dedication rule** (E2), which the spec does not state (F3).
3. **Ed25519ctx would provide the same separation natively.** RFC 8032 §8.3 recommends a context be "a constant string specified by the protocol". The prefix approach is equivalent under E2 and avoids library support issues. pyca `cryptography` does not, to my knowledge, expose Ed25519ctx (UNVERIFIED). Keeping pure Ed25519 + prefix is reasonable. This is a design note, not a defect.
4. The prefix ends in LF and canonical manifests begin with `{`, so `P ‖ mb` parses unambiguously into prefix and manifest. Combined with V12, the message determines the manifest uniquely.

## 7. Quantification (calculations shown)

| Quantity | Calculation | Result |
|---|---|---|
| Generic SHA-256 collision (CR variant) | Birthday bound: after q evaluations, Pr[collision] ≤ q²/2^257. For q = 2^64: 2^128/2^257 | **≤ 2^−129**. Work for success probability ≈ ½ is ≈ 2^128 (NIST: 128-bit strength) |
| Work for Pr[collision] = 2^−32 | q ≈ √(2 · 2^256 · 2^−32) = 2^((1+256−32)/2) | **≈ 2^112.5** evaluations |
| Generic second preimage, multi-target (SPR variant) | An attacker succeeds if any of t honest files is matched. Per trial ≈ t/2^256. With t = 65 536 entries × 2^10 releases = 2^26 targets: 2^26/2^256 | **2^−230 per trial**, about 2^230 work |
| NIST long-message second-preimage strength | 256 − log2(len/512). For the largest allowed artifact, 2^53 bytes = 2^56 bits: log2(2^56/512) = 47 | **≈ 209 bits** |
| Ed25519 forgery | RFC 8032: nominal 128-bit strength. Multi-key loss ≤ log2(64) = 6 bits | **≈ 122 bits** worst-case nominal (*argument*, not a proven tight bound) |
| Low-order trust-root key | §2.3 item 3: the forgery succeeds with probability 1 and no work | **0 bits** (F1) |

The low-order-key line is the point of the table. The cryptographic margins are far larger than anything RT-E001 could exercise, and the realistic failure modes are E1–E6.

## 8. What the argument does not cover

- **Replay / rollback / freeze.** `SUBST` counts replaying an authentic older `(mb_i, σ_i, A_i)` as *not* a win, by design. The verifier keeps no state. `min_release_seq` is a manual floor, and nothing prevents an attacker from withholding newer releases (freeze). This is RT-E001 test 10, expected to accept.
- **Cross-release-line and cross-publisher substitution** when `expected_release_id` is not set, or when several keys are trusted (F5).
- **Key compromise, rotation, revocation** (C6). Once `sk` leaks, Case 1 no longer needs a forgery.
- **Trust-root provisioning** (E1). Who wrote `trust-root.json`, and how, is outside the argument.
- **Verify-then-use TOCTOU, runtime, loading** (C5); **hardware attestation** (C4). An `OK` is a statement about bytes read once, not about what runs.
- **Malicious or buggy publisher.** A correct signature on malicious artifacts is a successful verification (C8, C7).
- **Unlisted files** in non-strict mode. They are outside `E(v)` and therefore outside the property.
- **Side channels, fault attacks and implementation bugs** in pyca/OpenSSL beyond the behaviours observed in §2.3.
- **Availability.** An attacker can always cause a reject. Nothing here bounds denial of service.

## 9. Findings for the architect (Agent 06)

Severity scale: **H** = the argument fails in a reachable configuration; **M** = the argument relies on a requirement the spec does not state; **L** = determinism or availability only.

| # | Sev | Finding | Suggested spec change |
|---|---|---|---|
| **F1** | **H** | §6.2 accepts any `public_key` that "decodes as an Ed25519 point". Low-order points decode. *Observed:* with the identity encoding `01 00…00`, pyca 50.0.1/OpenSSL 4.0.2 accepts `(R = identity, S = 0)` on every message tried. A trust root containing such a key (a placeholder, a mistake, or a tampered provisioning template) accepts **any** release, and that failure is silent. pyca also accepted a non-canonical A encoding (speccheck vector 11). | V1 MUST reject trust-root keys that are (i) non-canonically encoded (y ≥ p, or x = 0 with sign bit set) or (ii) of small order. A fixed blocklist of the small-order encodings is enough. Generate the list in a test rather than copying it (count of encodings incl. non-canonical: UNVERIFIED). Add negative vectors. |
| **F2** | M | "Regex is anchored" is ambiguous. *Observed:* Python `re.match(r'^…$', "abc\n")` matches, because `$` matches before a final LF. V12 currently catches this for manifest strings: an escaped `\n` cannot round-trip, and a raw LF is invalid JSON. Key_id recomputation and the fixed 202-byte length catch it elsewhere. So no exploit exists today, but correctness depends on a backstop. | State "full-string match (e.g. Python `re.fullmatch`, `\A…\z`); `$` that matches before a trailing newline MUST NOT be used." |
| **F3** | M | Domain separation needs (a) a prefix-free prefix set, not just "different" prefixes, and (b) key dedication. Neither is stated (§6). | §5: "Every KAV signing prefix MUST match `^KAV-[A-Z0-9-]+-v[0-9]+\n$`. A RobotTrust publisher key MUST NOT sign any message that does not begin with a registered KAV prefix." |
| **F4** | M | Single-buffer and single-handle requirements are implicit. V2 "reads the manifest file", and V5, V6 and V12 refer to `manifest_bytes`. V16 says the root is "resolved once" but does not require a held directory fd for V17/V18. A re-read or a re-resolution reopens a TOCTOU *inside* verification, which breaks Case 1 of §4.2. | "V5, V6, V12 and `manifest_sha256` MUST operate on the single buffer read at V2. V16 MUST open the root as a directory handle, and V17/V18 MUST resolve every path relative to that handle." |
| **F5** | M | Trust-root keys are unscoped. `OK` proves "some trusted key signed this `release_id`", not "the publisher of this release line signed". With `expected_release_id` unset, any authentic release from any trusted key is accepted. | Either restate RT-H001/§9 as "a trusted key", or add an optional per-key `release_id` allow-list (v2). Recommend the CLI warn or require `expected_release_id` when `|T| > 1`. |
| **F6** | L | Schema bounds are inconsistent with the 8 MiB limit. *Calculated:* with maximal header fields and 16-digit sizes, 65 536 entries need 9.4 MB at 32-char paths and 74.4 MB at 1024-char paths. Under 8 MiB the limit is about 58 000 or about 7 400 entries respectively. A schema-valid manifest can therefore be signed and then always rejected. | Make the builder and signer enforce the 8 MiB limit, or derive one bound from the other. |
| **F7** | L | Collision rule (c) is not case-folded. `A` and `a/b` pass V10 but cannot coexist on a case-insensitive filesystem. The result is fail-closed (`ARTIFACT_MISSING`/`PATH_UNSAFE`), so this affects only portability and determinism. | Apply (c) after ASCII lower-casing as well. |
| **F8** | L | On case-insensitive filesystems in non-strict mode, the guarantee is about "the bytes returned by opening `p`", not about directory-entry names (E5). This is correct, but not stated. | Add one sentence to §9. |
| **F9** | L | The verification equation is not pinned. RFC 8032 allows cofactored or cofactorless. pyca/OpenSSL is cofactorless (observed). A second implementation (e.g. a Zebra-style cofactored one) can disagree on **publisher-crafted** signatures with small-order components in R. That breaks the "first failure wins / identical codes across implementations" property RT-E001 relies on, but not outsider unforgeability. | Pin "cofactorless `[S]B = R + [k]A`, S < L, canonical R" for v1. Include speccheck vectors 0–11 with expected verdicts in the test suite. |

## Claims and evidence

| # | Claim | Label | Evidence / source |
|---|---|---|---|
| 1 | FIPS 180-4 states that SHA-2 makes it computationally infeasible to find a message with a given digest or two messages with the same digest. SHA-256 messages are < 2^64 bits and digests 256 bits | established | NIST FIPS 180-4, Explanation and §1, nvlpubs.nist.gov, retrieved 2026-12-01 |
| 2 | SHA-256 security strengths: collision 128, preimage 256, second preimage 256 − L(M) | established | csrc.nist.gov/projects/hash-functions, retrieved 2026-12-01. (SP 800-107r1 is scheduled for withdrawal per its CSRC page) |
| 3 | Ed25519 is EUF-CMA (ROM, ECDLP). The RFC 8032 variant with S < L is SUF-CMA. The original (S mod L) variant is not SUF-CMA | established | Brendel, Cremers, Jackson, Zhao, IEEE S&P 2021, Theorems 1, 3, 4, retrieved via core.ac.uk/download/337382317.pdf and the CISPA publication page |
| 4 | RFC 8032 specifies the cofactored equation, says the cofactorless one is "sufficient, but not required", requires S < L, states ~128-bit security, and says S < L makes signatures non-malleable | established | RFC 8032 §1, §5.1.7, §8.4, §8.5, rfc-editor.org, retrieved 2026-12-01 |
| 5 | OpenSSL-3.0 and PyCA are cofactorless, reject S ≥ L, and accept small-order A/R. Only LibSodium rejects small-order components (among the libraries tabulated) | established | Chalkias, Garillot, Nikolaenko, SSR 2020 (ePrint 2020/1244) Table 5; ed25519-speccheck README, retrieved 2026-12-01 |
| 6 | pyca `cryptography` 50.0.1 (OpenSSL 4.0.2) rejects S + mL for m ∈ {1,2,7}; gives `V V V V X X X X X X X V` on speccheck vectors 0–11 | observed | Local run in `/tmp/h2f`, 2026-12-01. cases.json sha256 `08e47a36d9aead288664930505584f353fff113ab854f2800db1e4f5b3540450`. Not persisted; re-run from Appendix B |
| 7 | pyca accepts the identity point as a public key and the signature (identity, 0) on arbitrary messages | observed | Same run, 3/3 messages. Appendix B |
| 8 | KAV-C14N-1 = RFC 8785 for the §8 example and 5 000 random valid manifests (two JCS libraries) | observed (for those inputs) | Appendix A, `rfc8785` 0.1.4, `jcs` 0.3.0, seed 20261201 |
| 9 | KAV-C14N-1 = RFC 8785 for **all** of V | hypothesis (supported by §5.4 argument + claim 8) | Needs the permanent test in §5.4 and a non-Python JCS |
| 10 | ser is injective on V; V12 forces unique interpretation of accepted bytes | argument (proof sketch) | §5.2–5.3. Six non-canonical variants all rejected by V12 (observed, Appendix A) |
| 11 | `Adv_SUBST ≤ Adv_EUF-CMA + Adv_SPR/CR` under E1–E6 | argument (proof sketch, **not a proof**) | §4. Needs review by Agent 11 |
| 12 | For an honestly generated key, an outsider cannot cause cofactored/cofactorless divergence without forging | hypothesis | §2.3. Not checked against literature in detail |
| 13 | pyca does not expose Ed25519ctx | UNVERIFIED | Would be verified by reading the pyca API docs |
| 14 | Number of small-order encodings including non-canonical ones | UNVERIFIED | Derive by enumeration in a test |
| 15 | Calculations in §7 and F6 | observed (arithmetic) | Python run in `/tmp/h2f`, values shown in §7 |
| 16 | v0.1 is not implemented in this repository | observed | `projects/robottrust/` contains only `README.md` and `docs/` |

## Open questions for the founder

1. **F1 (high).** Should a hardened trust-root validator (rejecting low-order and non-canonical keys) block the start of RT-E001, or should it be added as RT-E001 test 11? I recommend making it a blocker. It is the only configuration found where the property fails outright.
2. **F5.** Should RT-H001's wording change from "the trusted publisher key" to "a trusted key", or do you want per-key release-line scoping in v1? This is a G4 claim-wording decision.
3. **Collision vs second preimage.** Does RT-H001's attacker model include a malicious *contributor* who influences what the publisher signs? If yes, the relevant assumption is A1 (128-bit), not A2.
4. **Key dedication (F3).** Will the founder-held publisher key be used only for RobotTrust? If not, Ed25519ctx or a separate key is needed.
5. Should the JCS equivalence test (§5.4) include a non-Python JCS implementation before the "migrate to JCS without re-signing" claim leaves the repository?

---

## Appendix A — JCS-equivalence and V12 check (as run)

Run with `python -I jcs_check.py "<spec §8 manifest>" 5000` in a venv with `rfc8785==0.1.4` and `jcs==0.3.0`.

```python
import json, random, string, sys, hashlib
import rfc8785, jcs
ALPH = string.ascii_letters + string.digits + "._-"
def ser(v):                      # written from manifest-spec §4.1 only
    if isinstance(v, dict):
        ks = sorted(v.keys(), key=lambda k: k.encode("ascii"))
        return "{" + ",".join('"%s":%s' % (k, ser(v[k])) for k in ks) + "}"
    if isinstance(v, list): return "[" + ",".join(ser(x) for x in v) + "]"
    if isinstance(v, bool): raise TypeError
    if isinstance(v, int): return str(v)
    if isinstance(v, str):
        assert all(0x20 <= ord(c) < 0x7f and c not in '"\\' for c in v); return '"' + v + '"'
    raise TypeError(type(v))
def rseg(r):
    while True:
        s = "".join(r.choice(ALPH) for _ in range(r.choice([1,1,2,3,8,40,255])))
        if s not in (".", ".."): return s
def rpath(r):
    while True:
        p = "/".join(rseg(r) for _ in range(r.randint(1,4)))
        if len(p) <= 1024: return p
def rint(r, lo): return r.choice([lo, lo+1, 9, 10, 2**31, 2**32, 2**53-1, r.randint(lo, 2**53-1)])
def rmanifest(r):
    paths = set()
    while len(paths) < r.randint(1, 30): paths.add(rpath(r))
    arts = [{"path": p, "sha256": "".join(r.choice("0123456789abcdef") for _ in range(64)),
             "size": rint(r, 0)} for p in sorted(paths, key=str.encode)]
    return {"schema": "kav.robottrust.manifest/1",
            "release_id": r.choice(string.ascii_lowercase + string.digits) + "".join(r.choice(string.ascii_lowercase+string.digits+"._-") for _ in range(r.randint(0,127))),
            "release_seq": rint(r, 1),
            "release_version": r.choice(string.ascii_letters+string.digits) + "".join(r.choice(string.ascii_letters+string.digits+".+_-") for _ in range(r.randint(0,63))),
            "publisher_key_id": "".join(r.choice("0123456789abcdef") for _ in range(64)),
            "created": "%04d-%02d-%02dT%02d:%02d:%02dZ" % (r.randint(0,9999), r.randint(1,12), r.randint(1,28), r.randint(0,23), r.randint(0,59), r.randint(0,59)),
            "artifacts": arts}
def check(v):
    a = ser(v).encode("ascii")
    assert a == rfc8785.dumps(v) and a == jcs.canonicalize(v)
    assert json.loads(a) == v and ser(json.loads(a)).encode() == a
    return a
# 1) spec §8 example; 2) N random manifests (seed 20261201); 3) ordering edge cases;
# 4) non-canonical variants: same value under json.loads, but ser(parse(b)) != b  (V12 rejects)
```

The full script also builds the six variants listed in §5.4 and prints, for each, whether it has the same abstract value and whether V12 rejects it. Output:

```
spec §8 example: ser==rfc8785==jcs==file bytes: True 473 dfe1c2fa7deee537493c37f35af06cb189e0fd6e4f08aa1341e6f85af37f6459
5000 random valid manifests: KAV-C14N-1 == rfc8785 == jcs, round-trip OK (seed 20261201)
ordering edge cases ok: ['-', '.a', 'A', 'Z', '_', 'a', 'a-b', 'a.b', 'a_b', 'z']
  variant 'space after colon': same abstract value=True, rejected by V12=True
  variant 'unicode escape': same abstract value=True, rejected by V12=True
  variant 'trailing newline': same abstract value=True, rejected by V12=True
  variant 'duplicate key (last wins in Python json)': same abstract value=True, rejected by V12=True
  variant 'escaped slash': same abstract value=True, rejected by V12=True
  variant 'key order swapped': same abstract value=True, rejected by V12=True
```

## Appendix B — Ed25519 behaviour checks (as run)

```python
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
L = 2**252 + 27742317777372353535851937790883648493
k = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(
    "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"))   # RFC 8032 TEST 1
sig = k.sign(b""); R, S = sig[:32], int.from_bytes(sig[32:], "little")
for m in (1, 2, 7):   # all raised InvalidSignature
    k.public_key().verify(R + (S + m*L).to_bytes(32, "little"), b"")
ident = bytes([1] + [0]*31)               # neutral element encoding
pk = Ed25519PublicKey.from_public_bytes(ident)          # loads without error
pk.verify(ident + bytes(32), b"KAV-ROBOTTRUST-MANIFEST-v1\n{}")   # ACCEPTED
# speccheck: for each case in cases.json -> Ed25519PublicKey.from_public_bytes(pub).verify(sig, msg)
# result: 0:V 1:V 2:V 3:V 4:X 5:X 6:X 7:X 8:X 9:X 10:X 11:V
```
