---
task: H4-pilot-offer
agent: "16"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

<!-- TEMPLATE. Fill every {{slot}}. Delete these comments before use.
     Sending a filled proposal = G2 (external communication) + G6 (commercial terms): founder approval required for EACH proposal.
     Wording must stay consistent with commercial/offer.md §6, §7 and §12 ("What KAV must not claim"). -->

# Pilot proposal: Robot Release Evidence Diagnostic

**For:** {{customer_legal_name}}, attention {{customer_owner_name_and_role}}
**From:** KAV Research ({{kav_legal_entity}}), Kaushik Ravi, Founder
**Date:** {{date}} · **Valid until:** {{date_plus_30_days}} · **Ref:** {{proposal_id}}

## 1. Purpose

From our conversation on {{discovery_call_date}}, you want to know {{customer_problem_in_their_words}}. This pilot examines **one release of one robot model** and shows what release and deployment evidence exists today, what an independently checkable release manifest looks like for that release, and where gaps remain against the software-integrity text of the EU Machinery Regulation (Annex III §1.1.9 and §1.2.1). <!-- Delete the regulation clause if the customer does not place robots on the EU market, or if a postponement is confirmed. -->

## 2. Scope

| Item | Value |
|---|---|
| Robot model | {{robot_model}} |
| Release | {{release_id}} / {{release_version}} |
| Release form | {{file_tree / unpacked image / unpacked bundle}} |
| Where the work runs | {{customer-controlled machine (default) / copy supplied to KAV under NDA}} |
| Customer reviewer (release owner) | {{name, role}} |
| Independent verifier | {{name, role, organisation}} |

## 3. Deliverables

1. **Release evidence packet** (PDF + JSON/CSV): artifact inventory, the customer's critical-artifact declaration, approval record, current deployment-version evidence, and open items with owners.
2. **Authenticated release manifest**, signed with a key **you** generate and keep. KAV never receives private keys.
3. **Independent verification demo**: {{verifier_name}} checks the release with `--strict --release-id`, including tamper and added-file cases. Results are recorded.
4. **Gap analysis** against Annex III §1.1.9 and §1.2.1(a)/(f) {{+ optional CRA Annex I appendix: yes/no}}.
5. **60-minute readout** with three agreed next actions.

## 4. Not included

This pilot is **not** certification, compliance, a conformity assessment, an audit, a penetration test or legal advice, and it makes **no safety statement**. It does not provide runtime or remote attestation, rollback or freshness protection, key management, or a production deployment of any tool. KAV will not test any system. {{any_extra_exclusions}}

## 5. About the tooling (disclosure)

The manifest and verification use **RobotTrust v0.1**, a KAV Research **prototype** built on established techniques (SHA-256, Ed25519, a TUF-style signed manifest). An internal review (EV-001, {{date}}) accepted it with changes. It has been tested on simulated releases only, and it is not production software. A verification ACCEPT means: *the listed files, as read at verification time, match a manifest signed by a key in the configured trust root.* It does not show what is running on a robot, that a release is the latest, or that it is safe. Tool licence for this pilot: {{licence_terms: approved licence or pilot-only evaluation licence}}.

## 6. Timeline

Kickoff {{start_date}} → delivery {{end_date}} (≤ 2 calendar weeks; about 5 KAV working days).

| Day | Activity | Your time |
|---|---|---|
| 0 | Scoping and kickoff | 1 h |
| 1 | Release walkthrough, evidence collection | 2 h |
| 2 | Inventory and manifest | 1–2 h |
| 3 | Key generation, signing, verification demo | 1.5 h |
| 5 | Delivery and readout | 1 h |

## 7. What you provide

A named release owner and about 7–8 hours of team time; one built release; access to approval, test and deployment records (screenshare is acceptable); one independent verifier; confirmation that you may share the release with KAV for this purpose; and whether the model is placed on the EU market.

## 8. Fee and terms

<!-- G6: the fee must be one of the founder-approved test arms (offer.md §10). Record which arm was used. Never describe it as a standard or market rate. -->
Fixed fee: **{{currency}} {{amount}}**, excluding {{taxes}}. Payment: {{payment_terms, e.g. 50% on signature, 50% on delivery}}.
Confidentiality: {{NDA reference}}. KAV keeps no copies of your release artifacts after delivery unless agreed in writing: {{retention_terms}}. KAV will not name you as a customer, or publish anything about this pilot, without your written consent.
Liability: {{founder_or_counsel_to_supply}}. <!-- Do not improvise legal terms; founder or counsel. -->

## 9. Acceptance

| | {{customer_legal_name}} | KAV Research |
|---|---|---|
| Name | {{ }} | Kaushik Ravi |
| Role | {{ }} | Founder |
| Signature / date | {{ }} | {{ }} |

<!-- Internal only (delete before sending): price arm {{A|B}}; discovery notes file {{path}}; G2 approval ref {{ }}; G6 approval ref {{ }}. -->
