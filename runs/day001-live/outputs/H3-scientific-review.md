---
task: H3-scientific-review
agent: "13"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H3-scientific-review: independent review of RT-E001 / RT-H001

Full review: `evaluations/EV-002-scientific-review-rt-e001.md`. **Verdict: accept-with-changes.**

## What was done

- I read the role prompt, AGENTS.md, the charter, RT-H001, RT-E001 (record, results, harness), EV-001, the formal argument, the literature map, gaps, the agenda, the run log and the READMEs and docs.
- I reproduced RT-E001 (exit 0). The code digest was identical (`3e0a7d2b…a030d`), all 12 verdicts and reason codes matched, and so did the outcome fingerprint (`068f9bd1…191513`).
  - My run's file differed from the original only in timestamps, timings and the throwaway keys, so I restored the original `results.json` byte for byte. My copy is in `/tmp/rt-e001-results.agent13-repro.json` (scratch).
- I ran the RobotTrust test suite: 371 passed, 1 skipped, 15 xfailed (the same counts as EV-001).
- I ran a probe on the RT-E001 fixture with the harness options. It shows that an added, unlisted executable is **accepted** (`strict=False`), while `strict=True` rejects it with `UNLISTED_FILE`. The probe script is `/tmp/a13/added_file_probe.py` (scratch, not in the repository).
- I edited no one else's files and made no git commit.

## Key judgements

1. **The prediction was recorded before the results.** Observed: the prediction was committed at 16:11:48Z, the G4 approval was logged at 16:16:20Z, the harness task started at about 16:31:46Z, and the first surviving result is from 16:33:39Z.
   - The approval was written by the coordinator, not by you directly.
   - The approval sits in `runs/`, which git ignores.
   - The ten test definitions were never recorded in any file before they were run.
2. **The tests can falsify the operationalised claim** (the listed artifacts), but **not the RT-H001 Statement as worded.**
   - An added file and a swap during verification (EV1-04, EV1-07) are both inside the attacker model and are both accepted.
   - The falsification criterion also ignores false rejects of test 1.
3. **Splitting test 8 into 8a/8b was legitimate.** It makes the test stricter: both halves have to reject.
   - **10b** is legitimate as a labelled extension.
   - "Declared before first execution" is UNVERIFIED: no pre-run copy of the harness survives.
4. **The record mislabels its evidence.** `results.json` is the coordinator's third run, not "run 1", and the run-1 timings are lost. The verdicts are unaffected.
5. **The novelty statement is missing.** Neither RT-E001 nor RT-H001 says that the mechanism is an established TUF subset, or that RT-E001 validates an implementation.
6. **Citations.** Five sources in the formal argument are not in the literature map. RT-E001 cites RFC 8032 for EUF-CMA, a property RFC 8032 does not prove.

## Proposed RT-H001 scope (recommendation; RT-H001 not edited)

> Under the attacker model, a RobotTrust v0.1 verifier whose trust root holds only honestly generated, uncompromised Ed25519 keys returns ACCEPT only if the exact manifest bytes were signed by a key in that trust root and every artifact **listed in the manifest** has the listed size and SHA-256 digest **as read during verification**. It detects modification, replacement or removal of listed artifacts and any change to the signed manifest.
>
> It does not detect:
> - unlisted added files (unless strict mode is used);
> - changes made during or after verification;
> - metadata changes;
> - replay or freeze;
> - substitution by another release signed by any trusted key.
>
> It also gives no protection after a key is compromised.

## Conditions for a public "RT-H001 not falsified within scope" (G4)

1. Record the narrowed scope as a dated revision of RT-H001.
2. Say only "not falsified (as scoped)", together with the novelty sentence and the list of non-guarantees.
3. Make a clean commit containing the code under test, the harness and the results, and confirm the code digest.
4. Fix the RT-E001.md record: the novelty statement, the pre-declaration wording, and the run labels and timings.
5. Confirm the approval yourself and archive the run log.
6. Fix the citations.
7. Fix the README overclaims before any G1 release.

## Claims and evidence

See the table at the end of `evaluations/EV-002-scientific-review-rt-e001.md` (13 claims, each labelled).

## Open questions for the founder

See EV-002, "Open questions for the founder" (5 questions). The two most urgent:
- Do you accept the narrowed RT-H001 scope, or do you want strict mode added to the hypothesis and the experiment re-run?
- Does your original brief list tests 1–10?
