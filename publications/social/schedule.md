---
task: H4-social-drafts
agent: "18"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

> **DRAFT — NOT POSTED — requires founder approval (G1) and EV-002 conditions.**

# Posting schedule, proposed as experiment SC-E001

## Question

Does a short sequence of artifact-backed technical posts reach the people KAV wants to talk to (robotics engineers, product-security people, integrators), as measured by those people engaging with the *artifacts* rather than the posts?

## Hypothesis (prediction, not yet tested)

Over 14 days, the sequence below will produce **≥ 3 qualified technical responses**.

There is no baseline: KAV has never posted, so the threshold of 3 is a guess (assumption). The result is a first data point, not a benchmark.

## The one metric

**Qualified technical responses (QTR):** the count of distinct people who, within the window, do one of the following:
- reply to or quote a post with a technical point, question or correction that refers to a specific artifact (a test, a finding ID, a command, the note, the code)
- open a GitHub issue or discussion on the repository
- send a DM or email about the work (any reply is G2 and needs founder approval)

**Not counted:** likes, impressions, follows, reposts without comment, generic praise, and any response from KAV's own accounts or from people the founder asked to engage.

The founder counts QTR by hand at T0+14, with a one-line note per response recorded in `runs/<run-id>/outputs/SC-E001-results.md`. Platform analytics (impressions, link clicks) may be recorded alongside as context, but they do not drive the decision.

## Schedule

T0 = the day **all** of the following hold: EV-002 conditions 1–7 met, a clean commit exists (`[COMMIT]`), a licence is approved (or the release text states plainly that there is none), and the founder gives G1 for each item. Nothing is scheduled before T0.

Time: 18:30 IST (13:00 UTC) on every posting day. This overlaps the European afternoon and the US East Coast morning (assumption). It is held fixed, so time of day is not a variable in this experiment.

| Day | Platform | Item | Points to |
|---|---|---|---|
| T0 | GitHub | `github-release.md` (v0.1.0 release) | code, EV-001, EV-002, RT-E001 |
| T0 | X | `x-thread.md` (12 posts) | `[NOTE_URL]`, `[REPO_URL]` |
| T0+1 | LinkedIn | `linkedin.md` | `[NOTE_URL]`, `[REPO_URL]` |
| T0+3 | X | `x-posts.md` post 2 (low-order key, F1 / EV1-02) | `[REPO_URL]` |
| T0+6 | X | `x-posts.md` post 3 (added-file gap, EV1-04) + 75 s demo video (`demo-script.md`) | `[REPO_URL]` |
| T0+9 | X | `x-posts.md` post 1 (hash vs signed manifest) | `[NOTE_URL]` |
| T0+14 | — | Count QTR, apply the decision rule, write SC-E001-results.md | — |

Rules during the window:
- No paid promotion (G3), no tagging of people or companies to draw attention, no replies to unrelated threads.
- Reply only to technical responses, and only with founder approval (G2).
- If a response finds an error, post a correction in-thread within 24 h and log it in `knowledge/failures/` if it changes a claim. A correction counts toward QTR for the person who found it.

## Decision rule (fixed before T0)

| QTR at T0+14 | Decision |
|---|---|
| **≥ 3** | Keep the format (artifact-first thread + release + short follow-ups). Use the same format for the next result (RT-E002 or the line A inventory), and set the next threshold at max(3, this result). |
| **1–2** | Keep the cadence but change one variable for the next cycle: lead with the demo video instead of the thread. Do not change more than one variable at a time. |
| **0** | Stop broadcasting for the next result. Switch to direct, founder-approved (G2) sharing of the note with 5 named practitioners from `H4-community-map.md`, and re-test broadcast only after the note has outside feedback. |

The decision depends on QTR alone. Impressions or follower counts do not override it.

## Threats to validity

- n = 1 sequence. Platform reach is noisy, and one cycle cannot separate content quality from timing or algorithm effects.
- The account's existing audience (unknown size and composition) dominates early reach.
- Hand-counting QTR is subjective. Record the reason each response was counted, so a later reviewer can recount.
- The founder's own network could inflate QTR. Responses from people the founder knows personally are logged but flagged. The decision uses the count without them; the count with them is recorded alongside.

## Claims and evidence

| Claim | Label | Evidence |
|---|---|---|
| ≥ 3 QTR in 14 days | prediction | none (no baseline) |
| 18:30 IST overlaps EU afternoon / US East morning | assumption | time-zone arithmetic; audience location unknown |
| Every scheduled item links to a repository artifact | observed | the drafts in `publications/social/` |

## Open questions for the founder

1. Is 3 the right threshold, given an account audience I know nothing about? Tell me the rough follower count and I can adjust it.
2. Who counts QTR? I suggest you, with Agent 13 recounting from your notes for consistency.
3. Should LinkedIn go on the same day as the X thread? It is staggered by a day here so the two can be read separately, but the 1-day gap is not tested.
