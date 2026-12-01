# KAV Research — Scientific Charter

*Version 0.1 · Adopted Day 001 (2026-12-01) · Owner: Kaushik Ravi · Status: draft pending founder sign-off*

## 1. Mission

Create new knowledge and foundational technology that lets humans, organizations and machines decide — on independently verifiable evidence — whether an autonomous machine is trustworthy enough for a specific action.

## 2. Central research question

> How can autonomous machines provide independently verifiable evidence of their identity, software integrity and operational authorization across organizational boundaries?

## 3. Founding thesis

As autonomous machines become more capable and interconnected, trust based on manufacturer reputation, network identity and self-reported software state becomes insufficient. Machine trust should instead rest on authenticated, independently verifiable evidence evaluated against explicit authorization policy.

This is a thesis, not a finding. KAV's job is to test it, including the parts that may be wrong.

## 4. Distinct problem categories

Success in one category does not solve another. Every KAV claim names the category it addresses.

| # | Category | Question it answers | Does **not** answer |
|---|---|---|---|
| C1 | Machine identity | Which machine is this? | What it is running |
| C2 | Software artifact integrity | Are these bytes the bytes that were described? | Who described them |
| C3 | Release authenticity | Did a trusted publisher issue this release? | Whether it is the latest, or safe |
| C4 | Hardware-rooted attestation | What did a root of trust measure at boot? | What happened after boot |
| C5 | Runtime integrity | Is the running state still as measured? | Whether the behaviour is safe |
| C6 | Credential lifecycle | Is this credential valid, unrevoked, fresh? | Whether its holder behaves well |
| C7 | Authorization | Is this machine permitted this action now? | Whether the action is safe |
| C8 | Operational safety | Will the machine behave safely? | — (out of scope for cryptography alone) |

## 5. Research programs

- **PR-001 Machine identity** — enrollment, keys, credentials, cross-vendor identity.
- **PR-002 Software integrity & attestation** — hashing, signed manifests, measured/secure boot, remote attestation, freshness, replay resistance.
- **PR-003 Action authorization** — policy under outdated software, uncertainty, outages, revocation and context.

Day 001 works inside PR-002 (C2, C3).

## 6. Method

Every study states: problem → prior work → assumptions → threat model → question → falsifiable hypothesis → design → baseline → metrics → results → limitations → reproduction steps. Negative results are published. Work is labelled *educational explainer*, *simulation*, *prototype*, *proposal* or *production*; never one dressed as another.

## 7. Evidence standards

- Results are reproducible from a git commit and a documented command.
- Citations point to primary sources (papers, RFCs, specifications, official docs) that someone actually read.
- Significant claims pass independent review (`evaluations/`) before publication.

## 8. Openness

Default open: code under Apache-2.0 (pending ADR-0002), research notes public after review. Exceptions: customer data, unpatched vulnerability details, private keys.

## 9. Governance

The founder owns direction and approval (see `AGENTS.md` §5). AI agents accelerate implementation and criticism. Decisions are recorded as ADRs in `knowledge/decisions/`.

## 10. What KAV will not claim

- That a verified artifact implies a safe or uncompromised machine.
- That a prototype is a certification, compliance guarantee or audit.
- That an established mechanism is a KAV invention.
