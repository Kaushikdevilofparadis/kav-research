---
task: H4-pilot-offer
agent: "16"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# Discovery interview guide and kill criteria: Robot Release Evidence Diagnostic

*Draft. Interviews are external communication (gate G2). The founder runs them; agents do not.*

## Purpose

The interviews test four hypotheses from `commercial/market/landscape.md` §3b before anything is sold:

- **H-pain-1:** release-approval evidence is scattered.
- **H-pain-2:** makers cannot easily prove to customers which release is deployed.
- **H-pain-3:** customers, auditors or notified bodies ask for that proof.
- **H-pain-4:** existing OTA tools do not already solve H-pain-2. This is the most dangerous assumption.

The interviews also check whether the Machinery Regulation text creates a deadline that someone owns.

## Rules for the interviewer

- Ask about **past behaviour**, not opinions about a future product.
- Do not pitch, and do not mention price unless the person asks. If they ask, say "we're still deciding; what would you expect?" and record the answer.
- Do not describe RobotTrust beyond one sentence: "a research prototype that signs a release manifest and lets someone else check the files."
- Do not offer compliance advice. If asked, say "we'd only ever do a gap analysis against the published text; your notified body or counsel decides."
- Take notes in `commercial/interviews/YYYY-MM-DD-<company>.md` (to be created). Use verbatim quotes where possible, and no customer-sensitive data.
- Time limit: 20 minutes. Q1–Q5 are core. Q6–Q10 only if time allows.

## Questions

| # | Question | "Yes" teaches | "No" teaches | "Not now" teaches |
|---|---|---|---|---|
| Q1 | *Walk me through the last software release that reached robots at a customer site. Who signed it off, and where is that sign-off recorded today?* (Count the systems they mention.) | If the record lives in one place with a named approver, H-pain-1 is **weak** for this company. If 3+ systems or "it's in people's heads", H-pain-1 is **supported**. | They could not describe it, so the wrong person is on the call. Ask for a referral (Q10). | "We're reorganising release management": a timing signal. Ask when, and log a follow-up date. |
| Q2 | *In the last 12 months, has a customer, integrator, insurer, auditor or notified body asked you to show which software version was on a specific robot, or that a release hadn't been modified? What did you send, and how long did it take?* | **The key signal for H-pain-3.** Record who asked, what was sent and the effort in hours or days. If it took more than a day, it is a strong pain. | No external demand yet, so the offer rests on regulation alone. Weigh Q5 heavily. | "Customers will ask once we go into [segment/region]": a future pain. Ask when that starts. |
| Q3 | *How do you know today which release is running on each deployed robot? Could your customer confirm that without trusting your dashboard?* | Yes, a customer can check independently: H-pain-2 is **weak** here. Ask how, because this may be a competing approach. | No, it relies on the vendor's dashboard or logs: H-pain-2 **supported**, but note that the customer may not care (see Q2). | "We're adding that": they already have a roadmap item. Ask what and when (possible design-partner angle). |
| Q4 | *How are releases signed or checked before install today: an OTA vendor (Foundries, Mender, Torizon…), RAUC/SWUpdate, TUF/Sigstore, something in-house, or nothing? Who holds the keys?* | If the OTA vendor signs and reports the deployed version, **test H-pain-4 directly**: "Does that give your customer something they can verify themselves?" | No signing: the maker may need an OTA or secure-boot vendor more than a diagnostic. Say so honestly. | "Evaluating vendors now": the diagnostic could inform that choice. Low-cost entry point (hypothesis). |
| Q5 | *(EU sellers) Who owns the Machinery Regulation software requirements (Annex III 1.1.9 / 1.2.1) at your company, and what's still open?* Do not state the date as certain; on the published text it is 20 Jan 2027, and postponement status must be re-verified before the call. | A named owner with open items is the **strongest buying signal**. Ask which items (the software-version log? protection against corruption?). | Nobody owns it, or "not applicable": either the segment is wrong, or the regulatory hook is weak for this company. | "Waiting for harmonised standards / a possible delay": a timing signal. A diagnostic may still help them prepare, but urgency is low. Record it. |
| Q6 | *What changes on a robot outside a release: site configuration, parameters, maps? How are those changes recorded?* | Recorded and versioned: KAV's research line A (configuration integrity) is less needed here. | Not recorded: supports agenda line A and Annex III §1.1.9 "modification … of its configuration". | — |
| Q7 | *In the last two years, have you paid outside help for product security or compliance work? What was it, roughly what size of engagement, and who approved the spend?* | **Willingness-to-pay evidence.** Record the vendor type (Alias-type, TÜV-type, Cybellum or Finite State-type), the approver role and the size bracket. | No external spend: either the budget sits with someone else (who?) or there is no budget. The latter is a warning sign for a paid pilot. | "Budget is set in [month]": a buying-cycle fact. Log it. |
| Q8 | *If you could hand an auditor or customer one packet for one release, what would it have to contain to save you real time?* | Specific items listed: compare against D1–D4 in `offer.md` and adjust scope. | "Nothing; we have that": a strong signal against the offer for this company. | — |
| Q9 | *What would make a one-week outside review of a single release not worth doing?* | (Here "yes" means they name an objection.) Common objections become offer changes or FAQ answers. | No objection, but no pain either: polite, not a buyer. | — |
| Q10 | *Who else should I talk to, inside or outside the company, about release evidence?* | A referral: the quality of the network signal. | — | — |

Only after Q2 **or** Q5 is a clear "yes", and only with founder approval (G6), may the interviewer describe the offer and one price arm (`offer.md` §10).

## Offer-level reading of outcomes

| Outcome at the end of a call | Meaning | Next action |
|---|---|---|
| **Yes**: asks for a proposal or names a release | Problem and willingness to engage confirmed for this company | Send `pilot-proposal-template.md` (G2 + G6 approval first) |
| **No**: pain absent (Q1–Q3 "no") or already solved (Q4: vendor gives customer-verifiable proof) | Evidence against H-pain-1/2/4 | Log as disconfirming evidence. Ask for a referral. No follow-up pitch. |
| **Not now**: pain real but owned later (Q5 "waiting", Q7 budget cycle) | Timing, not fit | Log the date. Follow up after it, with founder approval. |

## Kill criteria for the offer

Evaluate after **10 qualified interviews** (Tier A/B companies, with an interviewee who owns releases or product security), or by **31 January 2027**, whichever comes first. Thresholds are pre-registered here, before any interview, and are judgement calls, not statistics.

| # | Kill or reframe if … | Hypothesis killed | Action |
|---|---|---|---|
| K1 | **Fewer than 3 of 10** report an external request (Q2) **and** fewer than 3 of 10 EU sellers name an owner with open Machinery Regulation items (Q5) | H-pain-3 and the regulatory hook | **Kill the offer as framed.** Write it up in `knowledge/failures/`. |
| K2 | **5 or more of 10** say their OTA or signing vendor already lets *their customers* independently verify the deployed release (Q3/Q4) | H-pain-4 | **Kill.** Consider partnering with the OTA vendors instead of selling to makers. |
| K3 | **0 paid pilots** after the offer is presented to 5 companies that confirmed pain (Q2 or Q5 "yes"), across both price arms | The willingness-to-pay hypothesis | Stop selling. If rejections are on value, re-scope; if on price, test a lower arm once, then stop. |
| K4 | A primary EU source confirms §1.1.9/§1.2.1 are **postponed** (for example to 11 Dec 2027) | The urgency of the regulatory driver | **Reframe**: lead with CRA Annex I and customer requests. Do not continue using the January 2027 date. |
| K5 | **3 or more of 10** say "this is what Alias Robotics / our notified body / our OTA vendor already does for us" | The differentiation hypothesis | Reposition (partner with them) or kill. |
| K6 | In the first pilot, KAV effort exceeds **2× the 5-day estimate** | Service economics at the tested prices | Re-price or narrow the scope before a second pilot. |

**Continue signal (pre-registered):** at least 3 of 10 interviews have Q2 or Q5 "yes" with a named owner, **and** at least 1 paid pilot is signed at either arm by 31 January 2027.

## Claims and evidence

| Claim | Label | Source |
|---|---|---|
| H-pain-1 to H-pain-4 as stated | hypothesis | `commercial/market/landscape.md` §3b |
| Annex III §1.1.9 covers configuration modification and §1.2.1(f) the 5-year version log | established | EUR-Lex CELEX:32023R1230, retrieved 2026-12-02 |
| Postponement status unresolved at primary level | UNVERIFIED | `offer.md` §5 |
| Kill thresholds | assumption (judgement, pre-registered) | this document |

## Open questions for the founder

1. Are 10 interviews by 31 January 2027 realistic alongside RT-E002 and line A?
2. Earlier outreach (30 Nov – 1 Dec 2026) already asked about release approval and deployed-version tracking. Should any replies count toward the 10 interviews? Record them in the same format first.
3. Do you accept K1–K6 as binding (written to `knowledge/failures/` if hit)?
