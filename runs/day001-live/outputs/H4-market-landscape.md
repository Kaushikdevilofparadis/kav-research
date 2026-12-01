---
task: H4-market-landscape
agent: "14"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H4: Market landscape (run output)

Full deliverable: `commercial/market/landscape.md`. All sources were retrieved on 2026-12-01 with WebSearch and WebFetch. EUR-Lex was reachable through WebFetch only (direct curl was blocked by the egress proxy).

## Summary

- **Strongest near-term regulatory driver.** The EU Machinery Regulation (EU) 2023/1230 applies from **20 January 2027**. The original text said 14 January; the date was corrected by corrigendum, and EU-OSHA confirms 20 January.
  - EHSR 1.1.9 requires critical software to be "adequately protected against accidental or intentional corruption" and requires evidence of interventions to be collected.
  - EHSR 1.2.1(f) requires a tracing log "of the versions of safety software uploaded" to be kept for five years.
  - Industry associations asked in January 2026 to postpone these provisions to 11 Dec 2027. The outcome after April 2026 is **UNVERIFIED**.
- **Second driver.** The EU Cyber Resilience Act (EU) 2024/2847.
  - Art. 14 reporting has applied since 11 Sep 2026. Full application starts 11 Dec 2027.
  - Annex I requires secure update distribution, integrity protection and an SBOM. Art. 13(8) sets a support period of at least 5 years.
  - Machinery is not in the CRA's Art. 2(2) exclusion list.
- **Closest competitor to RobotTrust (tool).** Foundries.io. It offers TUF-compliant OTA and secure boot, and lists robotics customers (FORT Robotics, Tailos, idealworks). Mender is a close second (signed artifacts, claims CRA compliance).
- **Mechanism overlap.** Sigstore, in-toto, TUF, RAUC and Uptane already do what RobotTrust v0.1 does.
- **Closest competitor to the pilot (service).** Alias Robotics (robot security assessments and certification). CRA-evidence platforms (Cybellum, Finite State) compete for the same compliance budget.
- **Evidence of pain.**
  - Real: unsigned robot firmware (ABB research, 2017); Unitree backdoor, wormable and RCE CVEs (2025–26), including one case where no fixed firmware release could be verified; and machinery associations saying publicly they are not ready for the cyber EHSRs.
  - Not found: any public evidence that release-approval evidence is scattered, or that customers demand proof of the deployed release. Those remain hypotheses.
- **Readiness risk (observed).** `projects/robottrust/README.md` states RobotTrust is not yet implemented in this repository.

## Claims and evidence

| # | Claim | Label | Source |
|---|---|---|---|
| 1 | Machinery Regulation applies from 20 Jan 2027 | established | https://www.ibf-solutions.com/fileadmin/Dateidownloads/corrigendum-l169-35-english.pdf (copy of the EUR-Lex corrigendum); https://osha.europa.eu/mt/legislation/directive/regulation-20231230eu-machinery |
| 2 | EHSR 1.1.9 requires protection against corruption and intervention evidence. EHSR 1.2.1(f) requires a 5-year log of uploaded safety-software versions. | established (excerpts) | https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32023R1230 |
| 3 | Postponement of 1.1.9 and 1.2.1 was requested. The outcome is unknown. | established / UNVERIFIED | https://www.cecimo.eu/wp-content/uploads/2026/01/Joint-industry-Position-on-cybersecurity-provisions-in-the-Machinery-Regulation-1.pdf ; https://www.ibf-solutions.com/en/news-and-knowledge/technical-papers-and-news-on-ce-marking/postponement-of-mr-requirements-for-cybersecurity-and-ai |
| 4 | CRA dates: 11 Sep 2026 (Art. 14), 11 Dec 2027 (general) | established | Art. 71(2), https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32024R2847 ; https://digital-strategy.ec.europa.eu/en/policies/cyber-resilience-act |
| 5 | CRA Annex I includes update security, integrity, SBOM and secure update distribution | established | Same EUR-Lex text |
| 6 | ISO 10218-1:2025 adds cybersecurity clauses 5.1.16 and 7.5.11 | established (existence) / UNVERIFIED (content) | https://www.iso.org/standard/73933.html ; https://webstore.ansi.org/preview-pages/ISO/preview_ISO+10218-1-2025.pdf |
| 7 | IEC 62443-4-2 includes update authenticity and integrity requirements | established (secondary source) | https://2025-cip.readthedocs.io/en/latest/security/iec62443-4-2-FR-3.html |
| 8 | Foundries.io: TUF OTA, secure boot, robotics customers | established (vendor claims) | https://foundries.io/ |
| 9 | Foundries.io is the closest tool competitor. Alias Robotics is the closest service competitor. | hypothesis | landscape.md §1 |
| 10 | Unsigned ABB flex-pendant boot image (2017) | established | https://www.blackhat.com/docs/us-17/thursday/us-17-Quarta-Breaking-The-Laws-Of-Robotics-Attacking-Industrial-Robots-wp.pdf |
| 11 | Unitree incidents; fixed firmware release not verifiable | established | https://takeonme.org/cves/cve-2025-2894 ; https://spectrum.ieee.org/unitree-robot-exploit ; https://thehackernews.com/search/label/Humanoid |
| 12 | Release-approval evidence is scattered; customers can't get proof of the deployed release | **hypothesis (unvalidated)** | none found |
| 13 | Freedom Robotics is still operating | UNVERIFIED | site not retrievable |
| 14 | Pilot price of a low four-figure fixed fee | hypothesis (no evidence; G6) | landscape.md §4 |
| 15 | RobotTrust is not yet implemented in this repository | observed | projects/robottrust/README.md |
| 16 | Market size | not stated | no sourced figure with method found |

## Open questions for the founder

1. Have the Machinery Regulation cyber EHSRs been postponed since April 2026? Check before any outreach cites 20 Jan 2027.
2. Do Foundries.io or Mender already give robot makers' *customers* verifiable proof of the deployed release? If yes, the core hypothesis weakens sharply.
3. Which first segment: EU-market industrial or AMR makers, or US makers selling to security-sensitive buyers?
4. Should RobotTrust build on in-toto or Sigstore formats rather than a bespoke manifest?
5. Is Alias Robotics a competitor or a partner?
6. When will prior RobotTrust work be imported, so the offer matches what exists?
