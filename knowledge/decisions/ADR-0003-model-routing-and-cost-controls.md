---
adr: 0003
title: Model tiers, token budgets and no unauthorised spend
status: accepted-pending-founder
date: 2026-12-01
---

## Decision
1. Three tiers — `reasoning`, `standard`, `fast` — mapped to concrete model ids in `config/models.yaml`. Agents declare a default tier; tasks may override.
2. The default provider is `mock`. Live calls require **both** `--provider anthropic` and an `ANTHROPIC_API_KEY` in the environment.
3. Budgets are enforced in **tokens** (`max_output_tokens_per_task`, `max_total_tokens_per_run`). A run that would exceed its budget stops before the call. Dollar cost is computed only when prices are filled in `config/models.yaml`; unpriced runs report `cost_usd: null` rather than a guess.
4. Every call is logged to `runs/<run-id>/log.jsonl`: task, agent, provider, model, prompt sha256, input/output tokens, latency, output path.
5. Raising a budget is founder gate G3.

## Why tokens, not dollars
Prices change and were not verified on Day 001. Token caps are enforceable locally and never silently wrong.

## Founder action
Fill in current per-million-token prices from the provider's pricing page and set a daily ceiling you are comfortable with.
