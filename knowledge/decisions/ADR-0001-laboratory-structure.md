---
adr: 0001
title: Single monorepo for the laboratory; agents as specifications plus a minimal runner
status: accepted-pending-founder   # proposed | accepted | superseded
date: 2026-12-01
---

## Context
KAV needs one place where research, code, experiments, agent definitions and decisions live together so that every claim can be traced to a commit. The Genesis Protocol asks for a 20-role agent organization without simulating productivity.

## Decision
1. One repository (`kav-research`) holds the lab. RobotTrust lives in `projects/robottrust/` until it needs its own release cadence, then is split out.
2. Agents are **specifications** (`agents/registry.yaml`) rendered into prompts. They become executions only through `kavos`, which logs every call.
3. `kavos` is a small task-graph runner: YAML tasks, dependencies, parallel execution, approval gates, token budgets, JSONL logs. No database, no web UI, no framework dependency.
4. Prompts are generated from the registry plus a shared constitution and checked in; CI fails if they drift.

## Alternatives considered
- *Agent framework (LangGraph, CrewAI, AutoGen).* Rejected for v0.1: adds dependencies and abstractions before we know which coordination patterns matter. Revisit when the runner hurts.
- *Separate repos per division.* Rejected: breaks traceability and multiplies overhead for a one-person lab.
- *Hand-written prompts only.* Rejected: 20 prompts drift; shared rules must change in one place.

## Consequences
Easy to audit and to explain to the founder line by line. No live multi-turn tool use yet — agents produce text artifacts that humans or later tasks consume.
