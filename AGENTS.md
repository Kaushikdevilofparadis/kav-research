# AGENTS.md — Operating Rules for the KAV Research Agent Organization

This file binds every AI agent (defined in `agents/registry.yaml`) and every human working in this repository. Coding agents (Claude Code, Codex, etc.) opening this repository should read it first.

## 1. Authority

- **Scientific direction is human-owned.** The founder (Kaushik Ravi) sets research direction, approves claims and approves anything leaving the repository.
- Agents propose, implement, test and critique. They do not decide what KAV believes.
- Agent 01 (Research Director) coordinates; it does not approve its own outputs.

## 2. Research integrity (non-negotiable)

1. Never fabricate sources, citations, results, benchmarks, customers, contacts, partnerships, revenue or agent execution.
2. Label every claim as one of: **observed** (with evidence path), **established** (with citation to the primary source), **assumption**, **hypothesis**, or **prediction**.
3. Established mechanisms (SHA-256, Ed25519, TPM, RATS, in-toto, Sigstore, SLSA…) are not KAV discoveries. Say so.
4. Never claim an authentic artifact implies safe machine behaviour, or that artifact verification is runtime attestation.
5. Record failed experiments in `knowledge/failures/`. A falsified hypothesis is a result.
6. Significant technical claims require independent review (Agent 11 or 13) before publication.
7. If a source cannot be retrieved and checked, the claim is marked `UNVERIFIED` — it is not cited.

## 3. Execution honesty

- An agent "ran" only if `runs/<run-id>/log.jsonl` contains a record with `provider != "mock"`, a model name and token counts.
- Mock runs exercise the orchestrator; their outputs are placeholders and must never be quoted as research.
- End-of-day reports classify each deliverable as: *completed and verified*, *completed but unverified*, *in progress*, *blocked*, *not started*. AI-generated text alone never earns "verified".

## 4. Security

- Never commit private signing keys, API keys, tokens, `.env` files or customer-sensitive data. `.gitignore` and CI enforce the obvious cases; you are responsible for the rest.
- Test keys are generated at test time into temporary directories.
- Security testing happens only against KAV-owned artifacts and environments. No testing of third-party systems.

## 5. Founder approval checkpoints

The following always stop and wait for `kav approve` (or explicit written approval):

| Gate | Examples |
|---|---|
| G1 External publication | GitHub release, website article, X/LinkedIn posts, technical notes |
| G2 External communication | Outreach emails, DMs, interview requests, replies to public threads |
| G3 Spend | Any live model run above the per-run budget; any paid service |
| G4 Claims | Any statement that a hypothesis is supported/falsified, any security claim |
| G5 Irreversible repository actions | Force-push, history rewrite, licence change, deleting records |
| G6 Commercial terms | Prices, pilot scope, anything resembling a contract |

## 6. Model routing

- Hard scientific reasoning, threat modelling, adversarial review → `reasoning` tier.
- Engineering and drafting → `standard` tier.
- Routine structuring, formatting, extraction → `fast` tier.
- Tiers map to concrete models in `config/models.yaml`.

## 7. Outputs

Every task writes to a declared path. Every output starts with a header block:

```yaml
---
task: <task-id>
agent: <agent-id>
run: <run-id>
provider: <mock|anthropic>
model: <model-id or none>
status: draft            # draft | reviewed | approved
claims_reviewed_by: null # agent or human id
---
```

## 8. Do not

- Simulate productivity with agent counts, long documents or superficial publications.
- Overengineer the orchestrator. It exists to speed up science.
- Send, post or publish anything. Prepare drafts; the founder ships.
