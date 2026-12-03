# Founder Approval Log

Gates are defined in `AGENTS.md` §5. Machine-readable approvals for orchestrated runs live in `runs/<run-id>/approvals.json` (written by `kav approve`). Record significant approvals here too, so they survive run cleanup.

| Date | Gate | Item | Decision | Notes |
|---|---|---|---|---|
| 2026-12-01 | G5 | ADR-0002 licence (Apache-2.0 / CC BY 4.0) | **accepted 2026-12-03** | founder delegated the choice ("Choose whatever licensing you find better"); Claude chose the proposed Apache-2.0 / CC BY 4.0 |
| 2026-12-01 | G3 | Token budgets in `config/models.yaml`, model prices | **pending** | prices unfilled |
| 2026-12-01 | — | Research charter v0.1 | **pending** | |
| 2026-12-01 | G4 | RT-H001 statement + prediction | **approved** | signed via chat (logged 16:16:20Z) before RT-E001 ran |
| 2026-12-02 | G4 | Founder confirmation of the above, in his own words (EV-002 condition) | **confirmed** | 16:59 IST: "I approve RT-H001 and its prediction as written, before RT-E001 ran" |
| 2026-12-02 | G4 | Response to EV-001 EV1-04 / EV-002 S1 | **option A chosen** | 16:59 IST: strict (reject unlisted files) becomes the default + RT-H001 narrowed in a dated revision; RT-E002 pre-registered before the fix |
| 2026-12-02 | — | Original brief listed tests 1–10? (EV-002 Q2) | **yes** | `research/brief/genesis-protocol-day-001.md` §9 table, pasted before any agent ran |
| 2026-12-02 | G1 | Publish full repository publicly on GitHub | **approved by founder** | chose "push everything public" after being told contacts/outreach drafts would be public |
| 2026-12-03 | G4 | Response to F-001 (RT-H001 v1.1 clause 2 falsified) | **both** | founder, in chat: "F-001: do both" = dated v1.2 moving "no published key" into the assumptions **and** adding the RFC 8032 §7.2 keys to the denylist, with a re-test pre-registered first (RT-E003) |
| 2026-12-03 | G4 | v0.2 direction | **build on python-tuf** | founder: "build v0.2 on python" (python-tuf); RobotTrust becomes a ROS 2 profile / integration layer over TUF, not a rival format |
| 2026-12-03 | G4 | Empty unlisted directories (EV-004 S2, EV3-05) | **reword Statement (c)** | founder delegated ("do what you think is best"); chosen: permit them and list as a scope boundary, because the manifest lists files only and rejecting them would also reject authentic releases |
| 2026-12-03 | G4 | EV3-01 (`strict` must be a real boolean) | **fix on Day 3** | EV3-02 (opt-out visible in output) deferred |
| 2026-12-03 | G6 | Offer price | **$1,500** | founder: "keep the offer at 1500 dollars"; the $3,500 option is dropped |
| 2026-12-03 | — | Plan | **no changes** | founder: sticking with the KAV Genesis Plan Phase 1 (16 weeks, to 22 Mar 2027) and its publishing channels only |
| 2026-12-01 | G6 | Pilot offer draft (agent 16) | **approved (draft only)** | price unvalidated |
| 2026-12-01 | G1 | Social post drafts (agent 18) | **approved (draft only)** | nothing posted |

## Open items needing your decision
1. ~~Approve or change the licence (ADR-0002).~~ done 2026-12-03 (Apache-2.0 / CC BY 4.0).
2. Approve the charter and RT-H001 *before* the experiment runs, so the prediction is on record first.
3. Set model prices and a daily spend ceiling (ADR-0003).
4. Import your existing RobotTrust code into `projects/robottrust/` (it lives on your machine, not in this repo yet).
5. ~~Create the GitHub repository~~ done 2026-12-02 (public, SHA-256). Secret scanning: founder reports it enabled 2026-12-03 (push protection not confirmed).
