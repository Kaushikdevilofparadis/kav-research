# Founder Approval Log

Gates are defined in `AGENTS.md` §5. Machine-readable approvals for orchestrated runs live in `runs/<run-id>/approvals.json` (written by `kav approve`). Record significant approvals here too, so they survive run cleanup.

| Date | Gate | Item | Decision | Notes |
|---|---|---|---|---|
| 2026-12-01 | G5 | ADR-0002 licence (Apache-2.0 / CC BY 4.0) | **pending** | |
| 2026-12-01 | G3 | Token budgets in `config/models.yaml`, model prices | **pending** | prices unfilled |
| 2026-12-01 | — | Research charter v0.1 | **pending** | |
| 2026-12-01 | G4 | RT-H001 statement + prediction | **approved** | signed via chat (logged 16:16:20Z) before RT-E001 ran |
| 2026-12-02 | G4 | Founder confirmation of the above, in his own words (EV-002 condition) | **confirmed** | 16:59 IST: "I approve RT-H001 and its prediction as written, before RT-E001 ran" |
| 2026-12-02 | G4 | Response to EV-001 EV1-04 / EV-002 S1 | **option A chosen** | 16:59 IST: strict (reject unlisted files) becomes the default + RT-H001 narrowed in a dated revision; RT-E002 pre-registered before the fix |
| 2026-12-02 | — | Original brief listed tests 1–10? (EV-002 Q2) | **yes** | `research/brief/genesis-protocol-day-001.md` §9 table, pasted before any agent ran |
| 2026-12-02 | G1 | Publish full repository publicly on GitHub | **approved by founder** | chose "push everything public" after being told contacts/outreach drafts would be public |
| 2026-12-01 | G6 | Pilot offer draft (agent 16) | **approved (draft only)** | price unvalidated |
| 2026-12-01 | G1 | Social post drafts (agent 18) | **approved (draft only)** | nothing posted |

## Open items needing your decision
1. Approve or change the licence (ADR-0002).
2. Approve the charter and RT-H001 *before* the experiment runs, so the prediction is on record first.
3. Set model prices and a daily spend ceiling (ADR-0003).
4. Import your existing RobotTrust code into `projects/robottrust/` (it lives on your machine, not in this repo yet).
5. ~~Create the GitHub repository~~ done 2026-12-02 (public, SHA-256). Enable secret scanning + push protection in repo settings.
