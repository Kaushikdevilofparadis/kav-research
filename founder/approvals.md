# Founder Approval Log

Gates are defined in `AGENTS.md` §5. Machine-readable approvals for orchestrated runs live in `runs/<run-id>/approvals.json` (written by `kav approve`). Record significant approvals here too, so they survive run cleanup.

| Date | Gate | Item | Decision | Notes |
|---|---|---|---|---|
| 2026-12-01 | G5 | ADR-0002 licence (Apache-2.0 / CC BY 4.0) | **pending** | |
| 2026-12-01 | G3 | Token budgets in `config/models.yaml`, model prices | **pending** | prices unfilled |
| 2026-12-01 | — | Research charter v0.1 | **pending** | |
| 2026-12-01 | G4 | RT-H001 statement + prediction | **approved** | signed via chat 21:4x IST before RT-E001 ran |
| 2026-12-01 | G6 | Pilot offer draft (agent 16) | **approved (draft only)** | price unvalidated |
| 2026-12-01 | G1 | Social post drafts (agent 18) | **approved (draft only)** | nothing posted |

## Open items needing your decision
1. Approve or change the licence (ADR-0002).
2. Approve the charter and RT-H001 *before* the experiment runs, so the prediction is on record first.
3. Set model prices and a daily spend ceiling (ADR-0003).
4. Import your existing RobotTrust code into `projects/robottrust/` (it lives on your machine, not in this repo yet).
5. Create the GitHub repository (private until first release) and enable secret scanning.
