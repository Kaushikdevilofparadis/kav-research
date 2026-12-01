---
task: H2-first-principles
agent: "03"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H2-first-principles — Trust decomposition (summary)

## Summary

I decomposed "is this robot's software trustworthy?" into ten separate questions (Q1–Q10). Each has its own asserter, verifier and trust root. RobotTrust v0.1, as specified, answers only two of them: Q3 (publisher origin, part of C3) and Q4 (byte integrity of listed files, C2). It does not address C1, C4, C5, C6, C7 or C8. It is also **not yet implemented** in this repo, so the mapping is to its specified scope, not to tested code.

In RATS terms (RFC 9334), v0.1's manifest is closer to signed reference values than to attestation evidence. The robot never attests to anything.

Nine hidden assumptions are listed, each with how it fails. The most consequential are:
- publisher key custody;
- trust-root distribution across organisations;
- the verify-to-execute gap;
- configuration that lives outside the manifest.

The analysis also finds two failure surfaces that the charter's C1–C8 do not name: build/source provenance and configuration integrity.

## Files written

- `research/foundations/trust-decomposition.md` — full decomposition, C1–C8 mapping table, hidden assumptions, RQ1–RQ3, four ways the decomposition could be wrong
- `runs/day001-live/outputs/H2-first-principles.md` — this summary

Nothing committed to git. Nothing sent or published.

## Proposed research questions (not run)

- **RQ1 (verify-to-execute gap):** does install-time verification on ROS 2 let code outside the manifest run in ≥3/5 attack variants, and does a read-only content-addressed store reduce this to 0/5? About 1–2 weeks.
- **RQ2 (configuration integrity):** do ≥30% of motion-bounding parameters live outside package artifacts? Falsified if <10% across ≥3 stacks. About 1.5 weeks.
- **RQ3 (rollback without trusted time):** does a high-water mark stop all replays while verifier state persists, but fail after state reset, while expiry needs a correct clock? About 3–5 days. This extends RT-E001 and is largely confirmatory of TUF.

## Claims and evidence

| Claim | Label | Evidence / source |
|---|---|---|
| v0.1 not yet implemented in repo | observed | `projects/robottrust/README.md` |
| v0.1 covers C2 (listed files, verified copy) + part of C3; not C1, C4–C8 | own analysis of specified scope | `research/hypotheses/RT-H001.md`, README |
| RATS roles, trust anchors, and freshness mechanisms (timestamps, nonces, epoch IDs) | established | https://www.rfc-editor.org/rfc/rfc9334.html (retrieved 2026-12-01) |
| Threshold keys, expiry, and rollback/freeze/mix-and-match protections | established | https://theupdateframework.github.io/specification/latest/ (retrieved 2026-12-01) |
| Signing does not mitigate a compromised build; provenance ≠ publication | established | https://slsa.dev/spec/v1.0/threats (retrieved 2026-12-01) |
| Reproducible-build definition | established | https://reproducible-builds.org/docs/definition/ (retrieved 2026-12-01) |
| Hidden-assumption failure modes (§3 of the foundations doc) | own analysis; literature citations UNVERIFIED | Agent 02 to source primary references |
| ROS 2 plugin lazy-loading; non-reproducibility of ROS 2 builds | UNVERIFIED | ROS 2 docs, reproducible-builds data needed |
| RQ1–RQ3 outcomes | hypothesis | untested |
| RQ cost estimates | prediction | — |

## Open questions for the founder

1. Should build provenance and configuration integrity become explicit charter categories, or be declared out of scope?
2. Does the v0.1 verifier run off-robot, on-robot, or both? If it runs on-robot, it is part of the system it judges.
3. In the vendor → integrator → operator chain, who distributes publisher public keys to whom?
4. Should v0.1 reject files that are not listed in the manifest? RT-H001 does not say.
5. Which RQ next? My suggestion is RQ3, then RQ1, with RQ2 running in parallel as desk work. This is your decision.
