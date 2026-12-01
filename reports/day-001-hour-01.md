# Day 001 · Hour 01 — Laboratory established

*2026-12-01 · Prepared with Claude (one session, no orchestrated agent runs)*

| Deliverable | State | Evidence |
|---|---|---|
| Research repository | Completed and verified | git commit on `main`; `kav validate` passes |
| Scientific charter v0.1 | Completed, unverified | `research/charter.md` — awaiting founder sign-off |
| Hypothesis RT-H001 with recorded prediction | Completed, unverified | `research/hypotheses/RT-H001.md` — sign before RT-E001 runs |
| 20 agent role specifications | Completed and verified (as specs) | `agents/registry.yaml`, 20 rendered prompts, `tests/test_registry.py` |
| Orchestration scaffold (kavos) | Completed and verified | 19 tests pass; full Day 001 graph dry-run with gates + resume |
| Experiment / evaluation / failure formats | Completed | `experiments/`, `evaluations/`, `knowledge/failures/` templates |
| Decision log | Completed | ADR-0001…0004 |
| Credential handling | Completed (policy + guards) | ADR-0004, `.gitignore`, hygiene test |
| Model routing + cost controls | Completed, prices pending | `config/models.yaml` (token-enforced; prices null) |
| Founder approval checkpoints | Completed | `AGENTS.md` §5, `founder/approvals.md`, `kav approve` |
| Literature map | Not started | template only — needs a web-enabled session |
| RobotTrust Core v0.1 | Not started | existing founder code to be imported first |
| Agent executions | **None** | only mock runs; no model calls, $0 spent |

## Known limitations of kavos v0.1
- Agents are single-shot text generators: no web, no file writes, no code execution. Retrieval tasks (literature, prospects) and engineering tasks need a tool-using session; kavos tasks for them produce plans/drafts only.
- Token estimates before a call are approximate (chars/4); post-call accounting uses the provider's reported usage.
- No live provider test has been run (no API key in this environment).

## Founder decisions required
See `founder/approvals.md`.
