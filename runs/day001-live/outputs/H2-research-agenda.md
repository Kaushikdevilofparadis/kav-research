---
task: H2-research-agenda
agent: "05"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H2-research-agenda: ranked research lines (summary)

Full document: `research/agenda.md`. Nothing here has been run. All scores and costs are Agent 05 judgements, awaiting founder G4 review.

## Summary

Starting point: RobotTrust v0.1 is a single-role subset of TUF targets metadata, and TUF/Uptane already solve rollback, freeze, mix-and-match and key compromise (L-010 to L-012). So KAV's contribution cannot be a signing mechanism. It has to be a **measurement, a robot-specific profile, or a negative result**.

I ran 12 extra novelty checks (N-1 to N-12, retrieved 2026-12-01, mostly abstracts or landing pages) and ranked five lines. Weights: novelty 25%, tractability 20%, cost 15%, commercial 20%, publishability 20%.

1. **A. Configuration integrity of motion-limiting ROS 2 parameters** (4.20). Where do effective speed, acceleration, footprint and joint limits come from, and how much lies outside any signed release? Plus a "resolved-configuration digest" profile. 10–14 founder-days. Kill check after the day-5 inventory.
2. **E. Measurement of ROS 2 deployment integrity practice** (4.00). Public repos: install space vs debs, artifact signing, SROS 2 Enforce. 8–12 days.
3. **D. Cross-organisation release evidence for a foreign relying party** (3.05). TUF delegations plus in-toto across vendor, integrator and operator. Novelty UNVERIFIED until the RATS EAT/AR4SI drafts are retrieved. 15–25 days plus practitioner time.
4. **C. Rollback without trusted time under state reset** (2.80). Mostly replication of TUF/Uptane. Run it as RT-E002 to close test 10. 4–6 days.
5. **B. Verify-to-execute gap on ROS 2** (2.75). The mechanisms (IMA, dm-verity) are established. Only a ROS 2 load-surface inventory might be new. 10–15 days, and it needs v0.1 first.

**Recommendation.** After RT-E001, start **line A**, with C as a cheap RT-E002 and E's search frame used to choose A's stacks.

**Positioning.** RobotTrust v0.1 becomes a teaching artifact and testbed. From v0.2, adopt python-tuf instead of extending the bespoke format. KAV's contribution is the ROS 2-specific profile (what must be covered: install space, launch files, resolved parameters, firmware, enclave material) plus measurements of the robot-specific gaps.

## Claims and evidence

| # | Claim | Label | Evidence / source |
|---|---|---|---|
| 1 | v0.1 is a single-role subset of TUF targets. TUF and Uptane cover rollback, freeze, mix-and-match and key compromise. | established | L-010, L-011, L-012 (`research/literature/gaps.md`) |
| 2 | v0.1 is not implemented in this repo. | observed | `projects/robottrust/README.md` |
| 3 | The ROS misconfiguration literature (ISSTA 2024) does not address tampering or where parameter files live. | established | N-1, https://arxiv.org/html/2407.19292v1 |
| 4 | The ROS 2 threat model names unauthorised config change and says parameters are freely modifiable by any DDS participant. It gives no measurement. | established | N-2, https://design.ros2.org/articles/ros2_threat_model.html |
| 5 | Runtime trajectory attestation for arms under parameter modification exists (TAT, USENIX Security '26). | established (abstract) | N-3 |
| 6 | No retrieved source maps motion-limiting parameters against signed releases. | observed absence in retrieved set; wider literature UNVERIFIED | agenda §1 |
| 7 | The ROS 1 internet scan (VehicleSec 2024) did not scan ROS 2 or measure SROS 2. | established | N-6 |
| 8 | Uptane best practices specify attested time and never accept an earlier time. No long-offline guidance was found in the portion read. | established / observed absence | N-7 |
| 9 | Jetson fuse ratcheting covers boot components only, per its docs. | established / observed absence | N-8 |
| 10 | IMA appraises file data on first access and misses changes made after access. | established | N-9 |
| 11 | H-A to H-E (agenda §2). | hypothesis | untested |
| 12 | Novelty of line D. | UNVERIFIED | RATS EAT/AR4SI drafts not retrieved |
| 13 | Costs in founder-days. | prediction | Agent 05 estimate |
| 14 | Commercial relevance and weighted scores. | assumption | no customer evidence |

## Open questions for the founder

1. Accept the positioning: v0.1 as a TUF-subset teaching artifact, python-tuf from v0.2, contribution = ROS 2 profile plus measurements?
2. Add "configuration integrity" as a charter category (C2b or C9)?
3. Are the scoring weights right?
4. Is reading public GitHub repos (line E) in scope? Is inspecting `ros:*` registry signatures in scope?
5. Which 3 practitioner conversations are plausible by mid-January (line D and all commercial scores)?
6. Is there a preferred robot stack for line A?
7. When will the earlier RobotTrust code be imported? RT-E001 and lines B and C depend on it.
