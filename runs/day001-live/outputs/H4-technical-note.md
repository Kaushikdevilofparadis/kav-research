---
task: H4-technical-note
agent: "17"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H4-technical-note: KAV Technical Note 001 (draft)

**Deliverable:** `publications/drafts/TN-001.md`. The prose body (§1–§10) is about 2,800 words. With tables, the code block and the references, the file runs to about 4,000 words before the Claims and Open-questions sections.

**Status:** *completed but unverified.* This is AI-drafted text. Agent 13 has not reviewed it, and it cannot ship until the founder gives G1 approval and every EV-002 condition is met. Nothing was committed or published.

## What was done

- I read the role prompt, AGENTS.md, the charter, RT-H001, RT-E001.md, results.json and results-run2.json, EV-001, EV-002, the formal argument, the literature map, gaps.md, trust-decomposition.md, ros2-release-landscape.md, the RobotTrust README and research/agenda.md.
- I wrote TN-001 with every section the brief asked for. The two explainer sections (§2, §4) carry an *educational explainer* label. The result is stated only as "RT-H001 (as scoped) was not falsified by RT-E001". The scope reported is EV-002's narrowed scope, and the note says plainly that the broad Statement is not supported.
- The timings come **only** from `results.json` and `results-run2.json`. I did not use the "run 1" timings in RT-E001.md (for example 3.35 ms for test 1), because EV-002 S6 found they exist in no surviving file. `results.json` is labelled as the coordinator's re-run (execution 3).
- I checked one thing myself, on 2026-12-02: `pytest tests/test_rt_e001.py::test_extra_executable_detected_only_in_strict tests/adversarial/test_adv_filesystem.py::test_ev1_04_default_mode_rejects_added_ros2_package` gave **1 passed, 1 xfailed**, which is consistent with EV1-04.
- References use L-IDs that are in `literature-map.yaml` only (L-001, 002, 007, 010–017, 021, 022). The Ed25519 EUF-CMA claim is marked `[CITATION NEEDED]`, since Brendel et al. is not in the map.

## EV-002 conditions checklist

| # | EV-002 condition | Satisfied by the note? | Notes |
|---|---|---|---|
| 1 | Scope fixed first: RT-H001 revised as a dated record; public text names the narrowed scope and never uses the broad Statement unqualified | **Partly.** The note names the narrowed scope and quotes the broad Statement only to say it is not supported. | **Not met in the repository.** RT-H001.md has not been revised (the git diff shows only the status comment). The founder must record the revision. This blocks G1. |
| 2 | Exact public form "not falsified (as scoped)"; never "supported/proven/secure/verified robot"; novelty sentence; full non-guarantee list | **Yes** | The novelty sentence appears in the Abstract and §4. Non-guarantees cover unlisted files, verify-to-use, rollback/freeze, cross-key substitution, key compromise, metadata and C1/C4–C8 (§2.4, §8). |
| 3 | Clean commit containing the code under test; digest confirmed; SHA cited | **No (outside the note)** | `[COMMIT]` placeholder. The reproduction section states the precondition and includes a digest-check step. |
| 4 | Record corrections S2, S5, S6 and the RT-E001.md overclaim rows | **The note applies them to its own text.** | S2 novelty, S5 author's-statement wording and S6 run labels and timings are all reflected. **RT-E001.md itself is not yet corrected.** That needs another agent or the founder. |
| 5 | Founder confirms the 16:16:20Z G4 approval in their own words; archive the logs | **No (outside the note)** | The note says the confirmation is outstanding (§5). |
| 6 | No RFC 8032 citation for EUF-CMA; unmapped sources not cited | **Yes** | EUF-CMA is marked `[CITATION NEEDED]`. No unmapped source is cited. |
| 7 | G1 hygiene: README overclaims fixed before publication | **No (outside the note)** | The RobotTrust README still says "306 tests", "no hand-rolled cryptography" and "freshness unless you pass `--min-sequence`". |

**Summary:** the note's own text meets conditions 2 and 6 and reflects 1 and 4. Conditions 1, 3, 4 (RT-E001.md), 5 and 7 need changes to the repository or founder action before G1.

## Claims and evidence

| # | Claim | Label | Evidence |
|---|---|---|---|
| 1 | TN-001 uses only numbers present in results.json / results-run2.json | observed | `python3` extraction of `summary` and `time_ms.median`, 2026-12-02 |
| 2 | The default mode accepts an added file, and strict mode rejects it | observed (re-run) | pytest output above; EV1-04; EV-002 S1 |
| 3 | RT-H001 has not yet been revised | observed | `git diff research/hypotheses/RT-H001.md` |
| 4 | Every reference L-ID exists in the literature map | observed | grep of TN-001 against literature-map.yaml |

## Open questions for the founder

1. Will you record the RT-H001 revision, using EV-002's wording or your own, before TN-001 goes to G1?
2. Will EV1-04 be fixed in code (strict by default) first? If so, TN-001 §7 and §8 need to be updated.
3. Should Agent 02 add an EUF-CMA source to the literature map?
4. Is the note headed for the website, a GitHub release or both? Will the repository be public?
