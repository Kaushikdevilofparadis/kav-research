---
task: H4-social-drafts
agent: "18"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H4-social-drafts: social and release drafts for RobotTrust v0.1 / TN-001

**Status:** *completed but unverified.* All of this is AI-drafted text, and Agent 13 has not reviewed the claims. Nothing was posted, scheduled, uploaded or committed. G1 covers drafts only (`approvals.json`, 2026-12-01T16:16:20Z, "via chat").

Every file carries the banner **"DRAFT — NOT POSTED — requires founder approval (G1) and EV-002 conditions"**.

## Deliverables (`publications/social/`)

| File | Contents | Points to |
|---|---|---|
| `x-posts.md` | 3 standalone posts: 274, 269, 275 chars | TN-001; F1/EV1-02; EV1-04 |
| `x-thread.md` | 12-post thread, 247–279 chars each (table in file) | TN-001, RT-E001, EV-001, EV-002, F1, agenda line A |
| `linkedin.md` | 277-word post for robotics-engineering and product-security leads | TN-001, repo |
| `github-release.md` | v0.1.0 release body: what it is and isn't, install, verify example, EV-001 limitations table, links, preconditions | repo, all records |
| `demo-script.md` | 75 s terminal demo: 11 on-camera commands with narration and trimmed real output | repo |
| `schedule.md` | Posting schedule as experiment SC-E001: one metric (qualified technical responses), a fixed decision rule, T0 gated on EV-002 | all of the above |

X character counts use Python `len()`, with each URL placeholder counted as 23 characters (t.co length). The LinkedIn count is `wc -w` on the body.

## What I verified myself (observed, 2026-12-02)

- **Demo commands.** I ran all 11 on-camera commands exactly as written in `demo-script.md`, in fresh `mktemp -d` directories under `/tmp`, by two routes:
  - the installed entry point (`pip install -e projects/robottrust` into a throwaway venv)
  - `PYTHONPATH=projects/robottrust/src python3 -m robottrust.cli`

  Both gave: ACCEPT/OK → REJECT/ARTIFACT_DIGEST_MISMATCH (after the `max_vel_x` edit) → ACCEPT/OK (after an unlisted file was added, default mode) → REJECT/UNLISTED_FILE (`--strict`). Exit codes were 0/1/0/1. The temp directories, with their throwaway private keys, and the venv were deleted afterwards. No key material was printed or stored in the repo.
- **Version.** `robottrust --version` → `robottrust 0.1.0`.
- **Side effect.** The editable install refreshed the git-ignored `projects/robottrust/src/robottrust.egg-info/`.

I did **not** re-run the test suite or RT-E001. The counts I quote (371/1/15 and the RT-E001 verdicts) are taken from EV-001, EV-002 and TN-001.

## How the EV-002 conditions are handled

- **Result wording.** Wherever the result appears (thread post 6, LinkedIn, release), it reads "not falsified (as scoped)" followed by the novelty sentence: "validates an implementation of an established, TUF-subset mechanism; not a new finding".
- **Non-guarantees.** The required non-guarantees are in thread posts 7–8, in the LinkedIn bullets and in the release table: unlisted files, verify-to-use, rollback/freeze, cross-key substitution, key compromise, metadata, C1/C4–C8.
- **No result claim.** The three standalone X posts deliberately do not state the RT-H001 result.
- **Not live.** No draft says the release is live or open source. The release draft says "Not open source yet", with a `[LICENCE]` placeholder (ADR-0002 / G5).
- **Placeholders.** Only `[REPO_URL]`, `[NOTE_URL]` and `[COMMIT]` are used, plus `[SECURITY_CONTACT]` and three bracketed "update if fixed" notes in the release draft.
- **Gates.** `schedule.md` sets T0 only after conditions 1–7, the clean commit, a licence decision and per-item G1.

## Claims and evidence

| # | Claim (as used in the drafts) | Label | Evidence / source |
|---|---|---|---|
| 1 | A bare hash can be recomputed by whoever changes the file | established | L-001; TN-001 §2.1 |
| 2 | RobotTrust v0.1 is a single-role, single-key subset of TUF targets metadata | established | L-010, L-011; EV-002 S2 |
| 3 | RT-E001: 10 locked tests on a 25-file synthetic ROS 2 fixture; all locked rows matched; 4 executions with fresh keys | observed (by Agents 12, 13, coordinator); only 2 outputs survive | RT-E001.md; results.json; results-run2.json; EV-002 §5, S6 |
| 4 | RT-H001 not falsified (as scoped) | observed outcome; **G4 pending** | EV-002 condition 2 |
| 5 | Default mode accepts added files; strict rejects; rated high | observed (EV-001 and this task's demo run) | EV1-04; `demo-script.md` |
| 6 | Replay, TOCTOU, cross-key substitution, key compromise, metadata are open | observed (by Agent 11) | EV1-05, 06, 07, 09, 10 |
| 7 | pyca loads the Ed25519 identity point; (R=identity, S=0) verified on every message tried | observed (by Agent 04) | formal argument §2.3, F1 |
| 8 | The loader now rejects small-order keys; with the check off, all 8 give forged ACCEPT | observed (by Agent 11) | EV1-01, EV1-02 |
| 9 | Mixed-order keys pass; 0/2,048 outsider forgeries | observed; "no advantage" remains a hypothesis | EV1-03 |
| 10 | 371 passed, 1 skipped, 15 xfailed | observed by Agents 11 and 17, not by me | EV-001; TN-001 §7 |
| 11 | `pip install -e` gives a working `robottrust` 0.1.0; demo commands behave as scripted | observed (this task) | run log in `demo-script.md` |
| 12 | Line A (ROS 2 motion-limit provenance) is KAV's next study | proposal; founder has not yet approved the agenda | research/agenda.md §2 A, §4 |
| 13 | ≥3 qualified technical responses in 14 days | prediction, no baseline | schedule.md |

## Open questions for the founder

1. **AI-agent reviewers.** The drafts call EV-001/EV-002 "internal review". Thread post 12 and the release say the reviewers are AI agents you run; the X posts and LinkedIn do not yet say so. Should every surface disclose it? I recommend yes: product-security readers will otherwise assume human or external review.
2. **Condition 2 on X.** On X, post 6 can be seen without posts 7–8. Is the thread acceptable as a unit, or should post 6 add "limits: 7–8" (16 characters of room)?
3. **Low-order keys are not new.** Small-order Ed25519 keys are a known edge case, not a KAV discovery. Add a literature-map citation so the posts can say so with a source, or use the bare phrase "known edge case"?
4. **"4 runs".** Only 2 outputs survive (EV-002 S6). Say "2 recorded runs" instead?
5. **Release timing.** Release before or after strict-by-default (EV1-04)? I recommend after.
6. **Missing details.** A security contact for the release, and whether RobotTrust gets its own repository.
7. **Schedule threshold.** The QTR threshold of 3 is a guess. Rough audience size would let me set it properly.
