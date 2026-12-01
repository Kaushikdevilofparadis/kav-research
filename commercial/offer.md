---
task: H4-pilot-offer
agent: "16"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# Pilot offer: Robot Release Evidence Diagnostic

*Agent 16 (Commercial Strategist). DRAFT under founder approval G6 (draft only, recorded in `runs/day001-live/approvals.json`). Prices are UNVALIDATED hypotheses. Gate G2 still applies: nothing in this file may be sent, quoted or shown to a prospect until the founder approves it.*

---

## 0. The name: reconciling the two framings

| | Founder's earlier idea | Genesis Protocol / agent registry |
|---|---|---|
| Name | "Provenance Release Evidence Diagnostic" | "Robot Software Release Integrity Assessment" |
| Length | about 1 week, fixed scope | not fixed |
| Price hypothesis | $2,000–$4,000 | $1,000–$3,000 |
| Centre of gravity | evidence packet: approvals, reviewers, gaps, deployed version | technical: manifest, verification, report |

**Recommendation: "Robot Release Evidence Diagnostic".** It keeps the founder's word "Diagnostic" and the Genesis offer's robot-software scope and technical deliverables. Use "Provenance" only after the brand decision.

Why this name and not the alternative:
1. **"Assessment" clashes with regulation.** The Machinery Regulation and the CRA both use "conformity assessment" for a legal procedure. A buyer, or a lawyer reading the invoice later, could take "Release Integrity Assessment" to be part of that procedure. KAV must not invite that reading (role prompt: "must not describe the prototype as certification, compliance or a guarantee").
2. **"Integrity" claims too much.** Without qualification, buyers hear "the robot's software is intact", which suggests runtime integrity (charter C5). RobotTrust covers only C2/C3 for listed files, at the moment they are read (EV-001; RT-E001 Interpretation). "Evidence" describes what the customer actually receives.
3. **"Diagnostic" signals the right size.** It is small, fixed-scope and finds gaps. It is not an audit.

*Founder decision:* the agent registry and role prompt still use "Robot Software Release Integrity Assessment". If you keep that name, everything below still applies unchanged, including §7.

---

## 1. One-paragraph offer (internal wording, not outreach copy)

In about one week of KAV effort, KAV takes **one release of one robot model** and does four things. It assembles the evidence of who approved that release and against what. It builds and signs an authenticated release manifest, on infrastructure the customer controls. It shows that someone outside the release team can independently check the release files against that manifest. Finally, it writes a **gap analysis** comparing the customer's current release and deployment evidence with the software-integrity text of the EU Machinery Regulation, Annex III §1.1.9 and §1.2.1(f). The result shows what is already evidenced, what is missing, and who owns each gap. It is **not** a conformity assessment, certification, audit, penetration test, legal opinion or safety statement.

## 2. Who it is for (hypothesis)

The target is a robot maker or robot-software provider (criteria in `commercial/prospect-criteria.md`, Tier A/B) that meets all three conditions:
- it ships field-updatable software to deployed robots;
- it sells, or plans to sell, into the EU;
- it has a named engineering or security owner who can approve a small fixed-fee engagement.

It is **not** for companies that want a pentest, a CE-marking file or an OTA platform.

## 3. Scope

| In scope | Detail |
|---|---|
| One robot model | Chosen by the customer. |
| One release | Already built. Ideally the one currently deployed, or the next to deploy. Identified by the customer's own release ID. |
| One release-artifact tree | The files that make up the release as delivered to the robot: for example a colcon install space, a rootfs overlay, firmware images, model files or configuration files. If the release is a container image or a .deb/OTA bundle, the pilot covers the unpacked file tree. Native support for those formats is not offered (RobotTrust v0.1 verifies a directory: README §4). |
| One named reviewer at the customer | The person who owns release approval. |
| One "independent verifier" person | Someone outside the release team, chosen by the customer: QA, a customer-success engineer or, with consent, a person at one of the customer's own customers or integrators. |

## 4. Deliverables

| # | Deliverable | What it contains | What it is not |
|---|---|---|---|
| D1 | **Release evidence packet** (PDF + machine-readable JSON/CSV) | Release ID and version. Artifact inventory (path, size, SHA-256). Customer-declared "critical for compliance / needed to operate safely" flag per artifact. Approval record (who approved, when, against which test and review evidence, with links to the customer's own systems). Deployment-version evidence currently available (how the customer knows which release is on which robot). Open items, each with an owner. | It does not vouch that the approvals were adequate, or that the tests were sufficient. |
| D2 | **Authenticated release manifest** | A RobotTrust v0.1 manifest (spec `projects/robottrust/docs/manifest-spec.md`, draft v1) over the artifact tree, signed with an Ed25519 key that the customer generates on a machine it controls. KAV never receives or handles the private key. Delivered with: the trust-root file, the key ID, and the manifest's SHA-256. | It is not the customer's production signing scheme. It is not a substitute for TUF, Uptane or their OTA vendor's signing (§6). It must not be used as a production update gate before EV-001's conditions are met (§7). |
| D3 | **Independent verification demo** (live, about 45 min, recorded if the customer agrees) | The independent verifier receives the trust root out of band and runs `robottrust verify --strict --release-id <id>` on the release. Five scripted cases, run on a copy of the release: (1) authentic release → ACCEPT; (2) one byte changed in a listed file → REJECT `ARTIFACT_DIGEST_MISMATCH`; (3) listed file deleted → REJECT `ARTIFACT_MISSING`; (4) unlisted file added → REJECT, **only because `--strict` is on** (EV-001 EV1-04); (5) manifest edited without re-signing → REJECT `SIGNATURE_INVALID`. Verdicts are recorded in D1. | It is not remote attestation. It does not show what is *running* on any robot. It covers only what was read at verification time (EV1-07). |
| D4 | **Gap analysis against the Machinery Regulation software-integrity text** | A table that takes each requirement sentence from Annex III §1.1.9 and §1.2.1(a)/(f) (Regulation (EU) 2023/1230, quoted from EUR-Lex) and records three things: what evidence the customer has today, whether D1–D3 add anything, and the remaining gap and its owner. Optional appendix: the same treatment for CRA Annex I Part I (2)(f) and Part II (7). See §5 for the rows. | It is not a conformity assessment, a statement of compliance, or legal advice. Harmonised standards and Commission guidance are not assessed. The customer's notified body or counsel remains the authority. |
| D5 | **60-minute readout** | Walk through D1–D4 with the reviewer, and agree three next actions. | — |

## 5. Gap-analysis rows (D4 skeleton)

Requirement text is quoted from Annex III of Regulation (EU) 2023/1230 (EUR-Lex HTML, retrieved 2026-12-02). The "RobotTrust contributes" column states exactly what v0.1 can and cannot add.

| Row | Requirement (short quote) | RobotTrust v0.1 contributes | Typically assessed from customer evidence |
|---|---|---|---|
| G1 | §1.1.9: software and data critical for compliance "shall be identified as such" | Partly. The D1 inventory gives the customer one place to declare which artifacts are critical. The declaration is the customer's. | Whether a list exists and who maintains it. |
| G2 | §1.1.9: "adequately protected against accidental or intentional corruption" | Detection only. Modification of *listed* files is detected at verification time (RT-E001 tests 2–8b; strict mode for added files). Prevention, runtime protection and the hardware-component clauses are not covered. | Secure boot, read-only images, access control and OTA signing already in place. |
| G3 | §1.1.9: identify the software "necessary for it to operate safely" and "provide that information at all times in an easily accessible form" | No. RobotTrust does not run on the robot or report from it. | How the deployed version is reported today, and to whom. |
| G4 | §1.1.9: "collect evidence of a legitimate or illegitimate intervention in the software or a modification of the software … or its configuration" | No on-machine evidence collection. Configuration outside the release is not covered (research agenda line A). | Logging of updates, configuration changes and service access. |
| G5 | §1.2.1(a): withstand "reasonably foreseeable malicious attempts from third parties leading to a hazardous situation" | No (out of scope). The row is listed only so that the customer sees the boundary. | Recorded as "not assessed". |
| G6 | §1.2.1(f): "tracing log … of the versions of safety software uploaded" … "enabled for five years after such upload" | No log is provided. The D2 manifest hash and release ID are the kind of identifier such a log could record (hypothesis). | Whether such a log exists, where, and how long it is kept. |

**Date wording (must be hedged everywhere).** The application date is 20 January 2027 per the corrigendum (OJ L 169) and EU-OSHA (`commercial/market/landscape.md` §2b). Industry associations asked in January 2026 for §1.1.9 and §1.2.1 to be postponed to 11 December 2027. Two secondary sources retrieved on 2026-12-02 say that no postponement had been adopted as of late October 2026: aopl.tech ("As of 26 October 2026 no postponement has been adopted", page updated 30 Oct 2026) and ecorpit.com ("No postponement is in the law", 1 Nov 2026). **No primary EU source confirming the current status was retrieved (UNVERIFIED).** Approved wording: *"on the currently published text, scheduled to apply from 20 January 2027."* Never write "applies in 7 weeks" or "you must comply by".

## 6. Explicit exclusions

- **Not certification, compliance, conformity assessment, CE-marking support, audit or legal opinion.**
- **No safety claim.** An authentic release can still be unsafe (charter C8).
- **No runtime or remote attestation, secure boot or hardware root of trust** (C4/C5). Nothing is installed on robots.
- **No penetration testing.** No testing of the customer's or anyone else's systems (AGENTS.md §4).
- **No freshness or rollback protection.** An older authentic release verifies, and `--min-sequence` is only a floor (RT-E001 test 10; EV1-06).
- **No key management, rotation or revocation service** (EV1-09). KAV never holds customer private keys.
- **No production deployment of RobotTrust** while EV-001's conditions are open.
- **No coverage of containers, .deb or OTA bundle formats as such.** Only unpacked file trees.
- **No review of the adequacy of the customer's tests or approvals.** KAV records them; it does not judge their sufficiency.
- **More than one model or release** needs a new proposal.

## 7. What RobotTrust actually does today, and the EV-001 constraints the offer must respect

Observed as of 2026-12-02:
- A v0.1 library and CLI exist in `projects/robottrust/src/` (README status line; EV-001 ran 371 passed, 1 skipped, 15 xfailed). **They are not committed to git** (`git status`: `projects/robottrust/src/` untracked), and **no licence has been selected** (`pyproject.toml`: "LicenseRef-KAV-Unlicensed-Pending-ADR-0002"). `commercial/market/landscape.md` §4.5 says "not yet implemented"; that line is now stale.
- RT-E001: 12/12 scenarios matched prediction, on a simulated ROS 2-shaped fixture, not on real robot software. Agent 13 review pending.
- EV-001 verdict: **accept-with-changes**. The **high** finding is EV1-04: default (non-strict) mode accepts attacker-added files. `cli.py` still defaults to non-strict (observed: `--strict` is `store_true`).

Constraints this places on the pilot:
1. Every demo and every deliverable command uses `--strict` **and** `--release-id` (EV1-04, EV1-05).
2. The trust root contains **exactly one** key, generated for the pilot by the customer. The RFC 8032 test key from the spec example is never used (EV1-08).
3. D1 states in writing: "ACCEPT means the listed files, as read at verification time, match a manifest signed by a key in this trust root. It does not prove freshness, what is running, or safety."
4. Until a licence is approved (G5) and the code published (G1), the verifier is run **by KAV or under a pilot-only evaluation licence**. Do not say "open-source verifier" to a prospect yet.
5. The mechanism is described as an established technique (a single-role subset of TUF targets metadata, built on SHA-256 and Ed25519), not as a KAV invention (`research/agenda.md` §0.1, §5).

## 8. Timeline (hypothesis: about 5 KAV working days spread over at most 2 calendar weeks)

| Day | Activity | Customer time |
|---|---|---|
| 0 | 45-min scoping call. Confirm model, release, reviewer and verifier. Sign NDA and data-handling note. Signed proposal (`pilot-proposal-template.md`). | 1 h |
| 1 | Release walkthrough. Collect approval and test records, and deployment-version records. | 2 h |
| 2 | Build the artifact inventory, on a customer-controlled machine by default. Customer marks critical artifacts. Generate the manifest. | 1–2 h |
| 3 | Customer generates the pilot key and signs. Trust root goes out of band to the independent verifier. Run the verification demo (D3). | 1.5 h |
| 4 | KAV drafts the gap analysis (D4) and the packet (D1). | 0–0.5 h (questions) |
| 5 | Deliver D1–D4. 60-min readout (D5). | 1 h |

Total customer time is about 7–8 hours (assumption). KAV effort is about 5 days. Both are unmeasured until the first pilot runs.

## 9. What the customer provides

- A named owner with authority over releases, and 7–8 hours across their team.
- One built release. Either KAV works on a customer-controlled Linux machine with Python ≥3.10 (the default, so that release binaries never leave the customer), or the customer gives KAV a copy under NDA.
- Access to the approval, test and deployment records for that release (screenshare is fine; no system credentials).
- One person outside the release team to act as independent verifier.
- Written confirmation that the release is the customer's to share with KAV for this purpose.
- If the customer wants D4: confirmation of whether the robot is placed on the EU market.

## 10. Price hypothesis: a test, not a quote (UNVALIDATED)

> **UNVALIDATED. Do not quote in outreach. Founder approval (G6) is needed before either price is said to any prospect.**

| Test arm | Fixed fee | Rationale |
|---|---|---|
| **Price A** | **USD 1,500** (EUR equivalent set by the founder) | Inside the Genesis range ($1k–3k). Tests whether a fee low enough for an engineering lead to sign alone converts. |
| **Price B** | **USD 3,500** | Inside the founder's range ($2k–4k). Tests whether the regulatory framing supports a higher fee. |

Only reference points found (`commercial/market/landscape.md` §1b, vendor pages, not verified by KAV): Foundries.io Production tier "$2,500 / month"; Mender Professional "$291/month". These are **tools, not services**. No public price for a robot security assessment was found.

**Test protocol (hypothesis):**
1. Present a price only *after* a discovery call where Q2 or Q5 in `discovery-questions.md` is a "yes" (real pain is confirmed).
2. Alternate arms in the order prospects qualify (A, B, A, B, …). Record the arm in `commercial/` (a CRM sheet is still to be created).
3. Record one of five outcomes: *signed*, *negotiated (to what)*, *"too cheap to be credible"*, *rejected on price*, *rejected on value*.
4. Decision rules (judgement, not statistics; samples will be under 10):
   - Any *signed* at B → keep B for the next 3.
   - Two *rejected on price* at B and none at A → drop to A.
   - Rejections at both arms are *on value* → price is not the problem. Return to discovery and check the kill criteria.
5. Payment-terms hypothesis: 50% at signature, 50% on delivery of D1–D4. Founder decision.

## 11. Why a buyer would choose this over the alternatives

Honest positioning. Each line is a **hypothesis** until discovery confirms it.

| Alternative | When the alternative is the better choice | When this diagnostic is the better choice |
|---|---|---|
| **Foundries.io** (FoundriesFactory: TUF-compliant OTA, secure boot, robotics customers; Production tier listed at $2,500/month) | The customer needs an OTA and secure-boot platform and is willing to adopt the vendor's OS and pipeline. | The customer already has an update path (Foundries, Mender, RAUC or in-house), or will not re-platform, and needs to know in one week what release and deployment evidence it can show a customer or auditor. The diagnostic is vendor-neutral. **If the customer uses Foundries.io, D4 may conclude that Foundries already covers G2. We say so.** |
| **Alias Robotics** (robot security services: threat models, assessments, certification; RIS; tamper-evident BlackBox forensics) | The customer wants a broad robot security assessment, a pentest or a certification path. Alias has the depth and track record. | The customer wants a narrow, fixed-fee, release-evidence-only exercise with a reproducible verification artifact, cheaper and faster than a broad assessment (hypothesis; Alias prices UNVERIFIED). Possible partner rather than competitor (landscape open question 5). |
| **In-house with TUF / Sigstore / in-toto** | The customer has engineering time and knows what to cover. TUF/python-tuf, Sigstore and in-toto are more mature than RobotTrust v0.1, and **KAV recommends them for production.** | The customer has not yet mapped which artifacts are compliance-critical, which evidence is missing, or what to show a third party. One outside week costs less than the engineering weeks needed to find out (assumption, not measured). KAV's output tells the in-house team what to sign and log, using their chosen tool. |

What KAV does **not** have as an advantage: novel cryptography, a certified process, a track record, or references. The pilot is partly how KAV earns those.

## 12. What KAV must not claim

> **WHAT KAV MUST NOT CLAIM (outreach, proposals, calls, slides, website)**
>
> - ✗ "Compliant", "compliance", "certified", "certification", "conformity assessment", "CE-ready", "audit", "Machinery Regulation approved". ✓ "gap analysis against the published text".
> - ✗ "Secure", "verified robot", "trusted robot", "tamper-proof", "guarantees integrity". ✓ "detects modification of listed files at verification time".
> - ✗ "Attestation", "runtime integrity", "what is running on the robot". ✓ "verification of a release's files before use".
> - ✗ "Safe" in any form. An authentic release can still be unsafe.
> - ✗ "Prevents rollback", "proves freshness", "latest version". ✓ "rejects releases below a floor you supply".
> - ✗ "A new / novel / patented mechanism". ✓ "established techniques (SHA-256, Ed25519, a TUF-style manifest)".
> - ✗ "Open-source verifier" until the licence is approved (G5) and the code is published (G1).
> - ✗ "Production-ready", "used by [any company]", customer names, partnerships, case studies, testimonials. None exist.
> - ✗ "You must comply by 20 January 2027" or "applies in N weeks". ✓ "on the currently published text, scheduled to apply from 20 January 2027". Re-verify before every use.
> - ✗ Any price stated as a market rate or as validated.
> - ✗ "Independently reviewed". The only review so far is an internal agent review (EV-001, accept-with-changes, with one high finding open).

## 13. Expansion path (unchanged from founder plan, each step validated separately)

1 manual diagnostic → 2 repeatable service → 3 recurring release reviews → 4 software-assisted collection → … No step is assumed.

---

## Claims and evidence

| # | Claim | Label | Evidence / source |
|---|---|---|---|
| 1 | Annex III §1.1.9 and §1.2.1(a)/(f) wording as quoted in §5 | established | EUR-Lex HTML CELEX:32023R1230, retrieved 2026-12-02 (chars 200k–300k) |
| 2 | Machinery Regulation applies from 20 Jan 2027 (corrigendum) | established | `commercial/market/landscape.md` §2b (corrigendum, EU-OSHA) |
| 3 | No postponement adopted as of late Oct 2026 | secondary source only; UNVERIFIED at primary level | https://aopl.tech/blog/eu-machinery-regulation-20231230-what-changes-for-robot-cells-on-20-january-2027 (updated 30 Oct 2026); https://ecorpit.com/eu-machinery-regulation-cybersecurity-ai-2027/ (1 Nov 2026). Primary check: EUR-Lex/OJ, or Commission Machinery page |
| 4 | Industry asked to postpone §1.1.9/§1.2.1 to 11 Dec 2027 | established | CECIMO joint position PDF (landscape §2b); IBF note, last amended 2026-03-19, retrieved 2026-12-02 |
| 5 | RobotTrust v0.1 library and CLI exist; not committed; no licence | observed | `projects/robottrust/README.md`; `git status`; `projects/robottrust/pyproject.toml` |
| 6 | Default verify mode accepts added files; CLI still non-strict by default | observed | EV-001 EV1-04; `src/robottrust/cli.py` line 301 |
| 7 | RT-E001: 12/12 scenarios matched prediction on a simulated fixture | observed | `experiments/RT-E001/RT-E001.md`, results.json (review pending) |
| 8 | v0.1 mechanism is a single-role TUF targets subset | established | `research/agenda.md` §0.1 (TUF spec, CCS 2010) |
| 9 | Foundries.io: TUF OTA, secure boot, robotics customers, $2,500/month Production | established (vendor claims) | https://foundries.io/, https://foundries.io/pricing/ via landscape §1b |
| 10 | Alias Robotics sells robot security assessments and certification services | established (vendor claim) | https://aliasrobotics.com/ via landscape §1d |
| 11 | Name "Diagnostic" reduces confusion with conformity assessment | assumption | Reasoning in §0 |
| 12 | 5 KAV days, 7–8 customer hours | prediction | Untested |
| 13 | Buyers would choose this over the alternatives in the cases in §11 | hypothesis | No customer evidence |
| 14 | Price A $1,500 / Price B $3,500 | hypothesis (UNVALIDATED) | Founder and Genesis ranges; no market evidence |
| 15 | Robot makers' release-approval evidence is scattered; they cannot easily prove the deployed release to customers | hypothesis (unvalidated) | landscape §3b H-pain-1/2 |

## Open questions for the founder

1. **Name.** Approve "Robot Release Evidence Diagnostic", or keep the registry name "Robot Software Release Integrity Assessment"?
2. **Price arms.** Approve USD 1,500 / 3,500 as the two test arms, and the EUR equivalents? Approve payment terms?
3. **Licence.** The pilot needs either an approved licence (ADR-0002, G5) or a pilot-only evaluation licence. Which?
4. **EV-001 fixes before the first pilot.** Make `--strict` the default and replace the spec's §6.2 example key (EV1-04, EV1-08)? Recommended. Wording-only mitigation is the minimum.
5. **Postponement.** Who confirms the §1.1.9/§1.2.1 status from a primary EU source before any outreach mentions the date?
6. **Data handling.** Is "customer-controlled machine by default" acceptable, or do you prefer receiving release copies under NDA? The latter adds a duty: do not store customer-sensitive data in this repo (AGENTS.md §4).
7. **Alias Robotics.** Competitor or partner? This changes §11.
