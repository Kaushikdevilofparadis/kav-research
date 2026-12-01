---
task: H4-pilot-offer
agent: "16"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H4-pilot-offer: run summary (Agent 16, Commercial Strategist)

Founder approval G6 was granted for a **draft only** (`runs/day001-live/approvals.json`, 2026-12-01T16:16:20Z): "price remains unvalidated hypothesis". **Nothing was sent.** All outreach is held behind G2. Nothing was committed to git.

## Files written

| Path | What it is |
|---|---|
| `commercial/offer.md` | Reconciles the founder's and the Genesis Protocol's framings into one offer, the **"Robot Release Evidence Diagnostic"**. Covers scope (one model, one release), deliverables D1–D5, gap-analysis rows quoting Annex III §1.1.9 and §1.2.1, exclusions, EV-001 constraints, timeline, customer inputs, a two-arm price test (UNVALIDATED), positioning against Foundries.io, Alias Robotics and in-house TUF/Sigstore, and a "What KAV must not claim" box. |
| `commercial/discovery-questions.md` | 10 interview questions, each with yes / no / not-now readings, plus kill criteria K1–K6 and a continue signal, pre-registered before any interview. |
| `commercial/outreach/outreach-01.md` … `outreach-10.md` | 10 personalised drafts, each marked "DRAFT. NOT SENT. Requires founder approval (G2)". 04–08 are the five discovery-interview requests (MiR, UR, Brain Corp, Exotec, InOrbit). 01–03, 09 and 10 are offer-aware discovery conversations (Korial, ANYbotics, Avidbots, Dexory, Nomagic). Each asks for 20 minutes, discloses that RobotTrust is a research prototype, and cites one fact re-checked on 2026-12-02 with its source URL. |
| `commercial/pilot-proposal-template.md` | A one-page paid-pilot proposal with `{{slots}}`. |

## Key decisions and why

1. **Name: "Diagnostic", not "Assessment" or "Integrity".** "Conformity assessment" is the legal procedure under both the Machinery Regulation and the CRA. "Integrity" would imply runtime integrity (C5), which RobotTrust does not cover. Founder decision pending (the registry still uses the Genesis name).
2. **Price test: USD 1,500 (arm A) vs USD 3,500 (arm B).** Arms are alternated, and a price is shown only after a discovery call confirms pain. Decision rules are in offer §10. Both figures are hypotheses with no market evidence.
3. **The pilot is built to stay consistent with EV-001.** Every demo uses `--strict --release-id`. The trust root holds one customer-generated key. The RFC test key is never used. KAV never handles private keys. "Open-source" is not to be claimed until a licence is approved and the code published.
4. **Regulatory date is hedged everywhere.** Approved wording: "on the currently published text, scheduled to apply from 20 January 2027". Each outreach draft carries a pre-send re-check.
5. **Positioning is honest about the alternatives.** Foundries.io is better if you need an OTA platform. Alias is better for broad assessments or pentests. TUF/Sigstore is recommended for production. The diagnostic's case is narrowness, vendor neutrality and speed, and all of that is hypothesis.

## Findings during the task

- **Stale upstream claim (observed).** `commercial/market/landscape.md` §4.5 and `research/agenda.md` §0.1 say RobotTrust is "not yet implemented". As of 2026-12-02 the library and CLI exist in `projects/robottrust/src/` (EV-001: 371 passed, 1 skipped, 15 xfailed), but they are **untracked in git** (`git status`), and the licence is **unselected** (`pyproject.toml`).
- **EV1-04 is still open (observed).** `cli.py` still defaults to non-strict mode (`--strict` is `store_true`).
- **Primary regulatory text retrieved.** Annex III §1.1.9 and §1.2.1(a)/(f) were quoted from EUR-Lex on 2026-12-02. This upgrades landscape claim 5 from "partially verified" for those clauses. §1.1.9 explicitly covers "modification of the software … or its configuration", which supports research line A.
- **Postponement status.** Two secondary sources (aopl.tech, updated 30 Oct 2026; ecorpit.com, 1 Nov 2026) say no postponement had been adopted. IBF, last amended 2026-03-19, judged one "rather unlikely". **No primary confirmation was retrieved (UNVERIFIED).**
- **All 10 outreach facts were re-fetched on 2026-12-02 and matched.** Exception: the Korial CTO's bio does *not* mention qualification. The COO, Alberto Romay, was chosen because his bio does.
- **Tenth prospect selection.** Nomagic and SYNAOS tied at 8 with C5 = 3. Nomagic was chosen because it has a named contact and a re-checkable source.

## Claims and evidence

| # | Claim | Label | Evidence / source |
|---|---|---|---|
| 1 | Annex III §1.1.9 / §1.2.1(a)(f) wording | established | EUR-Lex CELEX:32023R1230 HTML, retrieved 2026-12-02 |
| 2 | Application date 20 Jan 2027 | established | Corrigendum and EU-OSHA via landscape §2b |
| 3 | No postponement adopted as of late Oct 2026 | secondary only / UNVERIFIED | https://aopl.tech/blog/eu-machinery-regulation-20231230-what-changes-for-robot-cells-on-20-january-2027 ; https://ecorpit.com/eu-machinery-regulation-cybersecurity-ai-2027/ ; https://www.ibf-solutions.com/en/news-and-knowledge/technical-papers-and-news-on-ce-marking/postponement-of-mr-requirements-for-cybersecurity-and-ai |
| 4 | RobotTrust v0.1 exists, uncommitted, unlicensed; CLI non-strict by default | observed | `projects/robottrust/README.md`, `pyproject.toml`, `src/robottrust/cli.py:301`, `git status` |
| 5 | EV-001 verdict accept-with-changes; EV1-04 is high | observed | `evaluations/EV-001-security-robottrust-v0.1.md` |
| 6 | Korial COO bio: qualification and Robot DevOps; footer "Korial (Energy Robotics GmbH)" | established | https://www.korial.com/company/our-team (2026-12-02) |
| 7 | ANYbotics ISO/IEC 27001, 6 Feb 2026, first attempt, zero non-conformities; Hannes Wyss quoted | established | https://www.anybotics.com/news/anybotics-achieves-iso-27001-certification/ |
| 8 | Avidbots Release 4.0 (20 Jul 2022) "automatically pushed" | established | https://avidbots.com/resources/blog/announcing-robot-software-release-4-0/ |
| 9 | MiR: security updates are part of most releases; patch releases; advisories | established | https://mobile-industrial-robots.com/product-security-program |
| 10 | UR policy scope includes "software update mechanisms, signing and verification" | established | https://www.universal-robots.com/product-security/ |
| 11 | BrainOS updates page (15 Feb 2022) wording | established | https://www.braincorp.com/resources/brainos-software-updates-clean-51afd |
| 12 | Exotec ISO/IEC 27001:2022 (17 Oct 2024); Lautier quote | established | Exotec news URL in outreach-07 |
| 13 | OpenRobOps: Apache 2.0, ISO 21423 reference implementation, 15 Sep 2026 | established | https://www.therobotreport.com/inorbit-ai-releases-openrobops-iso-21423-reference-implementation/ |
| 14 | Dexory: remote monitoring 24/7, most issues resolved remotely | established | Dexory FAQ URL in outreach-09 |
| 15 | Nomagic VLA models "integrate automatically into the fleet" (26 Jun 2026) | established | Business Wire URL in outreach-10 |
| 16 | Buyers would pick this over Foundries, Alias or in-house in the stated cases | hypothesis | offer §11 |
| 17 | USD 1,500 / 3,500 price arms | hypothesis (UNVALIDATED) | offer §10 |
| 18 | 5 KAV days, 7–8 customer hours | prediction | offer §8 |
| 19 | Kill thresholds K1–K6 | assumption (pre-registered judgement) | discovery-questions.md |

## Open questions for the founder

1. Approve the name "Robot Release Evidence Diagnostic"? If yes, the registry and role prompt names need updating.
2. Approve the price arms (USD 1,500 / 3,500), the EUR equivalents and the payment terms (G6)?
3. Licence (ADR-0002, G5) or a pilot-only evaluation licence: which, before the first pilot?
4. Fix EV1-04 (strict by default) and EV1-08 (the spec example key) before any outreach goes out? Recommended.
5. Confirm the Machinery Regulation postponement status from a primary EU source before sending outreach 02, 04, 07, 09 or 10.
6. **Deduplicate against earlier outreach.** The founder's own notes record outreach sent 30 Nov – 1 Dec 2026 to warehouse and industrial robotics organisations, and those companies are not reconciled in a CRM. Check that none of these 10 companies was already contacted.
7. Confirm the current roles of Hannes Wyss (ANYbotics, role as of Feb 2026) and Hervé Lautier (Exotec, role as of Oct 2024). Choose verified channels; no email addresses are on file, and none were guessed.
8. Treat Teradyne as one account (outreach 04 and 05)? If so, send only one of them first.
9. The `commercial/market/landscape.md` §4.5 and `research/agenda.md` §0.1 "not yet implemented" lines are stale. Ask Agents 14 and 05 to update them.
