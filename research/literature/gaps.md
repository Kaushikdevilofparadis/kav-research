---
task: H2-literature-plan
agent: "02"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# Literature gaps — synthesis (draft)

Based only on the 22 sources in `literature-map.yaml` (L-001 to L-022), retrieved 2026-12-01. Several were read only in part (marked `RETRIEVAL:` in the map). Machine-summarised, not yet reviewed by Agent 13.

## 1. What is already solved (established)

| Problem | Charter | Established by | Implication for RobotTrust v0.1 |
|---|---|---|---|
| Detect modified bytes against a trusted digest | C2 | FIPS 180-4 (L-001) | Step 1 is standard practice |
| Sign/verify metadata with a small, deterministic signature scheme | C3 | RFC 8032 (L-002) | Steps 3–5 are standard practice |
| Deterministic JSON bytes for signing | C2/C3 | RFC 8785 JCS (L-022); TUF canonical JSON (L-011) | Cite or adopt one; do not invent a new one |
| **Signed list of artifact hashes and lengths, checked against trusted keys, then files checked against it** | C2/C3 | **TUF targets metadata (L-010, L-011)** | **v0.1 items 1–7 are a single-role subset of TUF. Not novel.** |
| Rollback, freeze, mix-and-match, key compromise in update systems | C3/C6 | TUF paper + spec (L-010, L-011) | RT-E001 test 10 (an older authentic release is accepted) is a documented, solved class of attack |
| The same for multi-ECU physical machines with OEM/supplier split | C2/C3/C6 | Uptane 2.1.0 (L-012) | Closest analogue to robot OTA; already handles constrained controllers, hardware-ID mismatch and per-ECU signed version reports |
| Build/supply-chain step provenance | C2/C3 | in-toto (L-013, L-014), SLSA v1.2 (L-017) | Upstream of the release; in-toto itself says it does not prevent replay and defers to TUF |
| Signer identity without long-lived keys; transparency | C3/C6 | Sigstore (L-015, L-016) | Signer key management and revocation already have a deployed solution |
| Software composition description | C2 | SPDX 3.0.1 (L-018), CycloneDX 1.7 (L-019) | Describes contents only; not authenticity |
| Device identity credential from manufacture, local re-provisioning | C1/C6 | IEEE 802.1AR (L-009) | IDevID/LDevID split maps onto manufacturer vs operator |
| Boot-time measurement, quote, appraisal vocabulary | C4 | TCG PFP (L-005), TPM 2.0 (L-004), RATS RFC 9334 (L-007) | Out of v0.1 scope; v0.1 must not be called attestation |
| Identity + boot integrity of a single-vendor device, end to end | C1+C4 | RFC 9683 (L-008) | Working pattern exists, for network equipment |
| Node authentication and topic-level permissions in ROS 2 | C1/C7 | DDS-Security 1.2 (L-020), SROS 2 (L-021) | Exists; off by default and fails open in permissive mode |

**Bottom line (established):** cryptographically authenticating a robot software release, including freshness and key compromise, is solved in the literature (TUF and Uptane). RobotTrust v0.1 is a useful teaching and testbed artifact, but by itself it is not a research contribution.

## 2. What appears open for autonomous civilian machines across organisational boundaries

These come from the limitations and exclusions the sources state themselves. They are open *as far as this set of sources shows*. A wider search could find existing work on any of them.

1. **Multi-vendor embedded attestation.** RFC 9683 explicitly excludes multi-vendor embedded systems. Uptane leaves out in-vehicle message authentication and physical tampering. A robot made of parts from several vendors (compute, motor controllers, sensors, arms) sits in both gaps.
2. **Runtime integrity (C5).** RFC 9683 defers continuous runtime attestation. TCG PFP covers boot. No source here deals with the runtime of a long-running autonomous machine.
3. **Linking identity, software state and permission.** SROS 2 authenticates a node and grants it permissions (C1, C7) but carries no evidence of what software the node runs (C2–C5). Uptane reports installed versions but does not feed authorisation. RATS separates Verifier from Relying Party but leaves policy out of scope. No retrieved source connects "this signed release, attested at boot, on this identified machine" to "this machine may do action X here, now".
4. **Cross-organisation relying parties.** Uptane assumes one OEM-run Director. RFC 9683 assumes the operator appraises its own devices. A warehouse, municipality or insurer checking a third party's robot is a foreign Relying Party, the RATS "passport" case. No retrieved source profiles that case for physical machines.
5. **Freshness and time for intermittently connected machines.** TUF and Uptane both rely on trustworthy time for freeze protection. Uptane names long-offline vehicles missing key rotations as an open operational problem.
6. **Operational adoption.** SROS 2 is off by default and permissive (fail-open) by default. Whether robot fleets deploy any of these mechanisms is unmeasured in these sources.

## 3. Candidate research questions (all hypotheses; none tested)

- **H-L1 (hypothesis):** Adding a TUF/Uptane-style version and expiry policy to RobotTrust makes RT-E001 test 10 reject. This is expected from the established design (L-011), so it is a replication, not a discovery.
- **H-L2 (hypothesis):** Uptane's Director/Image split does not cover robots whose integrator, OEM and operator are separate organisations. A third-party relying-party role is needed.
- **H-L3 (hypothesis):** A RATS passport-model Attestation Result could combine an 802.1AR identity, a TUF-verified release and a boot quote, so that a foreign Relying Party can make a C7 decision without a live connection to the OEM. Unknown: whether this already exists (search RATS EAT/AR4SI drafts, not retrieved).
- **H-L4 (hypothesis):** Most deployed ROS 2 systems run without SROS 2 in Enforce mode. This is measurable and could be a useful empirical baseline.
- **H-L5 (hypothesis):** The weakest link for multi-vendor robots is the constrained motor or sensor controllers that cannot verify signatures (cf. Uptane partial verification). The question is what assurance a Primary can give on their behalf.

## 4. Not covered in this run (to retrieve next)

UEFI Secure Boot specification text; TPM 2.0 Library spec text; RATS EAT (Entity Attestation Token) and Attestation Results drafts; DSSE / in-toto attestation framework; Uptane academic paper; ROS 2 / robotics-specific supply-chain or attestation papers; robot-specific standards (e.g., IEC 62443 for industrial systems, ISO 10218); and any existing commercial "robot trust" infrastructure.
