---
task: H4-founder-lesson
agent: "20"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H4-founder-lesson: run summary (Agent 20, Founder Intelligence Tutor)

## Deliverables

| File | Status | Notes |
|---|---|---|
| `founder/lessons/L-001-verification-pipeline.md` | completed but unverified | Covers: §1 problem, §2 architecture walk, §3 line-by-line `verify_release` (`verify.py:235-311`), §4 alternatives (JCS, sign-then-parse, GPG/minisign/Sigstore/TUF, "teaching subset of TUF"), §5 assumptions and failures including F1, §6 nine hands-on exercises, §7 ten-question adaptive assessment (answers withheld), §8 misconceptions, Claims and evidence, Open questions |
| `founder/lessons/L-001-answer-key.md` | completed but unverified | Warning banner at the top, expected exercise outcomes, must-hit points and level guide per question, topic→question map |
| `founder/competency-record.md` | updated | **No level raised.** "Gap / next step" filled with lesson section + question numbers per topic. A dated note was added under "Unresolved learning gaps" |

"Unverified" means no independent reviewer (Agent 11/13) has checked the technical claims, and the founder has not attempted the lesson.

## What was checked

- **Code quotes and line numbers** came from `cat -n` of `verify.py`, `canonical.py`, `crypto.py`, `cli.py` and `manifest.py`. They were re-spot-checked on 2026-12-02 after an interruption (file mtimes 2026-12-01 21:53–22:03 IST; quoted lines unchanged). *Observed.*
- **Every exercise command in §6 was dry-run** end to end in a scratch temp dir (not persisted) with CPython 3.13 and cryptography 50.0.1. The outcomes are recorded in the answer key. Fixture digest matched `c8a35251…d84c80`. *Observed.*
- **The F1 counterfactual (Exercise 7C)** worked: with `public_key_problem` disabled in memory only, an identity-key trust root plus `(R=identity, S=0)` gave **ACCEPT** for a tampered release (`release_seq` 99, velocity edit) with no private key. With the check enabled, the result is `TRUST_ROOT_INVALID`. No repository file was modified. *Observed.*
- **Test suite:** `python3 -m pytest -q` in `projects/robottrust` gave 361 passed, 1 skipped, 1 xfailed. The **first** run showed one failure, `tests/adversarial/test_adv_canonical.py::test_ev1_12_signed_noncanonical_variant_is_rejected[key_order]`. It did not reproduce in a full re-run or in 25 isolated re-runs. Cause unknown, possibly concurrent edits by another agent. *Observed; cause UNVERIFIED.* Agent 07 or 13 may want to look.
- **External sources** were retrieved 2026-12-01 via raw.githubusercontent.com: the TUF spec (v1.0.37, sha256 `87c71362…71ff`), the minisign README (`652c531d…3576`) and the cosign README (`69f7d299…0530`). The RFC 9580 (OpenPGP), docs.sigstore.dev and the minisign man page were **blocked by the egress proxy**, so the GPG claims are marked UNVERIFIED.

## Points for other agents

- **Agent 06 (spec):** spec §7.3 says `key_id`/`key_label` are set "from V5 onward". The code sets them after V4, so a V5 failure reports them. I read this as consistent, since the values come from the trust root, but please confirm the intended wording (lesson open question 5).
- **Agent 11/13:** the lesson's structural claim "v0.1 ≈ TUF targets metadata, one key, static root" is my own comparison (labelled *assumption*). It should be reviewed before it appears in anything external.

## Not done / out of scope

- No assessment has been run. The founder has not attempted L-001, so no competency evidence exists.
- Orchestration (kavos), API cost management and reproducibility are not covered by L-001. They are flagged in the competency record as needing separate lessons.
- Nothing was committed to git, sent or published.

## Claims and evidence

| Claim | Label | Evidence |
|---|---|---|
| Lesson exercises run as written and give the outcomes in the answer key | observed | Agent 20 dry-run, 2026-12-01 (scratch, not persisted); reproducible via lesson §6 |
| Identity-key trust root enables universal forgery when the F1 check is disabled; the current code blocks it at V1 | observed | Exercise 7A–7C dry-run; `tests/test_verify.py:97-140` |
| Test suite 361 passed / 1 skipped / 1 xfailed; one non-reproducible failure seen once | observed | pytest runs, 2026-12-01 |
| TUF roles, thresholds, `expires`, attack definitions, canonical JSON for digests | established | TUF spec v1.0.37, retrieved 2026-12-01 |
| minisign uses Ed25519; cosign keyless uses Fulcio, Rekor and OIDC | established (project READMEs) | retrieved 2026-12-01 |
| GPG complexity | assumption, UNVERIFIED | RFC 9580 fetch blocked |
| v0.1 is a teaching subset of TUF (targets role only) | assumption | Agent 20 comparison, unreviewed |

## Open questions for the founder

1. When do you want to sit the L-001 assessment? I suggest Tier A and B in one sitting and Tier C in a separate one, after the exercises.
2. Should the CLI default to `--strict`? (Lesson §6, Exercise 8.)
3. Should mixed-order key detection be added in v0.2? (Lesson open question 2.)
