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

## Reproduce (tests + RT-E001)

From a fresh clone, Python ≥ 3.10 (CI uses 3.11 and 3.13). These are the commands CI runs (`.github/workflows/ci.yml`); no network access is needed after `pip install`, and no secrets are used.

```bash
python3 -m venv /tmp/rt-venv && source /tmp/rt-venv/bin/activate
pip install -e "projects/robottrust[dev]"     # robottrust + cryptography + pytest
pip install -e ".[dev]"                       # kavos (the `kav` command) + pyyaml

robottrust --help                             # console script is installed
(cd projects/robottrust && pytest -q -rsx)    # RobotTrust unit + adversarial tests
pytest -q                                     # root tests, incl. tests/test_repo_hygiene.py
kav validate                                  # registry, task graphs, prompt sync

# RT-E001. Write to a scratch path: experiments/RT-E001/results.json is tracked evidence.
python experiments/RT-E001/run_experiment.py --out /tmp/rt-e001-results.json
```

RT-E001 exits 0 only if every scenario matches its pre-declared expectation (1 if any row misses, 3 if the fixture digest drifts). It should print `locked rows passed: 11/11` and `outcome_fingerprint: 068f9bd1…191513`. Signatures and manifest hashes differ on every run, because every run generates fresh throwaway keys. Verdicts, reason codes and the fingerprint should not differ. Timings are descriptive only.

### Environment capture for experiments

There is no `kav env` command yet. Every experiment record must still state the environment it ran in. The RT-E001 harness records it automatically in `results.json` → `environment`: Python version, platform, CPU, `cryptography` and OpenSSL versions, `git_commit`, `git_dirty` and a SHA-256 digest of the code under test. Other experiments should capture at least the same fields. Until a `kav env` command exists, this is the manual equivalent, which you paste into the experiment's YAML header or save next to its results:

```bash
{ date -u +%Y-%m-%dT%H:%M:%SZ; git rev-parse HEAD; git status --porcelain | wc -l;
  python --version; uname -srm; pip freeze; } > /tmp/env-capture.txt
```

A non-zero `git status --porcelain` count means the run was against uncommitted code. Say so in the record (`git_commit: <sha> (DIRTY …)`), as RT-E001 does.

## Known limitations (v0.1)

kavos agents make single text-only model calls: no web access, no file writes, no code execution. Tasks that need retrieval or running code produce plans and drafts, which a tool-using session (e.g. Claude Code) carries out and records. See `reports/day-001-hour-01.md`.

## Rules

The research integrity rules in [`AGENTS.md`](AGENTS.md) bind every agent and every human contributor. The short version: never fabricate sources, results, customers or agent execution; keep hypotheses, findings and predictions distinct; nothing leaves the repository without founder approval.

## License

Apache-2.0 (proposed in [ADR-0002](knowledge/decisions/ADR-0002-license.md), pending founder approval).
