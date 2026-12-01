# KAV Research

KAV Research is an independent, AI-native research laboratory working on machine trust for autonomous civilian systems. Its flagship initiative is **Provenance**: vendor-neutral identity, integrity attestation and authorization infrastructure for autonomous machines.

This repository is the laboratory itself: its charter, hypotheses, agent organization, orchestration tooling, experiments, evaluations and institutional memory.

> **Status: KAV Research OS v0.1 (Day 001).** The agent organization is *specified*, not deployed. An agent counts as having run only when `runs/<run-id>/log.jsonl` records a live provider call. Mock runs test the orchestration mechanics and produce no research output.

## Central research question

> How can autonomous machines provide independently verifiable evidence of their identity, software integrity and operational authorization across organizational boundaries?

See [`research/charter.md`](research/charter.md).

## Layout

```text
agents/            registry.yaml (20 role specs) + rendered prompts/
orchestrator/      kavos — minimal task-graph runner (mock + live providers)
config/            model routing, token budgets
tasks/             task graphs (e.g. day001.yaml)
research/          charter, hypotheses, literature map
projects/          robottrust/ (RobotTrust Core)
experiments/       experiment records (TEMPLATE.md)
evaluations/       independent reviews (TEMPLATE.md)
knowledge/         decisions/ (ADRs), discoveries/, failures/
publications/      drafts awaiting founder approval
commercial/        prospects, offers, outreach drafts
founder/           approval checkpoints, competency record
runs/              execution logs (git-ignored except .gitkeep)
tests/             test suite (run in CI)
reports/           day reports
```

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

kav agents list                       # the 20 roles
kav agents show 07                    # one role spec
kav validate                          # registry + task graphs + prompt sync
kav run tasks/day001.yaml --provider mock    # dry-run the Day 001 graph
kav status <run-id>                   # what ran, what is waiting for approval
kav approve <run-id> <task-id>        # founder approval gate
pytest
```

Live model calls need `ANTHROPIC_API_KEY` in your environment **and** `--provider anthropic`. Every live run enforces the token budget in `config/models.yaml`. See [ADR-0003](knowledge/decisions/ADR-0003-model-routing-and-cost-controls.md).

## Known limitations (v0.1)

kavos agents make single text-only model calls: no web access, no file writes, no code execution. Tasks that need retrieval or running code produce plans and drafts, which a tool-using session (e.g. Claude Code) carries out and records. See `reports/day-001-hour-01.md`.

## Rules

The research integrity rules in [`AGENTS.md`](AGENTS.md) bind every agent and every human contributor. The short version: never fabricate sources, results, customers or agent execution; keep hypotheses, findings and predictions distinct; nothing leaves the repository without founder approval.

## License

Apache-2.0 (proposed in [ADR-0002](knowledge/decisions/ADR-0002-license.md), pending founder approval).
