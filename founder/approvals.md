# Founder Approval Log

Gates are defined in `AGENTS.md` §5. Machine-readable approvals for orchestrated runs live in `runs/<run-id>/approvals.json` (written by `kav approve`). Record significant approvals here too, so they survive run cleanup.

| Date | Gate | Item | Decision | Notes |
|---|---|---|---|---|
| 2026-12-01 | G5 | ADR-0002 licence (Apache-2.0 / CC BY 4.0) | **pending** | |
| 2026-12-01 | G3 | Token budgets in `config/models.yaml`, model prices | **pending** | prices unfilled |
| 2026-12-01 | — | Research charter v0.1 | **pending** | |
| 2026-12-01 | — | RT-H001 statement + falsification criteria | **pending** | sign before RT-E001 runs |

## Open items needing your decision
1. Approve or change the licence (ADR-0002).
2. Approve the charter and RT-H001 *before* the experiment runs, so the prediction is on record first.
3. Set model prices and a daily spend ceiling (ADR-0003).
4. Import your existing RobotTrust code into `projects/robottrust/` (it lives on your machine, not in this repo yet).
5. Create the GitHub repository (private until first release) and enable secret scanning.
