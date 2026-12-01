---
task: H4-community-map
agent: "19"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# Community map: where machine trust and robot software security are discussed

All pages retrieved 2026-12-01 via WebSearch/WebFetch. "Activity signal" records only what the retrieved page showed. If a page could not be read, the entry says UNVERIFIED and states what would verify it. Nothing here has been posted, joined or messaged (gate G2).

How KAV should contribute everywhere: answer the question that was asked, with specifics. Mention RobotTrust only where it bears directly on the question, and disclose the affiliation. One moderator on ROS Discourse hid a vendor post after community flags and asked that the thread "stay focused on technical patterns and not on people or vendors" (see §1.3). Read that as the house rule.

## 1. Robotics communities

### 1.1 ROS Discourse, `security` tag
- URL: https://discourse.openrobotics.org/tag/security/104 (also tags `sros`, `sros2`)
- Discussed: SROS2 / DDS-Security, robot network monitoring, security advisories, execution authorization, and in the past the ROS 2 Security WG meetings.
- Activity signal (observed): 30 topics on the first page. Recent ones: RoboShield v2 inline command firewall (2026-10-13, 0 replies); "Should robot software have execution authorization separate from deployment?" (2026-09-22, 7 replies); a gz-sim WebsocketServer advisory (2026-06-18); eBPF network attribution (2026-04-30). Activity is low: a handful of topics per year, many with 0 replies.
- How KAV can contribute: answer the open questions on integrity and authorization (draft reply-04). Later, post a technical note about release-manifest verification for ROS 2 deployments, but only after RobotTrust exists publicly and has passed review (G1).

### 1.2 ROS 2 Security Working Group
- URL: archived wiki https://mirror.umd.edu/roswiki/ROS2(2f)WorkingGroups(2f)Security.html; meeting threads on Discourse.
- Activity signal (observed): the last WG-meeting threads under the security tag date from 2020 (e.g. "ROS 2 Security Working Group Meeting (04-28-2020)") and a 2021 breakout talk. No 2025–2026 WG meeting thread appeared on that page.
- Status: **UNVERIFIED as active.** It appears dormant. To confirm, check the current ROS working-groups list or ask in Discourse.
- Related live signal (observed, ROS PMC minutes 2026-07-28, https://discourse.openrobotics.org/t/ros-pmc-minutes-for-july-28-2026/57022): a project "security officer" role is under discussion and is "growing in importance" because "OSRF has obligations under the European Cyber Resilience Act to publish known vulnerabilities to downstream users". The minutes also say "the TGC is standing up a security subcommittee". The minutes do not mention SBOMs, signing or provenance.
- How KAV can contribute: follow the TGC security subcommittee as it forms. Offer reproducible test material on release integrity, not opinions.

### 1.3 ROS Discourse, OTA and fleet-update threads (no single category)
- URLs: https://discourse.openrobotics.org/t/is-ota-for-ros-2-robots-a-solved-problem/58933 (opened 2026-10-18, last reply 2026-10-23); https://discourse.openrobotics.org/t/how-are-you-handling-firmware-updates-on-fleet-robots-without-bricking-one/57050 (2026-07-29 to 2026-09-07)
- Discussed: Docker/OSTree/Mender for the companion computer, MCUboot/MCUmgr for MCUs, A/B slots, test-then-confirm. Signing, anti-rollback and version verification are named as requirements but never explained.
- Activity signal (observed): 6 and 5 replies respectively, practitioners from robot companies and an embedded vendor (Toradex). A moderator hid one vendor post after flags.
- How KAV can contribute: drafts reply-02 and reply-03.

### 1.4 ROS signing-key infrastructure threads
- URLs: https://discourse.openrobotics.org/t/ros-signing-key-migration-guide/43937 (2025, 46 replies, about 15.9k views); downstream https://github.com/autowarefoundation/openadkit/issues/179 (open: the ROS snapshot builder key expires 2027-06-01; maintainer says "Recheck in March 2027").
- Signal (observed): key rotation for apt repositories is a recurring and widely felt pain. The migration thread does not state the new key's fingerprint or how users can verify it.
- How KAV can contribute: this is not KAV's lane. Note it as evidence of the problem and do not reply.

### 1.5 Autoware / Open AD Kit (GitHub issues)
- URL: https://github.com/autowarefoundation/openadkit/issues
- Discussed (observed): release gating on scans and evidence, SBOM per image (#185, closed 2026-11-19), signing-key expiry (#179), and provenance/signing gaps (#215, opened 2026-11-17, 0 comments).
- How KAV can contribute: draft reply-01 on #215.

### 1.6 Conferences: robotics
| Event | Date / place | Status |
|---|---|---|
| ROSCon Global 2026 | 2026-09-22 to 24, Toronto. Talk CFP closed 2026-04-26 | observed (CFP thread https://discourse.openrobotics.org/t/call-for-proposals-global-roscon-2026-in-toronto/53171). Already past |
| ROSCon UK 2026 | 2026-10-21 to 23, Edinburgh, about 240 attendees | observed (recap https://discourse.openrobotics.org/t/roscon-uk-2026-recap-thank-you-edinburgh-see-you-in-bristol-2027/59365). Recap names no security talks |
| ROSCon UK 2027 | 2027-07-05 to 07, Bristol Robotics Laboratory | observed (same recap). Most realistic near-term venue for a lightning talk or BoF |
| ROSCon Global 2027 | location and dates | **UNVERIFIED.** No announcement found |
| ROSCon Korea 2027 | listed for 2027-02-17 | **UNVERIFIED.** Seen only as a search-result title (osralliance.org) |
| CMU CyLab Robotics Security & Privacy Workshop | 2025-07-28 to 29. Breakouts included "Supply Chain Security re: Software and Hardware" | observed for 2025 (https://cylab.cmu.edu/research/robotics-security-and-privacy-initiative/robotics-workshop/index.html). **2026/2027 edition UNVERIFIED** |

## 2. Supply-chain and update-security communities

### 2.1 OpenSSF Supply Chain Integrity WG (SLSA, gittuf, GUAC, S2C2F, Zarf)
- URL: https://github.com/ossf/wg-supply-chain-integrity
- Activity signal (observed): meets every other Wednesday at 9 AM Pacific; 106 commits. The page did not show last-commit dates. The former Digital Identity Attestation WG redirects here (https://github.com/ossf/wg-digital-identity-attestation).
- How KAV can contribute: bring a robotics deployment case to a WG meeting: multi-artifact releases (OS image, containers, MCU firmware, parameters) that must verify offline.

### 2.2 SLSA
- URL: https://slsa.dev/community; issues at https://github.com/slsa-framework/slsa/issues; #slsa on OpenSSF Slack; slsa-discussion Google Group
- Activity signal (observed): a weekly Specification meeting is active. The Community and Tooling meetings are archived ("no longer holds these meetings regularly").
- How KAV can contribute: comment on spec issues only where robot or embedded deployment adds something new, such as verification on air-gapped devices.

### 2.3 Sigstore
- URL: https://github.com/sigstore/community; Sigstore Slack
- Activity signal (observed): community meetings on the 1st Thursday (10am EST) and 3rd Thursday (3pm PST) of each month. No specific dates were visible.
- How KAV can contribute: report usability findings from verifying Sigstore bundles offline on robots. This needs experiments KAV has not run yet.

### 2.4 TUF (The Update Framework)
- URLs: https://theupdateframework.io/ ; meeting notes https://hackmd.io/jdAk9rmPSpOYUdstbIvbjw
- Activity signal (observed): "TUF and Friends" monthly meeting; latest notes dated 2026-11-04, with earlier notes in Sep, Aug, Jul, Jun and May 2026. An Uptane re-introduction was on the agenda 2026-02-04, and a 2024 discussion covered embedded SWUpdate. Robotics was not mentioned.
- How KAV can contribute: robotics is absent from this community, so a short robotics use case, presented at a meeting, could be new to them.

### 2.5 Uptane
- URLs: https://uptane.org (standard 2.1.0 is latest); https://github.com/uptane; uptane-standards@googlegroups.com; Discord
- Activity signal (observed): GitHub issues active in 2026 (e.g. uptane-standard#270 closed 2026-06-30; aktualizr#137 opened 2026-09-09). The blog's latest post is 2024-10-18 ("Uptane and the EU's New Cyber Resilience Act"). The bi-weekly standard meeting is described in 2024 posts; **its current cadence is UNVERIFIED**.
- How KAV can contribute: Uptane's multi-ECU model maps closely onto robots (companion computer plus MCUs). A written comparison of a robot with Jetson + STM32 against an Uptane primary/secondary setup would be useful to both communities. It must cite Uptane, not reinvent it.

### 2.6 CNCF TAG Security (page also says "TAG Security and Compliance")
- URL: https://tag-security.cncf.io ; https://contribute.cncf.io/community/tags/security-and-compliance/
- Activity signal (observed): weekly Americas meeting (Wed 10am UTC-7) and bi-weekly APAC meeting (Thu 11am UTC+9). Software Supply Chain Best Practices v2 released March 2025. A Software Supply Chain WG exists, led by Michael Lieberman. The page did not explain the exact current name.
- How KAV can contribute: low priority. The focus there is cloud-native, and robots run containers but are not clusters.

### 2.7 EU regulatory: ENISA guidance and Open Regulatory Compliance
- ENISA *Technical Advisory on Secure Update Mechanisms* v1.0, November 2026 (https://www.enisa.europa.eu/sites/default/files/2026-11/ENISA%20Technical%20Advisory%20-%20Update%20Mechanisms%20-%20v1.pdf). Observed content: it covers signed metadata, a root trust anchor, anti-rollback counters, metadata expiry and freshness, and binding multi-artefact releases to prevent mix-and-match. It names TUF and Uptane as consistent frameworks but does not require them. It references CRA (EU) 2024/2847 and says it is not legal advice.
- This is a document, not a community. It gives KAV a shared vocabulary for its target segment of EU robot makers.
- Eclipse Open Regulatory Compliance (ORC) mailing list: **UNVERIFIED.** Seen only as search-result titles (eclipse.org/lists/open-regulatory-compliance). To verify, fetch the list archive and check for 2026 activity.

## 3. Attestation standards

### 3.1 IETF RATS working group
- URLs: https://datatracker.ietf.org/wg/rats/about/ ; archive https://mailarchive.ietf.org/arch/browse/rats/ ; list rats@ietf.org
- Activity signal (observed): active charter. Chairs are Kathleen Moriarty and Ned Smith. The mailing list was very active, with 15 messages from 2026-11-29 to 2026-12-01 on CoRIM-12 review, EAR-07, pkix-key-attestation-08, and AI model admission drafts. 2026 milestones cover epoch-markers, endorsements, ear, ar4si and reference-interaction-models.
- Fit: RATS covers hardware-rooted attestation, which RobotTrust v0.1 is **not**. KAV should go there to learn and use the correct vocabulary (Attester, Verifier, Relying Party, Endorsement, Reference Value), not to present RobotTrust. One plausible link: a signed release manifest could become a *reference value* source (CoRIM) for a future verifier. That is a hypothesis to study, not a claim.

## 4. Security conferences, 2026–2027
| Event | Date / place | Relevance | Status |
|---|---|---|---|
| ACSAC 2026 | 2026-12-07 to 11, Los Angeles | Applied security; 2026 theme is agentic systems | observed (https://www.ieee-security.org/CFP/upcoming-conferences.html). Attend or watch only |
| NDSS 2027 SafeOSE workshop | 2027-03-22. **Paper deadline 2026-12-10** (8 pages, double-blind) | Topics include "SBOM, CBOM, AI-BOM, and provenance in open-source ecosystems" and open standards | observed (https://www.ndss-symposium.org/?p=25403). The deadline is 9 days away, too soon for a credible paper |
| IEEE S&P 2027 + workshops | 2027-05-17 to 19, workshops 2027-05-20, Montreal | Workshop list not yet visible | observed (https://sp2027.ieee-security.org/index.html). **Workshop names UNVERIFIED** |
| USENIX Security 2027 | 2027-08-11 to 13, Denver. Cycle 2 paper deadline 2027-01-26 | Top venue, unrealistic for now | observed (https://www.usenix.org/node/321195) |
| VehicleSec | '26 was 2026-08-10 to 11, Baltimore. Scope includes drones, robots, "secure software/hardware updates" | Good fit for a 6-page WIP or position paper, or a demo | '26 observed (https://www.usenix.org/node/315631). **'27 UNVERIFIED** |
| SafeThings (IEEE S&P workshop) | 2025 edition exists (https://safethings25.ieee-security.org/) | IoT/CPS safety and security | **2027 edition UNVERIFIED** |

## 5. Potential collaborators (from public work only; no contact details)

Names come only from the retrieved pages. Listing someone here does not mean they know KAV or have agreed to anything.

| Who | Public work | Why relevant |
|---|---|---|
| Victor Mayoral Vilches, Ruffin White, Gianluca Caiazza, Mikael Arguedas | "SROS2: Usable Cyber Security Tools for ROS 2", arXiv:2208.02615 (2022) https://arxiv.org/abs/2208.02615 | Foundational ROS 2 security tooling. KAV's work sits beside it: SROS2 covers communication, KAV covers release artifacts |
| Tahmid Hasan Sakib, Yago Romano Martinez, Carter Brady, Syed Rafay Hasan, Terry N. Guo | "Supply Chain Exploitation of Secure ROS 2 Systems…Keystore Exfiltration", arXiv:2511.00140, IEEE MILCOM 2025 Workshops https://arxiv.org/abs/2511.00140v1 | A trojanized Debian package defeated SROS2. Direct motivation for verifying package integrity before installation |
| Leming Shen, Shikai Geng, Yuanqing Zheng, Chris Xiaoxuan Lu | "Seeing is Not Believing: Breaking the Physical-to-Digital Trust Boundary in Robotics", arXiv:2609.08280 (2026-09) https://arxiv.org/abs/2609.08280 | Shows that verifiers receiving robot telemetry can be fed fabricated data via a preloaded hook. This is exactly the line between artifact integrity and runtime integrity |
| Can Ozkan, Xinhai Zou, Dave Singelee | "Supply Chain Insecurity: The Lack of Integrity Protection in SBOM Solutions", arXiv:2412.05138 https://arxiv.org/abs/2412.05138 | SBOMs without integrity protection, relevant if KAV manifests reference SBOMs |
| Md Wasiul Haque, Md Erfan, Sagar Dasgupta, Md Rayhanur Rahman, Mizanur Rahman | "Security Vulnerabilities in Software Supply Chain for Autonomous Vehicles", arXiv:2509.16899 https://arxiv.org/abs/2509.16899 | Static analysis of Autoware, Apollo and openpilot |
| Justin Cappos | Created TUF (NYU Tandon) https://engineering.nyu.edu/news/cloud-native-project-update-framework-hits-top-level-cncf-status | TUF is the established update-security design that KAV should build on |
| Limin Jia, Christopher Timperley (program chairs) | CMU CyLab Robotics Security & Privacy Workshop 2025 | Academic robotics-security community with a supply-chain breakout |
| Kathleen Moriarty, Ned Smith (RATS chairs, role only) | IETF RATS | Authoritative venue for attestation vocabulary |
| Michael Lieberman (role per TAG page) | CNCF TAG Security Software Supply Chain WG lead | Supply-chain best-practices papers |
| GitHub `oguzkaganozt` | Open AD Kit release pipeline issues #179, #185, #215 | Practitioner actively hardening a robotics/AV release pipeline |
| Discourse `RLSOK` | Execution-authorization layer for ROS 2 (thread 57585) | Adjacent work on release identity, revocation and config binding. Could be a collaborator or a competitor; assess before engaging |
| Discourse `sokstherobot`, `JM_ROS`, `Daniel_Morais` (Toradex) | Substantive replies in the firmware and OTA threads | Practitioners who know MCU and OS update mechanics |
| Discourse `tomoyafujita` | Expressed interest in the ROS security role (PMC minutes 2026-07-28) | Possible future ROS security contact. Do not approach before that role exists |
