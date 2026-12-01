---
task: H2-research-agenda
agent: "05"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# KAV Research agenda: candidate research lines for the 90-day campaign (Dec 2026 – Mar 2027)

*Agent 05 (Research Strategist). Draft for founder review (G4). Program focus: PR-002, with links to PR-003. Everything below is a proposal. Nothing has been run.*

## 0. Starting position (what the upstream work established)

1. **RobotTrust v0.1 is not a research contribution on its own.** Per-artifact digest and length in signed metadata, checked against a configured trusted key and then against the files, is functionally a single-role subset of TUF targets metadata (established: TUF spec L-011, CCS 2010 paper L-010; recorded in `research/literature/gaps.md` §1). TUF and Uptane already address rollback, freeze, mix-and-match and key compromise (L-010, L-011, L-012). RT-E001 test 10 (an older authentic release is accepted) is a known, solved class of attack. v0.1 is also **not yet implemented** in this repo (observed: `projects/robottrust/README.md`).
2. **Robot-specific open surfaces** found by Agents 02, 03 and 08: configuration outside the release (trust-decomposition §3.4; landscape §5.2), the verify-to-execute gap (§3.5), clock and state for offline machines (§3.3; gaps §2.5), cross-organisation relying parties (gaps §2.3–2.4), and unmeasured deployment practice (gaps §2.6; landscape §5.1).
3. **Constraint.** One founder, no hardware budget assumed, about 90 days. RT-E001 comes first, and its prediction is locked.

The rule I applied: a line qualifies only if its contribution is **a measurement, a robot-specific profile, or a negative result**. A new cryptographic mechanism does not qualify, because the mechanisms already exist.

## 1. Additional novelty checks run for this agenda (retrieved 2026-12-01)

These add to L-001 to L-022. Each was fetched in this run, mostly abstract or landing page only, and machine-summarised.

| Ref | Source | What it covers | What it does not cover (as far as the retrieved text shows) |
|---|---|---|---|
| N-1 | Canelas, Schmerl, Fonseca, Timperley. *Understanding Misconfigurations in ROS: An Empirical Study and Current Approaches.* ISSTA 2024. https://arxiv.org/html/2407.19292v1 | Taxonomy of accidental ROS misconfigurations from ROS Answers. A Parameters category (missing, default value, dead writes, incorrect values, dependency). States that "Parameter values are typically provided by launch files". | No security, tampering, integrity or signing of configuration. No analysis of *where* parameter files live relative to released packages. |
| N-2 | Moulard et al. *ROS 2 Robotic Systems Threat Model* (design.ros2.org, draft, written 2019-03, modified 2021-01). https://design.ros2.org/articles/ros2_threat_model.html | Lists "An attacker modifies configuration values without authorization" (mitigations: ACLs, logging, reversibility). States "Node parameters are freely modifiable by any DDS domain participant." Recommends signed binaries and signed packages. | No measurement. No TOCTOU or plugin-loading discussion in the part read (first 100k of 129k characters). No binding of configuration to a release. |
| N-3 | Yao, Zhao, Cheng, Chen. *TAT: Attesting Trajectory Integrity of Industrial Robotic Arms.* USENIX Security 2026. https://www.usenix.org/conference/usenixsecurity26/presentation/yao | Runtime attestation of *motion* (trajectory integrity) for arms. Evaluated "under diverse motion-related parameter modifications". | Abstract only. Not release or configuration provenance. Not ROS 2-specific as far as the abstract says. Trust anchor not stated on the page. |
| N-4 | Sakib et al. *Supply Chain Exploitation of Secure ROS 2 Systems… via Keystore Exfiltration.* MILCOM 2025 workshops. https://arxiv.org/abs/2511.00140v1 | A trojaned Debian package subverts SROS 2 keystore generation, and the attacker then injects authenticated control messages. Calls for supply-chain integrity controls. | Abstract only. Does not evaluate signing or attestation mechanisms. |
| N-5 | Gonzales et al. *Practical Zero-Trust for Mission-Critical Robotic Fleets via Hardware Attestation and Packet Timing Watermarking.* (accepted to IEEE WF-PST 2026). https://arxiv.org/pdf/2609.05741 | TPM 2.0 boot-time node attestation before a mission on a ROS 2 Humble testbed. | Not runtime, releases, configuration, TUF/Uptane, rollback or time. Single-team, not cross-organisation. |
| N-6 | Chen et al. *Understanding the Internet-Wide Vulnerability Landscape for ROS-based Robotic Vehicles.* VehicleSec 2024. https://par.nsf.gov//servlets/purl/10519158 | Internet scans of exposed ROS 1 hosts (~190 per scan). ROS 2 honeypots. | States "we did not get the chance to perform scans for ROS 2 hosts". No SROS 2 adoption measurement. |
| N-7 | Uptane Deployment Best Practices 2.1.0. https://uptane.org/docs/2.1.0/deployment/best-practices | Secure and attested time. Primaries without a secure clock use "some other secure external means". Secondaries use the Primary's time. NTP SHOULD, Roughtime MAY, GPS SHOULD NOT. ECUs do not accept a time earlier than one previously seen. | No guidance found (first 100k of 165k characters) on long-offline machines, clock drift or expiry during extended disconnection. |
| N-8 | NVIDIA Jetson Rollback Protection (r39.2.1). https://docs.nvidia.com/jetson/archives/r39.2.1/DeveloperGuide/SD/Security/RollbackProtection.html | Fuse-based version ratcheting, with no time dependence. | Boot-chain components only. Rootfs and user-space applications (where ROS lives) are not addressed. |
| N-9 | IBM IMA documentation, *IMA concepts*. https://github.com/IBM/ima-doc/blob/main/ima-concepts.rst | Linux IMA measures and appraises file data on first access per policy (exec, reads, kernel modules). | Per the page: "An attack that modifies memory after the access will not be detected". Appraisal is "only for file data". Does not say whether interpreter-read scripts (Python launch files) are covered. Page marked "Under construction". |
| N-10 | Airbotics `uptane-server` (GitHub). https://www.github.com/Airbotics/uptane-server | Open-source robotics OTA backend "built on Uptane, OSTree and Yocto". | Archived ("should not be considered stable"). Which Uptane parts are implemented is not stated on the page. |
| N-11 | Discourse thread "Is OTA for ROS 2 robots a solved problem?" (Oct 2026). https://discourse.openrobotics.org/t/is-ota-for-ros-2-robots-a-solved-problem/58933 | A practitioner says "OTA for robots is far from a solved problem" and lists signed releases among needs. A Toradex employee reports Torizon OTA follows Uptane, using OSTree. | Anecdotal, 8 posts. Configuration not discussed. |
| N-12 | Universal Robots e-Series user manual, Safety menu (SW 10.13). https://www.universal-robots.com/manuals/EN/HTML/SW10_13/Content/prod-usr-man/complianceUR5e/PolyX_SW/psx-safety-menu.htm | "Use of Safety Configuration parameters different from those defined by the risk assessment can result in hazards". | The page does not describe how the safety configuration is protected from change. |

**Not retrieved, which leaves gaps in the novelty check:** IETF RATS EAT and Attestation Results (AR4SI) drafts; DSSE / in-toto attestation framework; the full Uptane academic paper; IEC 62443 and ISO 10218 text; ROS 2 launch and pluginlib docs (the GitHub raw fetch failed this run); robot-vendor OTA documentation (Mender, SWUpdate, Formant, Foxglove and others). Any novelty claim below that depends on these is marked UNVERIFIED.

## 2. Candidate research lines

### A. Configuration integrity of motion-limiting parameters in ROS 2 deployments *(C2 boundary; charter gap; feeds C7/C8 without claiming them)*

- **Question.** In real ROS 2 stacks, where do the *effective* values of motion-limiting parameters come from at runtime? Examples are max velocity and acceleration, footprint and inflation, speed-filter and keepout masks, and joint limits. The possible sources are: package `share/` files, site or bringup overlays, launch-argument overrides, maps and masks, and runtime `set_parameters` over DDS. What fraction of them is covered by (i) apt archive signing, (ii) a container image digest, (iii) a TUF/v0.1 manifest over the colcon install space?
- **Novelty check.** N-1 studies accidental misconfiguration, not integrity, and does not map where parameter files live. N-2 names configuration tampering and freely modifiable parameters as threats but measures nothing and does not bind configuration to a release. N-3 attests *runtime motion* on arms under parameter modification, which is a C5-style runtime answer, not provenance of the configuration. TUF, Uptane, in-toto and SLSA (L-010 to L-017) authenticate whatever bytes the publisher lists. None of them says *which* robot configuration must be listed. **Assessed: a measurement of the configuration surface plus a "resolved-configuration digest" profile appears unaddressed in the retrieved set.** Confidence is moderate. Robotics-SE and industrial-safety literature beyond N-1 and N-12 was not searched.
- **Hypothesis (H-A, falsifiable).** Take ≥3 of 4 representative open-source ROS 2 stacks (Agent 08 to propose, e.g. a Nav2 bringup, a MoveIt 2 arm config, and two vendor robot bringup repos). In each, ≥30% of motion-limiting parameters get their effective value from a source outside the built package artifacts of the stack's own release. In a simulation run, changing one such external value moves a commanded velocity limit beyond its documented value while a TUF-style or v0.1 verification of the release still returns *accept*.
- **Falsified if.** In ≥2 of 4 stacks the share is <10%, **or** the documented deployment practice of those stacks already places these values inside versioned, signed artifacts, **or** the sim change does not alter the commanded limit. Thresholds are to be pre-registered before data collection (they come from trust-decomposition RQ2 and are guesses).
- **Evidence required.** (1) A parameter inventory per stack: parameter, declared default, file of origin, release or overlay, override path. (2) A Docker plus Gazebo (or headless sim) experiment per stack: verify the release, change one external value, record the commanded limit and the verification result. (3) A design note, labelled *proposal*, describing a release-bound "effective configuration" record: a digest of the parameter set resolved after launch, signed alongside the release. It must state plainly that this does not make the values *safe* (C8). (4) A check of whether SROS 2 Enforce blocks runtime `set_parameters` from unauthorised participants. This depends on the permissions file. Read-only analysis against KAV-owned containers.
- **Cost (prediction).** 10–14 founder-days: 4 for the inventory, 4–6 for sim experiments, 2–4 for the write-up. No spend, laptop only.
- **Commercial relevance (assumption).** High. Integrators and site operators care whether the machine they accepted is configured as risk-assessed (cf. N-12 wording). A "these limits are the released limits" check is a concrete, demo-able thing a robot maker could adopt without new hardware. Untested with any customer.
- **Publishability.** Good. A robotics-SE or security workshop paper (measurement plus profile), or a strong public technical note. Negative results (the share is small) are also publishable as "release signing already covers configuration in practice".
- **Kill criterion.** Stop after the inventory (day ~5) if 2 of the first 2 stacks show <10% external motion-limiting parameters. Also stop if a retrieved prior work already publishes this mapping. Write it up as a negative result in `knowledge/failures/`.

### B. Verify-to-execute gap on ROS 2 *(C2 → C5 boundary)*

- **Question.** After an install-time verification returns *accept*, which ROS 2 loading paths let unverified code execute? Candidates: post-verify swap, `--symlink-install` trees, `AMENT_PREFIX_PATH` / `LD_LIBRARY_PATH` / `PYTHONPATH` resolution, sourced `setup.bash`, Python launch files, pluginlib dynamic loading. Which existing mechanism closes which path (read-only verity image, IMA appraisal policy)?
- **Novelty check.** The mitigations are established: IMA appraisal on first access (N-9), with stated limits on memory changes after access; dm-verity in RAUC's verity format (landscape W7). N-2 does not discuss TOCTOU or plugin loading in the portion read. No retrieved source enumerates ROS 2-specific load surfaces. **Assessed: the mechanisms are not novel. A ROS 2 load-surface inventory plus a mitigation coverage matrix might be.** Confidence is low to moderate, because ROS 2 launch and pluginlib docs and the Linux-hardening literature were not retrieved. The claim that pluginlib and Python launch execute code is UNVERIFIED here.
- **Hypothesis (H-B).** Against a v0.1- or TUF-verified install space, an attacker with write access as the robot runtime user gets non-manifest code executed in ≥3 of 5 pre-defined variants while verification reports *accept*. Running from a read-only, content-addressed image (e.g. dm-verity or squashfs) reduces this to 0 of 5.
- **Falsified if.** Fewer than 3 of 5 succeed against the baseline, **or** the read-only image still admits ≥1 variant (the mitigation is insufficient, which is itself a result).
- **Evidence required.** A working v0.1 (or python-tuf) verifier; five scripted attack variants in KAV-owned containers; a mitigation matrix.
- **Cost (prediction).** 10–15 founder-days, after v0.1 exists.
- **Commercial relevance (assumption).** Medium. This is the honest answer to "you verified it, but is it what's running?", and it sets up the C4/C5 upsell. Most buyers will not pay for this finding alone.
- **Publishability.** Medium-low. Security reviewers may call it expected. It is better suited as a reproducible teaching lab plus a technical note.
- **Kill criterion.** Stop if the first two variants both fail against the baseline (the gap is not material under this attacker model). Also stop if it is found to be documented already in ROS 2 security docs.

### C. Rollback and freshness without trusted time, under robot field-lifecycle state resets *(C3 + C6)*

- **Question.** For an intermittently connected robot, how do freshness policies (none, version high-water mark, TUF expiry, both, hardware ratchet) behave across the cells field robots actually hit: persisted versus reset verifier state (re-image, swapped controller), correct versus skewed clock, short versus long offline period?
- **Novelty check.** Version monotonicity and expiry are established (TUF L-011). Uptane already specifies attested time, refuses earlier times, gives Primaries without a clock an external means, and grades NTP, Roughtime and GPS (N-7). Hardware ratchets exist for boot components (N-8), but not for rootfs or applications. What appears open is only the measured trade-off in the *state-reset* and *long-offline* cells (N-7 gives no long-offline guidance in the part read; L-012 names missed key rotations as an open operational problem). **Assessed: mostly replication.** Labelled as such in trust-decomposition RQ3.
- **Hypothesis (H-C).** A high-water mark rejects 100% of replays while state persists and accepts them after a state reset. Expiry rejects replay after reset only when clock error is smaller than the expiry window. "Both" is never worse than either alone in any cell.
- **Falsified if.** Any of the three statements fails in the factorial grid (policy {4–5} × state {2} × clock {2} × attack {replay, freeze}).
- **Evidence required.** An extension of the RT-E001 harness: either adopt python-tuf (recommended) or add a version field to v0.1. Grid results table.
- **Cost (prediction).** 4–6 founder-days.
- **Commercial relevance (assumption).** Medium. It gives robot makers a clear answer to "what happens to downgrade protection when a technician swaps the compute module?"
- **Publishability.** Low as research. Good as a teaching note and as the natural RT-E002, which also closes RT-E001 test 10 honestly.
- **Kill criterion.** None needed for a replication. Timebox it at 6 days. If python-tuf integration exceeds 3 days, run the grid on v0.1 plus a version field and record why.

### D. Cross-organisation release evidence for a foreign relying party *(C3 + C6, toward C7; RATS passport case)*

- **Question.** A robot carries components released by several vendors, integrated by a second organisation and operated at a third party's site. Can that site operator verify offline that the installed set was released by each vendor and approved by the integrator, using existing TUF delegations, in-toto layouts and an Uptane-style version report? What exactly is missing?
- **Novelty check.** Uptane assumes one OEM-run Director (L-012, gaps §2.4). RATS defines the passport topology but no physical-machine profile (L-007). RFC 9683 excludes multi-vendor embedded systems (L-008). The open-source robotics Uptane backend is archived (N-10). One commercial OTA (Torizon) reportedly follows Uptane (N-11, anecdotal). A trade-press "passport" piece (foundrynet.io via RoboticsTomorrow, 2026-07-29) argues the need for AI agents and names no standard. **The RATS EAT and AR4SI drafts were not retrieved, so the novelty of an "attestation-result-style release passport" is UNVERIFIED.**
- **Hypothesis (H-D).** A three-organisation scenario (vendor, integrator, operator) can be expressed with TUF delegated targets plus in-toto with **no new cryptographic mechanism**. At least one operator requirement cannot be met without online contact with the integrator: revocation of a vendor key after deployment, or proof of which release is *intended* for this unit.
- **Falsified if.** All operator requirements are met offline by existing TUF/Uptane/in-toto constructs. That would be a useful negative result: "adopt, don't invent".
- **Evidence required.** A written threat model and requirements list (validated by ≥3 practitioner conversations, a G2 gate the founder controls); a python-tuf + in-toto prototype; a requirement-by-requirement coverage table.
- **Cost (prediction).** 15–25 founder-days, plus practitioner time that KAV does not control.
- **Commercial relevance (assumption).** Highest. This is Provenance's core proposition.
- **Publishability.** Medium. A design or profile paper is credible only with practitioner validation. Risk of being "an engineering profile", not research.
- **Kill criterion.** Stop at day 5 if the EAT/AR4SI or other retrieved drafts already define this profile. Then adopt it and switch to implementing it for ROS 2. Also stop if no practitioner conversation can be had by mid-January; the requirements would be invented.

### E. Measurement: how ROS 2 software is actually shipped, and what integrity evidence accompanies it *(C2/C3/C1/C7 adoption; gaps §2.6)*

- **Question.** In public ROS 2 repositories with deployment artifacts (Dockerfiles, compose files, bringup packages, CI release workflows), what fraction (i) ship colcon install spaces rather than debs, (ii) use `--symlink-install` in deploy images, (iii) sign images or artifacts (cosign, Notation, GPG), (iv) enable SROS 2 with `ROS_SECURITY_STRATEGY=Enforce`, (v) keep motion parameters outside the released package (this links to A)?
- **Novelty check.** N-6 measured ROS 1 internet exposure and explicitly did not scan ROS 2 or measure SROS 2. N-1 mined ROS Answers for misconfiguration, not deployment security. L-021 and the landscape doc establish that SROS 2 is off and permissive by default but give no adoption data. N-11 is anecdotal. **Assessed: an ROS 2 deployment-security adoption measurement appears unaddressed in the retrieved set.** Confidence is moderate. MSR-venue literature was not searched.
- **Hypothesis (H-E).** In a sample of ≥200 public ROS 2 repos with deployment artifacts, <5% enable SROS 2 in Enforce mode and <10% sign any shipped artifact.
- **Falsified if.** Either rate is ≥25% (the gap is smaller than assumed), **or** fewer than 100 qualifying repos can be found (the frame is unusable; inconclusive, not support).
- **Evidence required.** A pre-registered sampling frame and query list (GitHub code search), a coding sheet, double-coding of a 10% subset (a second coder or agent with founder audit), and the released dataset. Reading public repositories is not testing third-party systems. Still, inspecting registry signatures on `ros:*` images needs a founder scope decision (landscape open question 2).
- **Cost (prediction).** 8–12 founder-days.
- **Commercial relevance (assumption).** Medium-high. It turns the gap claim into data that can be quoted in outreach (after G1). Public repos underrepresent commercial fleets, and that bias must be stated.
- **Publishability.** Good (MSR or robotics-SE short paper, or a data note).
- **Kill criterion.** Stop at day 3 if the pilot query yields <100 qualifying repos.

## 3. Ranking

Scores run 0–5, higher is better. "Cost" is scored inversely, so 5 is cheapest. Weights: novelty confidence 25%, tractability in 90 days 20%, evidence cost 15%, commercial relevance 20%, publishability 20%. Scores are Agent 05 judgements (assumption), not measurements.

| Rank | Line | Novelty | Tractability | Cost | Commercial | Publishable | **Weighted** |
|---|---|---|---|---|---|---|---|
| 1 | **A. Configuration integrity of motion limits** | 4 | 4 | 4 | 5 | 4 | **4.20** |
| 2 | E. ROS 2 deployment-integrity measurement | 4 | 4 | 4 | 4 | 4 | **4.00** |
| 3 | D. Cross-org release evidence for a foreign relying party | 3 (UNVERIFIED) | 2 | 2 | 5 | 3 | **3.05** |
| 4 | C. Rollback without trusted time under state reset | 1 | 5 | 5 | 3 | 1 | **2.80** |
| 5 | B. Verify-to-execute gap on ROS 2 | 2 | 3 | 3 | 3 | 3 | **2.75** |

Sensitivity check, with the other weights rescaled proportionally:
- **Commercial 40% (Provenance-first):** A 4.40, E 4.00, D 3.54, C 2.85, B 2.81. D stays third but narrows the gap.
- **Equal weights:** A 4.2, E 4.0, D 3.0, C 3.0, B 2.8.
- **Novelty 40%:** A 4.16, E 4.00.

A ranks first under every weighting tried. D overtakes E (4.03 vs 4.00) only if three things hold together: commercial relevance carries 40% of the weight, D's novelty is confirmed (4), **and** practitioner access raises D's tractability to 3 and publishability to 4.

## 4. Recommendation

**Start line A after RT-E001.** Run the C grid as RT-E002, a cheap replication that closes test 10 honestly. Use E's search frame to pick A's stacks, so the two lines share work.

Suggested sequence (prediction, founder-days):
1. RT-E001 as pre-registered (v0.1 must first be implemented or imported).
2. RT-E002 = line C on python-tuf: 4–6 days. Teaching value; positions RobotTrust correctly.
3. Line A: 10–14 days. Kill check at the inventory (~day 5).
4. Line E, if A survives, or in parallel as desk work: 8–12 days.
5. Line D: novelty check only (retrieve the RATS EAT/AR4SI drafts, 1 day), plus practitioner interviews, as founder time allows. Do not build before the novelty check and interviews.
Total for steps 2–4 is about 22–32 founder-days, which fits the campaign with room for RT-E001, outreach and failures.

## 5. RobotTrust's honest positioning given TUF and Uptane

Recommended framing (proposal for founder G4 decision):

- **RobotTrust v0.1 = teaching artifact and experimental testbed.** Describe it as a deliberately minimal, single-role subset of TUF targets metadata, built to make each guarantee and non-guarantee testable (RT-E001). Do not describe it as a new mechanism, or as an alternative to TUF or Uptane.
- **v0.2 onward: adopt TUF (python-tuf) for release authenticity, freshness and key rotation. Do not extend the bespoke manifest format.** Re-implementing rollback, threshold and rotation logic would reproduce L-010/L-011 with less review. Keep v0.1 alive only as the teaching baseline that the TUF version is compared against.
- **KAV's contribution = a ROS 2-specific profile plus measurements of the robot-specific gaps.** The profile says *what* must be covered: install space, launch files, resolved parameters, firmware images, SROS 2 enclave material. The measurements are lines A and E, and B later. The cross-organisation profile (D) comes once its novelty is checked.
- **Wording to avoid:** "secure robot updates", "verified robot", "attestation", "trusted robot software". **Wording that is defensible:** "release-authenticity checks for ROS 2 artifacts built on TUF; KAV studies what robot deployments leave outside those checks."

## Claims and evidence

| # | Claim | Label | Evidence / source |
|---|---|---|---|
| 1 | RobotTrust v0.1's mechanism is a single-role subset of TUF targets metadata. TUF and Uptane address rollback, freeze, mix-and-match and key compromise. | established | L-010, L-011, L-012 via `research/literature/gaps.md` §1 |
| 2 | RobotTrust v0.1 is not yet implemented in this repository. | observed | `projects/robottrust/README.md` |
| 3 | The Canelas et al. ISSTA 2024 study of ROS misconfiguration does not address tampering or integrity, or where parameter files live. | established (abstract and body, machine-read) | N-1 |
| 4 | The ROS 2 threat model draft lists unauthorised configuration modification, and says node parameters are freely modifiable by any DDS participant. | established | N-2 |
| 5 | Runtime trajectory attestation for robot arms under parameter modification exists (TAT). | established (abstract only) | N-3 |
| 6 | No retrieved source measures where motion-limiting parameters live relative to signed releases. | observed absence within N-1 to N-12, L-001 to L-022; wider literature UNVERIFIED | §1 |
| 7 | ≥30% of motion-limiting parameters come from outside the release artifacts in ≥3 of 4 stacks. | hypothesis (H-A) | untested |
| 8 | ROS 2 load paths allow non-manifest code to execute after verification in ≥3 of 5 variants. | hypothesis (H-B) | untested. Pluginlib and Python launch behaviour UNVERIFIED |
| 9 | IMA appraises file data on first access and does not detect changes made after access. | established | N-9 |
| 10 | Uptane best practices specify attested time and refuse earlier times. No long-offline guidance was found in the portion read. | established / observed absence | N-7 (first 100k of 165k chars) |
| 11 | Jetson rollback protection ratchets boot components via fuses, and its docs do not address rootfs or applications. | established / observed absence | N-8 |
| 12 | High-water mark versus expiry trade-off under state reset (H-C). | hypothesis (expected from established design) | trust-decomposition RQ3 |
| 13 | A three-organisation release scenario is expressible with TUF delegations plus in-toto with no new mechanism, but at least one operator requirement needs online contact (H-D). | hypothesis | untested. Novelty UNVERIFIED pending RATS EAT/AR4SI drafts |
| 14 | The ROS 1 internet scan (VehicleSec 2024) did not scan ROS 2 or measure SROS 2 adoption. | established | N-6 |
| 15 | <5% of public ROS 2 deploy repos use SROS 2 Enforce, and <10% sign artifacts (H-E). | hypothesis | untested |
| 16 | An open-source robotics Uptane backend (Airbotics) exists and is archived. | established | N-10 |
| 17 | Practitioners say ROS 2 OTA is "far from a solved problem". Torizon OTA reportedly follows Uptane. | established as a statement made; anecdotal as evidence | N-11 |
| 18 | Founder-day costs for A–E. | prediction | Agent 05 estimate; no hardware or spend assumed |
| 19 | Commercial relevance ratings. | assumption | no customer evidence exists |
| 20 | Weighted scores and ranking. | assumption (judgement) | §3 |

## Open questions for the founder

1. **Positioning (G4).** Do you accept "RobotTrust v0.1 = teaching subset of TUF; v0.2 adopts python-tuf; KAV studies the ROS 2-specific gaps"? This changes the RobotTrust README and any public wording.
2. **Charter gap.** Line A needs configuration integrity to exist as a category. Add C2b or C9 "configuration integrity", or keep it under C2 with an explicit note? Agent 03 raised the same question.
3. **Weights.** Are novelty 25 / tractability 20 / cost 15 / commercial 20 / publishability 20 the right weights? A Provenance-first weighting narrows D's gap but leaves the order unchanged. D moves up only if the RATS-draft check confirms its novelty.
4. **Scope (AGENTS.md §4).** Line E reads public GitHub repos. Is that in scope? Separately, may agents inspect public registry metadata (signatures) for `ros:*` images?
5. **Practitioners.** Line D, and the commercial scores for every line, depend on talking to integrators or operators. Can you name 3 conversations you could plausibly have by mid-January (G2 remains yours)?
6. **Stacks for line A.** Do you have a preferred robot (or the stack from your earlier RobotTrust work) that should be one of the four?
7. **v0.1 import.** RT-E001 and lines B and C need a working verifier. When will the earlier RobotTrust work on your machine be imported?
