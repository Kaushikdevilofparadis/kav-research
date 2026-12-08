---
evaluation: EV-007
subject: RobotTrust v0.1.3 challenge-response (challenge.py, 25f1569) and RT-H003 / RT-E005 (pre-registration 5ad082d, harness 2250fe8 + 5615be9, baseline ca7a741, treatment c10950e)
reviewer: 11-adversarial-security-researcher + 13-scientific-reviewer   # authored none of the subject
reviewer_run: day008 D8-review (subagent session; this agent wrote no runs/<run-id>/log.jsonl record, so the caller must record the run)
date: 2026-12-08
verdict: accept-with-changes
task: D8-review
agent: 11-adversarial-security-researcher, 13-scientific-reviewer
run: day008
provider: claude-agent-tool
model: claude-opus-5-5
status: draft
claims_reviewed_by: null
---

# Review of RobotTrust v0.1.3 challenge-response and RT-E005

## Summary
- **The result reproduces exactly.** I reran both arms. All 61 per-row outcomes match the committed files, and so do both outcome fingerprints.
- **The pre-registration is sound.** The predictions were pushed to GitHub before anything else.
- **Commit 5615be9 is legitimate.** It cannot have changed any outcome (shown below).
- **The code has no critical or high finding.** Two medium weaknesses are unfixed:
  - The nonce store grows without bound (EV7-01).
  - The single-use check is not atomic, so two concurrent `verify()` calls on one response can both return OK. I observed this with the real clock (EV7-02).
- **Two scenarios do not test what they name.** If the verifier-id check or the domain-separation prefix were removed, E5-4 and E5-6 would still reject (EV7-07).
- **The baseline is a by-construction negative control, not an informative comparator.** Its "40/40 replays accepted" is one call repeated 40 times (EV7-08).
- **The threat model has one stale paragraph and claims "addressed" ahead of G4** (EV7-10).

## Claims under review
| Claim (verbatim or close) | Where | Label |
|---|---|---|
| "A verifier that (a)…(b)… will **reject** (1)–(6)… It will **accept** a correct response to its own live challenge." | RT-H003 | hypothesis |
| Locked predictions table E5-V … E5-6 | RT-E005.md | prediction |
| "61/61 predictions matched; 40/40 replays accepted" | ca7a741 message | observed (reproduced) |
| "61/61 predictions matched; 60/60 attack cases rejected" | c10950e message | observed (reproduced) |
| "the verifier issues a single-use, expiring 256-bit nonce and the robot signs an answer bound to that nonce and verifier" | README l.103 | observed for single-threaded use; see EV7-02, EV7-03 |
| "Identity: addressed in v0.1.3 for live proofs … (RT-E005, pending review)" | threat-model §7 | claim needing G4 |
| "The verifier remembers every nonce it issued and accepts each one at most once" | challenge.py docstring | false under concurrency (EV7-02); "remembers every nonce" is literally true and is EV7-01 |
| "Treatment-arm call only; corrected before any treatment run." | 5615be9 message | UNVERIFIED (see method §1) |

## Method check (Agent 13)

### 1. Commit order and 5615be9
`git log` order: 5ad082d (RT-H003 + RT-E005.md) → 2250fe8 (harness) → ca7a741 (baseline results) → 5615be9 (harness fix) → 25f1569 (v0.1.3 code + tests + docs) → c10950e (treatment results). RT-H003.md and RT-E005.md are unchanged since 5ad082d (`git diff 5ad082d HEAD` is empty for both).

The GitHub activity API (`repos/…/activity`, observed today) gives these push times:

| Push time (UTC) | Head after the push | Commits made public |
|---|---|---|
| 10:31:27 | 5ad082d | Predictions alone |
| 10:32:19 | ca7a741 | Harness and baseline together |
| 10:34:30 | c10950e | 5615be9, 25f1569 and c10950e together |

So:
- **Externally evidenced:** the predictions came first. This is the claim that matters, and it holds.
- **Only local commit order (author-controlled timestamps):** that the harness came before the baseline run, and that 5615be9 and the implementation came before the treatment run. All six commits span 3.5 minutes. 5615be9 already relies on how the not-yet-committed `respond()` defaults `machine_id` (it echoes the challenge's id). That suggests the implementation existed locally before 25f1569. This is legitimate under API-first development, but it means "implementation after harness" is commit order, not evidence of authoring order.

**Is 5615be9 legitimate? Yes.**
- **What it changed:** before the fix, the "honest robot-002" sub-case called `respond(ch, robots["robot-002"])`. That echoes `robot-001`, so the sub-case was byte-for-byte the same scenario as the "lying" sub-case.
- **Evidence it cannot have changed any outcome:**
  - The prediction (`REJECT:MACHINE_MISMATCH`) is the same either way.
  - I ran the pre-fix harness (`git show 2250fe8:…`) against v0.1.3. It produces the identical outcome fingerprint `db8e5b98…` and 10/10 MACHINE_MISMATCH.
- **Effect:** the fix only changes *which* check fires (C12 instead of C7). That is a real gain: mutant M5 below, which removes C12, is detected only with the fix.

**Required:** add a one-line disclosure to RT-E005, saying the claim "corrected before any treatment run" is unverifiable from public records but outcome-neutral by the reproduction above.

### 2. Predictions vs. table; reproduction
- **Predictions:** `PREDICTIONS` in the harness matches the RT-E005.md table exactly, including the E5-6 two-code allowance.
- **Baseline:** reproduced in a `git worktree` at ca7a741 (`robottrust` 0.1.2, no `challenge.py`), output in `/tmp/d8-baseline.json`. The worktree was removed afterwards.
- **Treatment:** reproduced at HEAD 67c77cc, output in `/tmp/d8-treatment.json`.
- **Comparison:** both arms are 61/61 rows equal on (id, instance, input, actual). Fingerprints match: baseline `255b7d22330e4550`, treatment `db8e5b9841890df4`. Keys are random, but outcomes are deterministic. The committed results record a clean tree at 2250fe8 (baseline) and 25f1569 (treatment).

### 3. Does each scenario test what it names? (mutation check, reviewer, NOT pre-registered)
Method: for each mutant, I applied one edit to a `/tmp` copy of `challenge.py` and reran the treatment arm (script `/tmp/d8-scripts/mutants.py`).

| Mutant (defence removed) | Attack rows accepted | Detected by RT-E005? |
|---|---|---|
| M1 single-use (C13) | E5-1 ×10 | yes (falsifies) |
| M2 expiry (C14) | E5-3 ×10 | yes |
| M3 verifier-id check (C8) | none: E5-4 still rejects with NONCE_MISMATCH | **no.** Shows only as a reason-code mismatch, which the rules count as a rejection |
| M4 nonce match (C10) | E5-2 ×10 | yes |
| M5 challenge machine (C12) | E5-5 ×5 | yes (thanks to 5615be9) |
| M6 RESPONSE_PREFIX := IDENTITY_PREFIX | none | **no.** Not even a code mismatch |
| M7 issued-challenge integrity (C11 byte compare) | none | **no** (covered by unit test `test_tampered_session_challenge_is_unknown`) |
| M8 label binding (C7) | E5-5 ×5 | yes |

What this means:
- E5-1, E5-2, E5-3 and E5-5 can falsify RT-H003.
- E5-4 is rejected because of the nonce, whatever happens to the verifier binding.
- E5-6 is rejected because the presented bytes differ from anything the robot signed under RESPONSE_PREFIX, whatever the prefix is. A Day-3 statement signed under IDENTITY_PREFIX can never verify as a response unless the prefixes are equal. Even then, the bytes would fail the response schema check.
- The hypothesis statements (4) and (6) still hold as stated. RT-E005 simply gives no evidence that the verifier-id field or the prefix is what makes them hold.
- The unit tests `test_answer_for_another_verifier` and `test_response_signed_under_identity_prefix_rejected` do detect M3 and M6.

### 4. Is the baseline fair?
- **No straw man is being knocked down.** v0.1.2 static statements have no freshness by design, and identity.py and the threat model said so before RT-E005. The baseline outcome for E5-1…E5-4 was therefore certain. It is useful only as a negative control showing that the gap exists.
- **But it is not a comparison of two designs.** The four baseline "scenarios" E5-1…E5-4 are the same call, `verify_statement(tr, rec_st, rec_sg, expected_machine_id="robot-001")`, made 40 times under four labels. "40/40 replays accepted" should read "one recorded statement accepted on each of 40 identical presentations".
- **Treatment instance counts:** the 10 instances per class add independent nonces, but outcomes are deterministic. They are repetition, not statistical power.
- **Expiry boundary:** E5-3 lateness is drawn from 61–86400 s and never probes the boundary itself. The unit test `test_expiry_boundary` does. See EV7-04.
- **Comparator:** an informative one would be another freshness design, for example a signed timestamp with a freshness window. That is not required for RT-H003 as stated.

### 5. Falsifiability
RT-H003 is falsifiable by E5-1, E5-2, E5-3 and E5-5 (shown by M1, M2, M4, M5 and M8), and by E5-V. It is effectively not falsifiable on the verifier-binding and domain-separation components (M3, M6).

## Security check (Agent 11)
All attacks are in `projects/robottrust/tests/adversarial/test_adv_challenge.py` (31 tests: 29 pass, 2 xfail(strict=True)). No library code was changed.

- **Order of checks / state before the signature (task 4).**
  - No verifier state changes before Ed25519 verification. `used` is written only on the final line. Corrupted, untrusted, altered and oversize inputs never mark a challenge used (`test_unauthenticated_garbage_never_changes_verifier_state`).
  - Before the signature, an unauthenticated caller learns only whether a key_id is trusted (KEY_UNTRUSTED vs SIGNATURE_INVALID) (EV7-05, info).
  - "Consume only on success" is correct. Consuming on any post-signature failure would let anyone holding an old robot signature burn a live challenge (`test_failed_checks_after_the_signature_do_not_consume`).
  - Poisoning a legitimate challenge requires a robot signature over its nonce, which is the relay case below.
  - Memory DoS through `issue()`: confirmed (EV7-01).
- **Expiry and clocks (task 5).**
  - The expiry second is inclusive (`>`), and `int()` truncation of a float clock extends the answerable window to just under ttl+1 s (EV7-04).
  - A negative, ≥2^53 or NaN clock makes `issue()` raise; at verify time a broken clock gives IO_ERROR without consuming the challenge; a huge clock gives CHALLENGE_EXPIRED.
  - A clock running backwards is accepted. Clock attacks are declared out of scope.
- **JSON types (task 5).** Booleans, ints, null, lists and uppercase hex in response fields, even when signed by a trusted key, are all rejected. Non-canonical bytes are rejected. Challenges are compared byte-for-byte with the stored copy, so challenge integers cannot be tampered with.
- **`claim` (task 5).** It is robot-side only. An empty string falls back to the challenge's id. An invalid name gives RESPONSE_MALFORMED. The verifier binds the name through C7 and C12.
- **verifier_id collisions (task 5).** Two `Verifier` objects with the same name have separate nonce stores, so a cross-presentation gives CHALLENGE_UNKNOWN. The nonce, not the name, separates verifiers. Globally unique names are not needed for replay safety, and the name buys nothing against relay (EV7-03).
- **Concurrency (task 5).** Concurrent verification can double-accept (EV7-02):
  - **Deterministic reproduction:** a rendezvous clock widens the window between C13 and `used = True`.
  - **Natural race** (`/tmp/d8-scripts/race.py`, real `time.time`, CPython 3.13.18 with GIL): 3 of 5000 challenges accepted twice with `sys.setswitchinterval(1e-6)`; 0 of 5000 at the default 5 ms. This is an observation for this host only.
- **Relay (task 6).** Documented-limit tests:
  - A live relay is accepted.
  - The robot does not authenticate who sent the challenge, so the verifier_id it signs gives no relay protection.
  - An OK is not bound to the transport channel: whoever presents the robot's answer first gets OK, and the genuine session then gets CHALLENGE_REUSED.
- **Cross-protocol (task 7).**
  - Only three things sign with RobotTrust keys (manifest, identity statement, response), under three distinct prefixes. None is a prefix of another, and all share `KAV-ROBOTTRUST-` and diverge before the newline.
  - A response with its signature is rejected as an identity statement and as a release manifest (SIGNATURE_INVALID).
  - TUF metadata (RT-E004, python-tuf) signs canonical JSON beginning with `{`, so it cannot equal `RESPONSE_PREFIX + x`. That would matter only if a key were shared (theoretical).
  - Within the response domain, `respond()` will sign any well-formed challenge (EV7-06).
  - EV5-02 and EV5-12 are inherited: in a shared trust root, a publisher key labelled `robot-001` can answer challenges as robot-001.

## Findings

| ID | Severity | Finding | Evidence | Required change |
|---|---|---|---|---|
| EV7-01 | Medium | `_issued` grows by one entry per `issue()` and is never pruned: not after use, not after expiry. If challenge issuance is reachable by unauthenticated peers (the normal way to deploy this), memory is unbounded. The docstring's "they also expire after `ttl` seconds" is true for acceptance, not for memory. | `test_ev7_01_issued_store_is_bounded` (xfail strict) | Evict entries once `now > expires` (expired entries reject anyway, so `used` no longer matters). Optionally cap outstanding challenges per machine_id or overall, with a reason code. Until then, document it. |
| EV7-02 | Medium | Single use is check-then-set without a lock. Two concurrent `verify()` calls on the same (challenge, response, signature) can both return OK, which breaks "accepts each one at most once". | `test_ev7_02_concurrent_verify_accepts_at_most_once` (xfail strict, deterministic); `/tmp/d8-scripts/race.py` 3/5000 natural double accepts at a 1 µs switch interval, 0/5000 at the default | Make the test-and-set atomic: hold a `threading.Lock` around C11–C14 plus the write, or pop the entry atomically and re-insert it on failure. Or state "not thread-safe; serialise calls" in the docstring and README. |
| EV7-03 | Info (documented limit; out of scope per RT-H003) | Live relay succeeds. The verifier_id binding does not resist a malicious relayer, because the robot does not authenticate the verifier. An OK is not channel-bound (first presenter wins). | `test_live_relay_is_accepted_documented_limit`, `test_first_presenter_wins_no_channel_binding_documented_limit` | README: say that "bound to that … verifier" only stops honest cross-delivery, not relay, and that integrators must bind the OK to their own authenticated channel. |
| EV7-04 | Low | The expiry check `now > expires` with integer truncation gives an answerable window of just under ttl+1 s, not ttl. | `test_expiry_window_is_inclusive_and_up_to_ttl_plus_one_second_documented_limit`; unit test `test_expiry_boundary` asserts the inclusive second | Document "up to ttl+1 s", or use `>=` and compare against a non-truncated clock. Any change is to v0.1.4 behaviour, not RT-E005. |
| EV7-05 | Info | Before the signature check, the reason code reveals whether a key_id is in the trust root, and `details.key_id` is filled in. IO_ERROR messages echo exception text. | `test_key_membership_oracle_before_signature_documented_limit` | None required. If exposed over a network, return a single generic failure code to unauthenticated callers. |
| EV7-06 | Info | `respond()` validates only the challenge's shape (schema, member set, canonical form): not the nonce format, the names, expiry, or who sent it. The robot is a signing oracle inside the response domain. | `test_respond_signs_any_well_formed_challenge_documented_limit` | Optional hardening: have `respond()` check the nonce regex and the name format. This does not stop relay. |
| EV7-07 | Low (method) | E5-4 and E5-6 are insensitive to the defences they are named after (mutants M3 and M6 go undetected), and the harness never exercises C11. | Method §3; `/tmp/d8-scripts/mutants.py` | Do not cite RT-E005 as evidence for verifier binding or domain separation (cite the unit tests). In a future pre-registered experiment, add rows that isolate them, e.g. present vb's response together with **vb's** challenge to va, and add a mutation-sensitivity check. Do not edit RT-E005 retroactively. |
| EV7-08 | Low (method) | The baseline E5-1…E5-4 is one deterministic call repeated 40 times. Its outcome was certain from the documented design. | Harness lines 104–110; method §4 | Reword "40/40 replays accepted" to "one recorded v0.1.2 statement accepted on every presentation (no freshness by design)". Describe the baseline as a negative control. |
| EV7-09 | Low (provenance) | "Corrected before any treatment run" (5615be9) and "implementation after harness" rest only on local commit order. The three commits were pushed together. | GitHub activity API push times (method §1) | Disclose this in RT-E005. In future, push the harness before the baseline run and keep the treatment-run log. The change itself is outcome-neutral (fingerprint identical before and after the fix). |
| EV7-10 | Low (docs) | Threat model §8 body still says "Identity statements have none of these. That is the plan's week-2 work, and the founder decided on 2026-12-03 to build it on python-tuf rather than invent a new format." This contradicts v0.1.3, which adds a new KAV challenge format. §7 says "addressed" before G4. §6 has no challenge rows. | `docs/threat-model.md` l.69, l.83–85 | Rewrite §8. Change §7 to "implemented in v0.1.3; RT-E005 passed; EV-007 open items EV7-01/02". Add §6 rows only after G4, per §9's own rule. |
| EV7-11 | Info | No `now >= issued` check, so a verifier clock moved backwards still accepts. | `test_clock_running_backwards_still_accepts_documented_limit` | None (clock attacks are declared out of scope). Keep the exclusion in public wording. |

No critical or high finding.

## Overclaiming check
- **challenge.py docstring, "accepts each one at most once":** false under concurrent calls. Use "accepts each one at most once (single-threaded; see EV7-02)".
- **README, "bound to that nonce and verifier":** accurate as data, but readers will hear relay protection. Add "the verifier id does not stop relay".
- **Threat model §7, "Identity: addressed in v0.1.3 for live proofs":** replace with "implemented in v0.1.3 (single-use, expiring nonces); RT-E005 rejected all 60 pre-registered attack instances; not relay-proof, not thread-safe, nonce memory unbounded (EV-007)". The word "addressed" waits for G4.
- **Threat model §8:** stale and self-contradictory (EV7-10).
- **ca7a741 message, "40/40 replays accepted":** see EV7-08. Commit messages are history and stay unchanged. Correct the wording wherever results are summarised.
- **RT-H003 and RT-E005.md:** no overclaim. The novelty section correctly says the mechanism is textbook and cites RFC 9334 via L-007 (I did not re-retrieve L-007; its presence and retrieval date in the literature map were not checked in this review, so treat the citation as UNVERIFIED by me).
- **Cross-category:** nothing claims runtime, software-integrity or safety properties. C1 stays separate from C2–C8.

## Permitted public wording (draft; external use still needs G1, and G4 for the claim)
> "In a pre-registered test (RT-E005), RobotTrust v0.1.3's challenge–response rejected all 60 replay, late, wrong-verifier, wrong-robot and cross-protocol attack instances, and accepted the one live answer. Challenge–response is a textbook mechanism, not a KAV invention. It does not stop real-time relay. v0.1.3 keeps its nonce memory in-process and is not yet safe for concurrent verification (independent review EV-007)."

Not permitted:
- "replay solved" or "identity freshness solved"
- "relay-resistant"
- any statement that the verifier-id binding or prefix separation was demonstrated by RT-E005
- "40/40 replays" presented as a measured baseline weakness

## Verdict and conditions
- **Method verdict: accept-with-changes.** The pre-registration is genuine (pushed first). Both arms reproduce exactly. 5615be9 is legitimate and outcome-neutral. E5-1, E5-2, E5-3 and E5-5 can falsify the hypothesis; E5-4 and E5-6 cannot falsify the components they name.
- **Security verdict: accept-with-changes.** The verifier fails closed. Nothing changes state before the signature. Consume-on-success is correct. Cross-protocol separation holds. Two medium items are open.

**Conditions for the founder's G4 ("RT-H003 supported"):**
1. Use the permitted wording above, or something no stronger.
2. EV7-01 and EV7-02 are either fixed (the xfails then turn to XPASS and must be promoted) or stated as known limitations in the challenge.py docstring, README and threat model §7.
3. Fix threat model §7 and §8 wording (EV7-10). Make the README relay sentence explicit (EV7-03).
4. Add a disclosure note to RT-E005 covering EV7-07, EV7-08 and EV7-09 (a results note; do not edit the locked table).
5. Commit `tests/adversarial/test_adv_challenge.py` with EV-007.

## Claims and evidence
| Claim | Label | Evidence |
|---|---|---|
| Predictions were public before harness, results and code | observed | GitHub activity API: 5ad082d pushed 10:31:27Z, alone |
| Harness before baseline run; fix and implementation before treatment run | UNVERIFIED (local commit order only) | Push times in method §1 |
| Both arms reproduce row-for-row, with identical fingerprints | observed | `/tmp/d8-baseline.json`, `/tmp/d8-treatment.json` vs committed results |
| 5615be9 is outcome-neutral | observed | Pre-fix harness on v0.1.3 gives fingerprint db8e5b98…, E5-5 10/10 MACHINE_MISMATCH |
| E5-4 and E5-6 are insensitive to C8 and the prefix | observed | Mutants M3 and M6, `/tmp/d8-scripts/mutants.py` |
| Concurrent double-accept is possible | observed | xfail test (deterministic); race.py 3/5000 at a 1 µs switch interval on this host |
| Unbounded nonce store | observed | `test_ev7_01_issued_store_is_bounded` (xfail strict) |
| Live relay is accepted | observed | `test_live_relay_is_accepted_documented_limit` |
| No RobotTrust-signed object verifies under another prefix | observed (for the three signers in the repo) and established (Ed25519 unforgeability, RFC 8032) | Cross-protocol tests; grep of signing sites |
| Nonce challenge–response is textbook; RATS lists verifier nonces for freshness | established | RFC 9334 via literature map L-007 (not re-checked here) |
| Full suite with new tests: 499 passed, 1 skipped, 27 xfailed | observed | `cd projects/robottrust && PYTHONPATH=src python3 -m pytest -q -p no:cacheprovider` |

## Open questions for the founder
1. Threat model §8 records a 2026-12-03 decision to build week-2 freshness "on python-tuf rather than invent a new format". Is a KAV-specific challenge format consistent with that decision, or should identity freshness also move to an existing protocol (for example a profile of an established challenge–response or attestation-evidence format)?
2. Should v0.1.4 fix EV7-01 and EV7-02 in code before G4, or ship them as documented limits?
3. Do you want a follow-up pre-registered experiment (RT-E006) that isolates verifier binding and domain separation, with a mutation-sensitivity check built in?
