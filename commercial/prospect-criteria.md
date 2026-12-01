---
task: H4-prospect-criteria
agent: "15"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# Prospect qualification criteria — Robot Software Release Integrity Assessment

Offer being qualified for: one pilot that reviews one robot software release, builds an authenticated manifest, demonstrates independent verification, and delivers an evidence report. This is not certification, not runtime attestation, and not a safety claim (constitution rules 4–5).

Primary segment (founder decision): European civilian robot makers — warehouse, factory, AMR, industrial. Strong non-European candidates may be listed but are flagged `non-EU` in `prospects.csv`.

## Hard exclusions (row is not listed at all)

- Defence / military products as the primary business.
- Company shut down, insolvent with unresolved status, or brand discontinued without a successor entity (check 2025–2026 news before listing).
- Research-only hardware sold mainly to labs (no fielded fleet to update), unless the founder asks for it.
- No public page retrieved this session that shows the company is operating.

## Scored criteria (0–3 each, total 0–15)

### C1 — Ships field-updatable software
Does the company ship software (firmware, OS, navigation stack, AI models) that changes after the robot is delivered?

| Score | Evidence required |
|---|---|
| 0 | No evidence of post-delivery software changes. |
| 1 | Product is software-defined (own OS, navigation stack, AI model) but no public evidence of release cadence. |
| 2 | Public statements of continuous improvement, model updates, or a software platform that evolves after deployment. |
| 3 | Public versioned release notes, patch releases, or security advisories for deployed robots. |

### C2 — Fleet / OTA update mechanism
Are updates delivered to many robots across customer sites (remote push, fleet manager, cloud platform)?

| Score | Evidence required |
|---|---|
| 0 | Single machines; no fleet or remote connection evidence. |
| 1 | Connected robots or cloud platform mentioned, but no fleet-scale numbers. |
| 2 | Fleet-scale deployment stated (hundreds+ units or multi-site), or remote 24/7 monitoring. |
| 3 | Explicit remote/automatic push of releases to fielded robots, or the company *is* a fleet-management/orchestration platform. |

### C3 — Sells into regulated or safety-conscious customers
Will the company's customers ask for release evidence?

| Score | Evidence required |
|---|---|
| 0 | Consumer or unspecified customers. |
| 1 | General logistics / retail / e-commerce. |
| 2 | Automotive, aerospace, manufacturing majors, or customers named with formal supplier requirements. |
| 3 | Critical infrastructure, energy, oil & gas, chemicals, utilities, healthcare, or explicit "regulated environments". |

Context (established, CMS legal update, 14 Sep 2026): under the EU Cyber Resilience Act, reporting of actively exploited vulnerabilities applies from 11 Sep 2026 and full obligations (Annex I, conformity assessment, SBOM, support period ≥5 years) from 11 Dec 2027 — https://cms.law/en/deu/legal-updates/cyber-resilience-act-new-obligations-for-robot-manufacturers . Any robot maker placing connected products on the EU market is exposed; this raises C3 relevance for EU sellers but is not scored separately (it applies to almost all rows).

### C4 — Evidence of security / compliance attention
Is someone already paying attention, so the pilot has an owner and vocabulary?

| Score | Evidence required |
|---|---|
| 0 | No public security signal found. |
| 1 | Generic security language, deployment options (air-gapped, on-prem), or data-sovereignty claims only. |
| 2 | Vulnerability disclosure policy, ISO 27001, or SOC 2 (organizational controls, not product). |
| 3 | Product security programme: IEC 62443 certification, PSIRT, published advisories/CVEs, or a named product-security role. |

Note: ISO 27001 / SOC 2 certify an organization's information-security management, not the integrity of a robot software release. A score of 2 means "security-literate buyer", not "problem solved".

### C5 — Company size where a pilot is buyable
Can a small, fixed-scope pilot from an unknown vendor plausibly be bought?

| Score | Evidence required |
|---|---|
| 0 | Very large group (tens of thousands of staff); procurement makes a small pilot implausible. |
| 1 | Subsidiary of a large group, listed company, or acquisition pending (decision rights unclear / frozen). |
| 2 | Well-funded late-stage company (≥$100M raised or unicorn) with its own engineering org. |
| 3 | Startup / scale-up / SME where a CTO or engineering lead can sign a small pilot. |

## Tiers

| Total | Tier | Meaning |
|---|---|---|
| 10–15 | A | Contact first (after founder approval, gate G2). |
| 7–9 | B | Qualified; research further before contact. |
| 4–6 | C | Watch; timing or fit is weak. |
| 0–3 | — | Not listed. |

Tie-break inside a tier: European segment fit first, then C5.

## Rules for the CSVs

- Every score must trace to a page in `source_urls` retrieved in the session that produced it. Absence of evidence scores 0 — it is not evidence of absence. Low C4 scores often mean "not found publicly".
- Unknown fields stay blank. No guessed HQ, size, emails or phone numbers.
- Contacts: name + role only from company pages, press releases, or conference pages. Press-release roles carry the release date.
