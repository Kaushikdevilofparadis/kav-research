---
task: H4-prospect-criteria
agent: "15"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H4 — Prospect criteria, prospect list, contacts

## Deliverables

| Path | Content |
|---|---|
| `commercial/prospect-criteria.md` | Exclusions, 5 criteria scored 0–3 (max 15), tiers A ≥10 / B 7–9 / C 4–6 |
| `commercial/prospects.csv` | 20 companies: Tier A 6, Tier B 12, Tier C 2. 15 European, 5 flagged non-EU or relocated HQ (Avidbots, Brain Corp, InOrbit, Locus, RobCo) |
| `commercial/contacts.csv` | 17 named people across 12 companies. Target was up to 30; no padding |

All pages were retrieved on 2026-12-01 with WebSearch/WebFetch in this session. No one was contacted. No emails or phone numbers were collected or guessed. LinkedIn was not used. Nothing was committed.

## Top 5 by score

1. **Korial (formerly Energy Robotics), Germany — 12.** Its fleet-orchestration software runs mixed robot/drone fleets at Shell, BP, BASF and E.ON. A named co-founder owns software qualification and Robot DevOps, and the company is Series A size.
2. **ANYbotics, Switzerland — 12.** It sells inspection robots into energy and critical infrastructure, got ISO 27001 in Feb 2026, and has a named in-house cybersecurity engineer.
3. **Avidbots, Canada (non-EU) — 12.** It has the clearest public evidence of versioned robot releases "automatically pushed" to deployed fleets, and holds ISO 27001.
4. **Mobile Industrial Robots (MiR) — 11.** It ships patch releases and security advisories, and Teradyne holds IEC 62443-4-1 ML3. As a Teradyne subsidiary it is harder to buy from.
5. **Universal Robots — 11.** It has a PSIRT, publishes CVEs, and lists "software update mechanisms, signing and verification" in its vulnerability scope. Same parent-company drag as MiR. (Brain Corp follows at 10.)

## Excluded after checking

- **Kivnon (Spain):** filed for bankruptcy in Nov 2024 and its future was "undetermined". Current status is unverified.
- **ek robotics:** the brand was folded into NEURA Mobile Robots (2026-10-05). It is captured in the NEURA row.
- **Magazino:** operating as a Jungheinrich company. No update or security evidence was found, so it scored below 4.
- **PAL Robotics, Franka Robotics:** research-weighted products. FR3 does get over-the-air updates, but the arm is mainly sold to labs.
- **NODE Robotics:** the press page was gated and nothing was retrieved.

## Limitations

- **Missing evidence scores 0.** C4 (security) is 0 for 8 companies. That means "no public signal found", not "no security programme".
- **Most update mechanisms are not public.** Only Avidbots, MiR/UR and Franka publicly describe how releases reach robots. Most C1/C2 scores rest on indirect evidence (fleet platforms, RaaS, "continuous improvement").
- **hq_country is blank where no retrieved page stated it** (MiR, UR, KUKA, SYNAOS, Nomagic, InOrbit, Locus), even where it is commonly known. Website is blank for SYNAOS, RobCo, Sereact and NEURA, because their own sites were not retrieved.
- **Most snippets came through WebFetch summaries.** Quotes are close paraphrases from a summarizing model, not raw page text. Spot-check before using any quote externally.
- **The rebrand date is unknown.** Korial's rebrand from Energy Robotics is shown by a page footer and URL slug only.
- **Contacts are thin for European core targets.** There is no named CTO or security lead for Exotec, AutoStore, BlueBotics, Robotnik, SYNAOS or MiR (MiR's org page lists no CTO). CEOs were seen but excluded because they are not target roles.
- **Some roles come from press releases or undated articles** and may be outdated: Hannes Wyss (2026-02), Hervé Lautier (2024-10), Ed Volcic (undated).
- **Scores are one researcher's reading.** They have not been reviewed by Agent 16.

## Claims and evidence

| Claim | Label | Evidence |
|---|---|---|
| Teradyne Robotics (UR + MiR) certified IEC 62443-4-1 ML3, published 2026-09-29 | established | universal-robots.com/blog/teradyne-robotics-achieves-iec-62443-4-1-ml3-certification/ |
| MiR ships security fixes in regular releases and issues patch releases and advisories | established | mobile-industrial-robots.com/product-security-program |
| UR PSIRT scope includes update signing/verification | established | universal-robots.com/product-security/ |
| ANYbotics ISO 27001, 2026-02-06 | established | anybotics.com/news/anybotics-achieves-iso-27001-certification/ |
| Avidbots releases are "automatically pushed" to Neo robots (2022 post) | established | avidbots.com/resources/blog/announcing-robot-software-release-4-0/ |
| Brain Corp SOC 2 Type II; 40,000+ robots | established (company claim) | roboticstomorrow.com/content.php?post=26430 |
| Exotec ISO 27001:2022 (2024) and SOC 2 Type 2 (2025) | established (company claim) | exotec.com news + insights pages |
| KUKA IEC 62443-4-2 SL2 for iiQKA.OS2 / KR C5-2 | established (date unknown) | mmh.com KUKA article |
| Rockwell signed an agreement to acquire AGILOX on 2026-11-19 | established | newshub.medianet.com.au release |
| ek robotics brand folded into NEURA Mobile Robots | established | logistik-heute.de, 2026-10-05 |
| Energy Robotics rebranded to Korial | observed (footer/slug), date UNVERIFIED | korial.com/company/about-us |
| CRA vulnerability reporting applies from 11 Sep 2026; full obligations from 11 Dec 2027 | established (secondary legal source) | cms.law CRA article, 2026-09-14 |
| Companies with mature product-security programmes (MiR, UR, KUKA) may see less need for an external pilot | hypothesis | none; test in discovery |
| Software suppliers to other OEMs (Brain Corp, BlueBotics, Sereact, Korial) feel cross-organization release-trust pain most sharply | hypothesis | consistent with the KAV thesis; unvalidated |
| Tier scores | assumption | rubric in `commercial/prospect-criteria.md`; not reviewed |

## Open questions for the founder

1. **Should Tier A include non-EU companies?** Avidbots and Brain Corp score high but sit outside the European segment. Keep them in Tier A, or move them to a parallel list?
2. **Should robotics software suppliers to OEMs count as the primary segment?** Korial, Brain Corp, BlueBotics, Sereact and SYNAOS fit the "across organizational boundaries" thesis more directly than robot makers with mature in-house PSIRTs. Should they be primary, or remain mixed in?
3. **Is a Teradyne/KUKA-sized company in scope at all for a first pilot?** If not, MiR, UR, KUKA and AutoStore should become "reference / learn-from" rather than prospects.
4. **Should Alias Robotics be researched?** It is a Spanish robot-cybersecurity company that appeared in search results (EIC page) but was not retrieved. It is a likely competitor or partner, and this list does not cover competitors.
5. **Is the CRA timeline the outreach angle?** Reporting obligations began in Sep 2026 and full obligations start in Dec 2027. Should outreach lead with that timeline? This is a gate G2/G4 decision.
6. **May I use conference speaker pages?** Next pass could use pages such as LogiMAT, Automatica, ROSCon and Automate to fill CTO/security contacts for Exotec, AutoStore, BlueBotics and MiR.
