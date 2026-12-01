---
task: H4-market-landscape
agent: "14"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# Market landscape: robot software-release integrity

*Agent 14 (Market Researcher) · retrieved 2026-12-01 · draft, not reviewed*

**How to read this.** Every factual claim links to a page that was actually retrieved on 2026-12-01. Where a page could not be retrieved, or only a secondary source was available, it says so. Things nobody has checked are marked **UNVERIFIED**. KAV's problem statement ("robot makers' release-approval evidence is scattered, and they cannot easily prove to customers which signed release is deployed") is a **hypothesis** throughout. Nothing here validates it.

**No market-size figures.** I found none with a stated source and method, so none appear here.

**Charter categories used** (research/charter.md §4): C2 artifact integrity, C3 release authenticity, C4 hardware-rooted attestation, C5 runtime integrity, C1 identity. RobotTrust v0.1 covers only C2 and C3. Note that `projects/robottrust/README.md` says RobotTrust is "not yet implemented in this repository" (observed).

---

## 1. Adjacent and competing solutions

Overlap scale with RobotTrust v0.1 (signed release manifest plus independent verification): **High** means the same mechanism, **Partial** means a related mechanism inside a larger product, **Low** means a different problem.

### 1a. Software supply-chain security (open source and commercial)

| Solution | What it does (source) | Overlap with RobotTrust | Gap left for KAV |
|---|---|---|---|
| **Sigstore** (Cosign, Fulcio, Rekor) — https://docs.sigstore.dev/about/overview/ | "An open source project for improving software supply chain security". Cosign signs, Fulcio binds signatures to identities, Rekor is "an immutable, append-only ledger". | **High** (C2/C3). Artifact signing with an identity-bound certificate and a transparency log is more mature than RobotTrust v0.1. | Sigstore is not robot-specific. It does not record which release is *deployed on which machine*. Its public-good instance assumes online verification, and whether that suits air-gapped robots is UNVERIFIED for robot fleets. KAV should build on Sigstore, not compete with it. |
| **in-toto** — https://in-toto.io/ | "Designed to ensure the integrity of a software product from initiation to end-user installation". It is "a CNCF graduated project". | **High** (C2/C3 plus build-step provenance). It is a superset of a signed manifest. | It has no robot fleet or deployment view. A KAV manifest could be an in-toto attestation rather than a new format (assumption, to be checked by an engineering agent). |
| **SLSA** — https://slsa.dev/ | "A security framework". The latest released spec listed is v1.2. | **Partial**. Build provenance levels, not deployment evidence. | SLSA says nothing about the deployed robot state. It is a vocabulary KAV's assessment could map to. |
| **The Update Framework (TUF)** — https://theupdateframework.io/ | Secures update systems "even against attackers that compromise the repository or signing keys". It is a CNCF graduated project. | **High** for C3 (role separation, freshness and rollback protection). RobotTrust v0.1 lacks these. | TUF covers update delivery, not evidence of human release approval or a customer-facing proof of what is deployed. |
| **Chainguard** — https://www.chainguard.dev/ | Hardened containers "rebuilt from source daily", a vetted library catalogue, VM images and CI/CD actions. The page does not mention embedded systems, robotics or firmware. | **Low**. It is an upstream supplier of hardened components. | Chainguard does not target robot releases. A robot maker may consume its images but still needs release and deployment evidence. |

### 1b. OTA and update platforms for embedded, automotive and robots

| Solution | What it does (source) | Overlap | Gap left for KAV |
|---|---|---|---|
| **Uptane** — https://uptane.org/ | "The first software update security system for the automotive industry". A Linux Foundation Joint Development Foundation project. Its adopter list could not be retrieved (UNVERIFIED). | **High** for C3 in vehicles. | It is automotive-focused. Uptane's own pages say nothing about robotics adoption (UNVERIFIED either way). |
| **Mender** (Northern.tech) — https://mender.io/ | "Secure, reliable, and scalable OTA updates for IoT devices". It advertises "Encrypted, signed, and anchored trust" and claims to be "Fully EU CRA compliant" (vendor claim, not verified). Pricing at https://mender.io/pricing: Basic "$34/month" for up to 50 devices, Professional "$291/month" for up to 250, Enterprise custom. | **High**. Signed update artifacts plus fleet deployment state. | The page does not mention robotics. Whether Mender exports *customer-facing, independently verifiable* proof of the deployed release is UNVERIFIED. This is the specific gap the KAV hypothesis relies on. |
| **Foundries.io** (FoundriesFactory) — https://foundries.io/ | "A cloud-native DevOps platform to build and deploy secure solutions for IoT & Edge". It offers TUF-compliant secure updates and secure boot (Arm PSA, Intel PTT). Customer stories include FORT Robotics, Tailos and idealworks. Login is moving to Qualcomm ID. A Qualcomm acquisition is plausible but was not confirmed on the page (UNVERIFIED). Pricing at https://foundries.io/pricing/: Production "$2,500 / month", Enterprise "$15,000 / month". | **High** (C2/C3, plus C4 via secure boot). It already sells to robot makers. | **This is the closest commercial competitor.** The gaps that remain are vendor neutrality (FoundriesFactory implies its own LmP OS and pipeline) and evidence for *customers and auditors* rather than for the OEM's own operations (hypothesis). |
| **balena** — https://www.balena.io/ | A "container-based technology stack that enables you to develop, deploy, manage, and scale fleets of IoT Linux devices". It lists "Robotics & Drones" as an industry and mentions SBOM tracking, vulnerability management and failsafe updates. Its homepage does not mention signed releases or secure boot. | **Partial**. | Its signing and attestation posture is UNVERIFIED from the homepage. |
| **RAUC** — https://rauc.io/ | An open-source embedded Linux update client. It "uses X.509 cryptography to sign and verify your update bundles". | **High** at the device level (C2/C3). | It has no release-approval evidence or cross-organization verification. It is a likely component in robot makers' stacks (assumption). |

### 1c. Robotics fleet management and operations platforms

| Solution | Status and what it does (source) | Overlap | Gap left for KAV |
|---|---|---|---|
| **Formant** — https://www.formant.ai/ (formant.io redirects here) | Operating, with a "© 2026 Formant, Inc" notice. "Formant connects robots, operators, enterprise systems, and AI agents through a governed layer." The homepage does not mention OTA deployment or detailed security. | **Low** | It is a possible *integration partner*, surfacing a "verified release" status in operator views (hypothesis). |
| **InOrbit** — https://www.inorbit.ai/ | "AI-powered robot orchestration platform driving software-defined operations at scale". The homepage does not mention software deployment or security. | **Low** | Same as Formant: an integration channel, not a competitor (hypothesis). |
| **Viam** — https://www.viam.com/ | "Agentic infrastructure to develop, deploy, and operate robotics applications safely". It pushes software, ML models and configuration remotely, and offers "security, monitoring, staged rollouts, and canary deployments across the fleet". | **Partial**. It knows what is deployed where. | Whether Viam signs releases or gives third parties verifiable evidence of deployed state is UNVERIFIED. This is a potential competitor if it adds that feature. |
| **Freedom Robotics** | The site https://www.freedomrobotics.ai/ could not be retrieved because its robots.txt was unreachable. Only a seed-funding article exists (https://www.therobotreport.com/freedom-robotics-raises-seed-funding-robotic-fleet-controls/, not fetched). **Current status UNVERIFIED.** | n/a | Do not list it as an active competitor until its status is confirmed. |

### 1d. Robotics, OT and product-security companies

| Solution | What it does (source) | Overlap | Gap left for KAV |
|---|---|---|---|
| **Alias Robotics** — https://aliasrobotics.com/ | It now positions itself as "the EU's leading Cybersecurity AI lab". Robot products include RIS ("Robot Immune System"), BlackBox ("tamper-evident robot forensics") and Alurity. Services cover threat models, assessments and certification. The homepage does not mention firmware or software integrity, SBOMs, the CRA or the Machinery Regulation. | **Partial, and high for the *assessment offer***. Alias already sells robot security assessments. | **This is the closest competitor to the pilot offer** (as opposed to the tool). KAV's angle would be a narrow, release-evidence-specific assessment with an open-source verifier (hypothesis). |
| **Cybellum** — https://cybellum.com/ | A product security platform for device makers. It produces SBOMs from binaries and automates regulatory evidence for "FDA PMA, ISO 21434, CRA". It covers automotive, medical and industrial. The homepage does not mention robotics. | **Partial** (compliance evidence, SBOM). | It does not cover release signing or deployed-release proof (inferred from the homepage only). |
| **Finite State** — https://finitestate.io/ | Firmware SBOM analysis, vulnerability ranking, automated attack testing, compliance evidence for "EU CRA, FDA, and FCC", and managed CRA reporting services. | **Partial** | Same gap as Cybellum. Both are well-funded alternatives for "CRA evidence" budgets (assumption). |

### 1e. Robot identity and attestation specifically

| Solution | What it does (source) | Overlap | Notes |
|---|---|---|---|
| **ROS 2 SROS2** — https://github.com/ros2/sros2 | "Provides the tools and instructions to use ROS 2 on top of DDS-Security". The ROS docs page was blocked by bot protection. | **Low** (C1/C7 communication security, not release integrity). | It is middleware security, not artifact provenance. |
| **Keylime** — https://keylime.dev/ | "A highly scalable remote boot attestation and runtime integrity measurement solution" based on TPM 2.0. A CNCF sandbox project. | **Low** for v0.1, **High** for Provenance's later C4/C5 ambitions. | Keylime is not robot-specific. RobotTrust is *not* attestation (AGENTS.md §2.4). |
| **WISeKey WISeRobot** — https://www.wisekey.com/?p=48818 | "Each robot is endowed with a secure digital identity, enabling full traceability". "Hardware-level PQC chips" anchor the identity chain. The roadmap lists 2024 and Q1 2025 milestones, and whether they were completed is unstated. Page modified 2026-05-19. | **Partial** (C1 identity, hardware-rooted). | This is the closest match to "robot identity" as a named product. |
| **OpenMind FABRIC** — https://techcrunch.com/?p=3033453 (TechCrunch, 4 Aug 2025) | A protocol that "allows robots to verify identity and share context and information with other robots". | **Low/Partial** (C1). | Robot-to-robot identity, not release integrity. |
| **peaq / peaqOS** — https://thenextweb.com/news/world-id-peaqos-human-verification-robots-machines (21 Aug 2026) | "Robots can use peaq decentralized identifiers for machine identity", with links to World ID. | **Low** (C1, DID-based). | A web3 positioning. It shows that "machine identity" is becoming a crowded narrative. |
| **Siemens Cre8Ventures / Minima** — https://blogs.sw.siemens.com/cre8ventures/2026/03/04/embedded-trust-for-autonomous-industrial-systems/ | Argues for on-device, tamper-evident logs ("Data is timestamped and hashed at source"), with a drone demo and a blockchain-enabled SoC in development. | **Low** (log integrity). | It shows that an incumbent ecosystem (Siemens) is exploring the space. |
| RaonSecure "digital IDs for robots" | An article exists at https://www.globalsources.com/sourcing-digest/raonsecure-develops-digital-ids-for-robots-and-ai-agents/, but the body was not retrievable. **UNVERIFIED.** | — | — |

**Landscape takeaways (analysis, not fact):**
1. The *mechanism* RobotTrust v0.1 implements (hash manifest, Ed25519 signature, verify) is fully covered by established open-source tools: Sigstore, in-toto, TUF, RAUC and Uptane. It is not a differentiator, and must not be presented as one (AGENTS.md §2.3).
2. OTA platforms such as Foundries.io and Mender already sign releases *and* know fleet deployment state. The one gap left for KAV is the KAV hypothesis itself: **vendor-neutral, customer- and auditor-facing evidence** of release approval and deployed state, across organizational boundaries. No retrieved page shows a product doing exactly this, but absence from homepages is weak evidence.
3. For the *assessment* offer, the closest competitors are Alias Robotics (robot security assessments) and CRA-evidence platforms (Cybellum, Finite State).

---

## 2. Regulatory drivers (primary sources)

### 2a. EU Cyber Resilience Act: Regulation (EU) 2024/2847

Sources: the full text at https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32024R2847 (retrieved in chunks); canonical ELI https://eur-lex.europa.eu/eli/reg/2024/2847/oj/eng; Commission page https://digital-strategy.ec.europa.eu/en/policies/cyber-resilience-act (last updated 23 November 2026).

- **Dates (Art. 71(2), verbatim):** "This Regulation shall apply from 11 December 2027." "However, Article 14 shall apply from 11 September 2026 and Chapter IV (Articles 35 to 51) shall apply from 11 June 2026." It entered into force on 10 December 2024 (Commission page).
  - As of today (2026-12-01), **Art. 14 reporting obligations already apply**. Full obligations apply in about 12 months.
- **Scope (Art. 2(1)):** "This Regulation applies to products with digital elements made available on the market…". The exclusions in Art. 2(2) name Regulations 2017/745 and 2017/746 (medical devices) and 2019/2144 (motor vehicles). The Machinery Regulation is **not** in that exclusion list as retrieved. My reading is that networked robots placed on the EU market fall under both the CRA and the Machinery Regulation. Whether any robot type is an "important" or "critical" product class (Annexes III/IV) was not checked: **UNVERIFIED**.
- **Obligations relevant to releases and updates** (Annex I, as retrieved; the extraction tool shortened some quotes):
  - Part I (2)(c): "ensure that vulnerabilities can be addressed through security updates", including automatic updates where applicable.
  - Part I (2)(f): "protect the integrity of stored, transmitted or otherwise processed data", including programs and configuration, against unauthorised manipulation.
  - Part II (1): identify and document components, "including by drawing up a software bill of materials".
  - Part II (7): "provide for mechanisms to securely distribute updates for products with digital elements".
  - Part II (8): security updates "disseminated without delay" and "free of charge" (with a narrow tailor-made exception).
  - Art. 13(8): "the support period shall be at least five years" (subject to the second subparagraph).
  - Art. 14(1): manufacturers "shall notify any actively exploited vulnerability…" to the designated CSIRT and ENISA.
- **Commission guidance** dated 27 July 2026 exists according to the Commission page. Its content was not reviewed.

### 2b. EU Machinery Regulation: Regulation (EU) 2023/1230

Sources: the full text at https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32023R1230; corrigendum https://eur-lex.europa.eu/eli/reg/2023/1230/corrigendum/2023-07-04/oj/eng (body not rendered; text read from a copy at https://www.ibf-solutions.com/fileadmin/Dateidownloads/corrigendum-l169-35-english.pdf); EU-OSHA https://osha.europa.eu/mt/legislation/directive/regulation-20231230eu-machinery.

- **Application date: 20 January 2027.** The consolidated HTML retrieved still reads "It shall apply from 14 January 2027". The corrigendum (OJ L 169) corrects Art. 54: "for: '14 January 2027', read: '20 January 2027'". EU-OSHA confirms "The Regulation applies from 20 January 2027." **That is about 7 weeks from today.**
- **Annex III EHSR 1.1.9 "Protection against corruption"** (excerpts as retrieved): "Software and data that are critical for the compliance of the machinery or related product" must be "identified as such and shall be adequately protected against accidental or intentional corruption". "The machinery or related product shall collect evidence of a legitimate or illegitimate intervention". Per the extraction summary, the machine must also identify its safety-critical software, provide that information on request, and log modifications of its software or configuration. The exact wording of the last two points should be re-read in the primary text (marked partially verified).
- **Annex III EHSR 1.2.1 "Safety and reliability of control systems":** control systems must withstand "reasonably foreseeable malicious attempts from third parties leading to a hazardous situation". Point (f) requires "the tracing log of the data generated in relation to an intervention and of the versions of safety software uploaded" to be "enabled for five years after such upload".
  - **This is the most direct regulatory hook for KAV's hypothesis.** EU-market machinery must keep a log of which safety-software versions were uploaded, keep it for five years, and collect evidence of interventions. That is a regulatory demand for "which release is deployed" evidence. It is not proof that makers currently struggle to produce that evidence.
- **Postponement pressure (status uncertain):**
  - In January 2026, industry associations (CECE, CECIMO, EGMF, FEM and others) asked the Commission to "postpone the application" of 1.1.9 and 1.2.1 and align them with the CRA (11 December 2027). They cited harmonised standards "not expected to be published until late 2026" (https://www.cecimo.eu/wp-content/uploads/2026/01/Joint-industry-Position-on-cybersecurity-provisions-in-the-Machinery-Regulation-1.pdf).
  - CECE met DG GROW on 22 January 2026. The Commission "heard the concerns" (https://www.cece.eu/news/cece-meets-dg-grow-to-discuss-postponement-of-cyber-requirements-in-the-machinery-regulation).
  - ETUC opposed the delay (https://www.cencenelec.eu/news-events/news/2025/newsletter/ots-67-etuc/, not fetched).
  - IBF (posted 2026-03-19) judged adoption "rather unlikely" and noted an Expert Group meeting on 27 April 2026 (https://www.ibf-solutions.com/en/news-and-knowledge/technical-papers-and-news-on-ce-marking/postponement-of-mr-requirements-for-cybersecurity-and-ai).
  - **Outcome after April 2026: UNVERIFIED.** A Commission document C(2026)7861 surfaced in search but could not be retrieved, and its relevance is unknown. The AI omnibus (Regulation (EU) 2026/1744) affects AI and machinery overlap. Whether it changed 1.1.9 or 1.2.1 is UNVERIFIED.
  - **Founder action:** confirm the current status before using the 20 January 2027 date in any outreach.

### 2c. Standards

- **ISO 10218-1:2025** (Robotics, Safety requirements, Part 1: Industrial robots), 3rd edition, published February 2025 (https://www.iso.org/standard/73933.html). The foreword lists "adding requirements for cybersecurity to the extent that it applies to industrial robot safety". The table of contents has **5.1.16 Cybersecurity** and **7.5.11 Cybersecurity** in the instruction handbook (preview at https://webstore.ansi.org/preview-pages/ISO/preview_ISO+10218-1-2025.pdf; also https://blog.ansi.org/iso-10218-1-2025-robots-and-robotic-devices-safety/). The requirement text of 5.1.16 was not read (UNVERIFIED). ISO 10218-2:2025 was not checked.
- **IEC 62443-4-2** component requirements include CR 3.4 "Software and information integrity" (RE 1 "Authenticity of software and information"), EDR/NDR 3.10 "Support for updates" (RE 1 "Update authenticity and integrity") and EDR/NDR 3.14 "Integrity of the boot process". **Source is secondary** (Civil Infrastructure Platform docs, https://2025-cip.readthedocs.io/en/latest/security/iec62443-4-2-FR-3.html). The standard itself is paywalled and was not read. A draft amendment EN IEC 62443-4-2:2019/prAA:2026 exists (https://standardsdevelopment.elot.gr/drafts/14338, not fetched), possibly for CRA harmonisation (UNVERIFIED).

### 2d. United States (procurement, not cybersecurity rules)

- **H.R. 8189, "American Security Robotics Act of 2026"**, introduced 2 April 2026 (Rep. Stefanik) (https://www.govinfo.gov/content/pkg/BILLS-119hr8189ih/html/BILLS-119hr8189ih.htm). It would bar executive agencies from procuring or operating unmanned ground vehicle systems from a "covered foreign entity". It is a bill, not law, and its status is UNVERIFIED. It imposes no firmware or signing requirements. Its relevance is that *provenance of robots* is becoming a procurement question.

---

## 3. Evidence of pain vs KAV's hypothesis

### 3a. Public evidence (established, with sources)

| # | Evidence | What it shows | What it does **not** show |
|---|---|---|---|
| E1 | ABB industrial robot research (Maggi, Quarta, Pogliani, Polino, Zanchettin, Zanero; Black Hat USA 2017): "The boot image that the flex pendant downloads from the main computer is not signed". Also "lack of code signing in the flex pendant firmware", and controller integrity gaps where modifications are "accepted and executed blindly". The authors recommend "code-signing mechanisms with strong authentication" and that "a customer must be able to sign code for his own robot". https://www.blackhat.com/docs/us-17/thursday/us-17-Quarta-Breaking-The-Laws-Of-Robotics-Attacking-Industrial-Robots-wp.pdf | Unsigned robot software (C2/C3) was a documented, exploited weakness in a major industrial robot. The researchers also asked for customer-side signing, which is close to KAV's cross-organization angle. | That this still holds in 2026, or for other vendors. The paper is about 9 years old. |
| E2 | CVE-2025-2894, Unitree Go1: "contains an undocumented backdoor that can enable the manufacturer, and anyone in possession of the correct API key," full remote control via CloudSail. Published 27 March 2025. https://takeonme.org/cves/cve-2025-2894 (NVD page did not render) | Customers cannot independently know what their robot's software does or who can reach it. This is a trust-in-vendor problem across organizational boundaries. | That release signing would have prevented it. A vendor-signed backdoor is still vendor-signed (C3 ≠ C8). |
| E3 | UniPwn (disclosed 20 Sept 2025, Makris and Finisterre): hardcoded BLE keys, root command injection, and wormable spread across Unitree Go2, B2, G1 and H1. The researchers note an attacker could implant a trojan that "blocks firmware updates". https://spectrum.ieee.org/unitree-robot-exploit and arXiv:2509.14139 ("Cybersecurity AI: Humanoid Robots as Attack Vectors", Mayoral-Vilches, Makris, Finisterre) https://arxiv.org/abs/2509.14139 | Fleet-scale compromise of robots is demonstrated. Update-path integrity matters. | It is a key-management and command-injection flaw, not a release-signing failure. |
| E4 | Unitree G1 EDU root RCE chains CVE-2026-76639 and CVE-2026-76640 (disclosed 27 Aug 2026). "An exact fixed firmware release has not been verified in any accessible Unitree guidance." https://thehackernews.com/search/label/Humanoid | **This is the closest public evidence of KAV's specific claim:** a third party could not determine which firmware release contains the fix. | It is one vendor, consumer and research-grade, and outside the EU-industrial core. |
| E5 | arXiv:2603.08665 ("Cybersecurity AI: Hacking Consumer Robots in the AI Era", March 2026) mentions "OTA firmware exploitation" in a consumer robot case study. https://arxiv.org/abs/2603.08665 | OTA paths in robots are an attack surface. | The details of signing failures were not in the abstract. |
| E6 | Regulatory: Machinery Regulation EHSR 1.1.9 and 1.2.1(f) (software-version tracing log kept 5 years, intervention evidence) apply 20 Jan 2027. CRA Annex I and Art. 14 cover secure update distribution, integrity, SBOM, and reporting since 11 Sept 2026. See §2. | **Regulators now require** robot makers selling in the EU to produce evidence about software versions, interventions and update integrity. This is real pressure. | That makers find it hard, or would pay KAV for it. |
| E7 | Industry pushback: associations asked to postpone the cyber EHSRs, citing standards not ready and a "shortage of cybersecurity experts" (CECE). https://www.cecimo.eu/wp-content/uploads/2026/01/Joint-industry-Position-on-cybersecurity-provisions-in-the-Machinery-Regulation-1.pdf ; https://www.cece.eu/news/cece-meets-dg-grow-to-discuss-postponement-of-cyber-requirements-in-the-machinery-regulation | **This is the strongest signal of felt pain**: machinery makers say publicly they are not ready to meet 1.1.9 and 1.2.1. | It concerns construction, machine-tool and agricultural equipment associations, not robot makers specifically. It is also pain about *compliance readiness*, which a KAV assessment could address but which incumbents (TÜV-type notified bodies, Cybellum, Finite State) also target. |
| E8 | Vendors already market CRA evidence for devices: Mender ("Fully EU CRA compliant"), Cybellum ("CRA"), Finite State ("managed CRA reporting"). URLs in §1. | A market exists for CRA evidence tooling and services (inferred from vendor positioning). | That *robot* makers buy it, or at what price. |

### 3b. KAV hypothesis (unvalidated, no public evidence found)

- **H-pain-1:** Robot makers' *release-approval evidence* (who approved which build, against which tests) is scattered across CI, tickets and documents. **No public source found.** This would need interviews.
- **H-pain-2:** Robot makers cannot easily prove *to customers* which signed release is deployed on a given robot. There is partial indirect support in E4 (a third party could not verify which firmware contains a fix). No direct evidence from robot makers or their customers was found.
- **H-pain-3:** Customers (integrators, operators, insurers) ask for such proof in procurement. **No public procurement requirement found** (one not specific to signed releases is H.R. 8189). **UNVERIFIED.**
- **H-pain-4:** Existing OTA platforms (Foundries.io, Mender) do not already solve H-pain-2 for their robot customers. **UNVERIFIED.** This is the most dangerous untested assumption, because those platforms already have signing plus fleet state.

---

## 4. Implications for the pilot offer and pricing (all hypotheses, gate G6)

These are hypotheses for Agent 16 and the founder, not recommendations of fact.

1. **Anchor on Machinery Regulation EHSR 1.1.9 and 1.2.1(f) for EU-market robot makers** (hypothesis). Frame the pilot as a gap assessment of the evidence makers will need from 20 Jan 2027: which safety software is identified, how uploads are traced and kept for 5 years, how corruption is detected, and how update integrity is shown under CRA Annex I Part II (7). Pre-condition: confirm the postponement status (§2b). Caveat: KAV must not imply the assessment is a conformity assessment, certification or legal opinion (charter §10).
2. **Position as a layer over existing tools, not a replacement** (hypothesis). Assess and produce evidence whether the client uses Foundries.io, Mender, RAUC, Sigstore or home-grown tooling. RobotTrust is an open-source *verifier* the client's customers or auditors can run, not an OTA system. A head-on fight with Foundries.io or Mender on signing is unwinnable (prediction).
3. **Differentiate from Alias Robotics and CRA platforms on narrowness** (hypothesis). Offer a fixed-scope, release-evidence-only assessment with a reproducible artifact, against broad pentests and full product-security platforms.
4. **Pricing hypothesis.** There are no robot-assessment price points from a source. The only retrieved public anchors are for *tools*, not services: Mender at $34 to $291 per month on listed tiers, and Foundries.io at $500 to $15,000 per month. A pilot assessment priced well below a robot maker's annual OTA platform spend may be an easy sign-off. **Hypothesis: a low four-figure USD/EUR fixed-fee pilot.** This has no evidence behind it and is for the founder and Agent 16 to test in discovery, not to quote (G6).
5. **Readiness risk (observed):** `projects/robottrust/README.md` says RobotTrust is "not yet implemented in this repository". The offer must not promise tooling that does not yet exist in KAV's repository.
6. **Target segments ranked by evidence strength** (hypothesis):
   - (a) EU-market industrial or mobile robot makers subject to the Machinery Regulation and CRA (E6, E7).
   - (b) Robot makers selling to US federal or security-sensitive buyers (provenance concerns, H.R. 8189).
   - (c) Consumer and research robot makers (E2 to E4 show the pain, but the willingness to pay is doubtful).

---

## Claims and evidence

| # | Claim | Label | Evidence / source |
|---|---|---|---|
| 1 | CRA applies from 11 Dec 2027. Art. 14 from 11 Sep 2026. Chapter IV from 11 Jun 2026. | established | Art. 71(2), https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32024R2847 |
| 2 | CRA Annex I requires security updates, integrity protection, SBOM, secure update distribution, and free, prompt security updates. Art. 13(8) sets a support period of at least 5 years. | established | Same, Annex I Parts I–II, Art. 13(8) |
| 3 | The Machinery Regulation is not in the CRA Art. 2(2) exclusion list, so robots plausibly fall under both. | established (list) / assumption (applicability to a given robot) | Same, Art. 2(2) |
| 4 | Machinery Regulation applies from 20 Jan 2027 (corrected from 14 Jan by corrigendum). | established | Corrigendum (EUR-Lex ELI; copy at ibf-solutions PDF); EU-OSHA page |
| 5 | EHSR 1.1.9 requires protection of critical software against corruption and evidence of interventions. EHSR 1.2.1(f) requires a tracing log of uploaded safety-software versions for 5 years. | established (quoted excerpts; full text should be re-read) | https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32023R1230 |
| 6 | Industry sought postponement of 1.1.9 and 1.2.1 to 11 Dec 2027. The outcome is unknown. | established (request) / UNVERIFIED (outcome) | CECIMO PDF, CECE news, IBF note |
| 7 | ISO 10218-1:2025 (Feb 2025) adds cybersecurity requirements as far as they affect robot safety (clauses 5.1.16, 7.5.11). | established (existence) / UNVERIFIED (content) | iso.org/standard/73933, ANSI preview |
| 8 | IEC 62443-4-2 includes update authenticity and integrity, software integrity and boot integrity requirements. | established via secondary source | CIP readthedocs page |
| 9 | Sigstore, in-toto, TUF, RAUC and Uptane already implement signing and verification of software artifacts and updates. | established | Project sites in §1 |
| 10 | Foundries.io offers TUF-compliant OTA and secure boot, and has robotics customers (FORT Robotics, Tailos, idealworks). | established (vendor claims) | https://foundries.io/ |
| 11 | Foundries.io is the closest commercial competitor to RobotTrust. Alias Robotics is the closest competitor to the pilot offer. | hypothesis (analyst judgement) | §1 analysis |
| 12 | Formant and InOrbit are operating. Neither homepage mentions OTA or release security. | established | formant.ai, inorbit.ai |
| 13 | Freedom Robotics is operating. | UNVERIFIED | Site not retrievable |
| 14 | Unsigned flex-pendant boot image and firmware in ABB robot research (2017). | established | Black Hat 2017 white paper |
| 15 | Unitree Go1 backdoor (CVE-2025-2894). UniPwn wormable BLE exploit. G1 RCE CVEs with no verifiable fixed firmware release. | established | takeonme.org; IEEE Spectrum; arXiv 2509.14139; The Hacker News |
| 16 | Robot makers' release-approval evidence is scattered. | **hypothesis (unvalidated)** | none found |
| 17 | Robot makers cannot easily prove to customers which signed release is deployed. | **hypothesis**, weak indirect support from E4 | §3 |
| 18 | Customers require such proof in procurement. | **UNVERIFIED** | none found |
| 19 | Low four-figure fixed-fee pilot price. | **hypothesis** (no evidence) | §4 |
| 20 | RobotTrust is not yet implemented in this repository. | observed | projects/robottrust/README.md |
| 21 | Market size | not stated | No sourced figure with method found |

## Open questions for the founder

1. **Postponement status:** has the Commission or EU legislator moved EHSR 1.1.9 and 1.2.1 off 20 Jan 2027 (for example, via C(2026)7861 or an omnibus)? This decides whether the regulatory pitch is "7 weeks away" or "December 2027".
2. Do you have direct access to anyone using Foundries.io or Mender on robots? H-pain-4 (that they do *not* already give customer-verifiable proof of the deployed release) is the assumption most likely to kill the offer.
3. Which segment first: EU-market industrial or AMR makers (strongest regulatory evidence), or US makers selling to security-sensitive buyers?
4. Should RobotTrust adopt in-toto or Sigstore formats instead of a bespoke manifest, so it is clearly "evidence packaging on established mechanisms" rather than a competing signer?
5. Is Alias Robotics a competitor or a potential partner (it does assessments; KAV could supply the release-evidence module)?
6. Can the prior RobotTrust work on your machine be imported before any pilot conversation, so the offer matches what exists?
