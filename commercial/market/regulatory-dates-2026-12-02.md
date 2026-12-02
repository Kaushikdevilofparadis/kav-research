---
task: D2-regulation-check
agent: "14"
run: day002-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# Regulatory dates check: Machinery Regulation and CRA

*Agent 14 (Market Researcher) · retrieved 2026-12-02 · draft, not reviewed*

This settles the open question in `commercial/market/landscape.md` §2b ("Outcome after April 2026: UNVERIFIED"). Every row below comes from a page that was retrieved today. Where a row relies on a secondary source, it says so.

## Dates and status

| Regulation | Provision | Date | Status | Primary source URL | Retrieved |
|---|---|---|---|---|---|
| Machinery Reg. (EU) 2023/1230 | General application (Art. 54, first paragraph, as corrected by C1) | **20 January 2027** | In force. The date is unchanged in the latest consolidated version (27.07.2026), which already includes M1 (Reg. (EU) 2024/2748) and M2 (Reg. (EU) 2026/1744). Art. 54 carries only the ►C1 marker. | https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX%3A02023R1230-20260727 | 2026-12-02 |
| Machinery Reg. (EU) 2023/1230 | Annex III EHSR 1.1.9 "Protection against corruption" | **20 January 2027** (the general date) | No amendment marker and no deferral in the consolidated text. **No amending act, corrigendum or omnibus postponing it has been adopted or published.** No Commission proposal to postpone it was found (see note 1). | same consolidated text; Commission page https://single-market-economy.ec.europa.eu/sectors/mechanical-engineering/machinery_en ("applies on a mandatory basis as of 20 January 2027"; no postponement mentioned) | 2026-12-02 |
| Machinery Reg. (EU) 2023/1230 | Annex III EHSR 1.2.1, including (f), the five-year log of uploaded safety-software versions | **20 January 2027** | Same as 1.1.9: unamended and not deferred. | same consolidated text | 2026-12-02 |
| Machinery Reg. (EU) 2023/1230 | AI-related EHS requirements to be added to Annex III by delegated acts (new Art. 8, inserted by Reg. (EU) 2026/1744, the Digital Omnibus on AI, of 8 July 2026, OJ L, 24.7.2026) | "shall apply by 2 August 2028" | Published in the OJ and in force since 27.07.2026. **It does not touch 1.1.9, 1.2.1 or Art. 54.** | https://eur-lex.europa.eu/eli/reg/2026/1744/oj?locale=en ; https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=OJ:L_202601744 ; consolidated text above | 2026-12-02 |
| CRA (EU) 2024/2847 | Art. 14 reporting obligations | **11 September 2026** (already applies) | Art. 71(2) verbatim: "However, Article 14 shall apply from 11 September 2026 and Chapter IV (Articles 35 to 51) shall apply from 11 June 2026." No amendment is shown on EUR-Lex. | https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32024R2847 ; https://digital-strategy.ec.europa.eu/en/policies/cyber-resilience-act (last update 23 Nov 2026, same dates, no change mentioned) | 2026-12-02 |
| CRA (EU) 2024/2847 | Full application | **11 December 2027** | Art. 71(2): "This Regulation shall apply from 11 December 2027." No amendment has been adopted. | same | 2026-12-02 |
| CRA (EU) 2024/2847 | Digital Omnibus COM(2025) 837, which proposes a "single reporting point for cybersecurity and data incidents" | none | **Proposed only.** The EP Legislative Train shows the proposal tabled 19 Nov 2025, committee referral, and an EESC opinion of 18 Mar 2026, with no later stage. Whether it amends CRA Art. 14 mechanics or dates is **UNVERIFIED** from primary text. | https://www.europarl.europa.eu/legislative-train/theme-a-new-plan-for-europe-s-sustainable-prosperity-and-competitiveness/file-digital-package | 2026-12-02 |

**Notes**

1. *Postponement of 1.1.9 / 1.2.1.* Industry requested it (CECIMO/CEMA joint position of 19 Jan 2026 asking for 11 Dec 2027; an updated position went to the Expert Group on Machinery meeting of 27 Apr 2026, per IBF, a secondary source). I found **no** primary-source proposal (no COM document), no Council or Parliament agreement, and no OJ act. I also found no secondary source that clearly reports an *adopted* postponement. Two secondary pages (IBF, last amended 19 Mar 2026; rankshieldrobotics.com, updated 10 Sep 2026) say no decision has been taken. Any claim that the requirements "have been postponed" is therefore **UNVERIFIED and contradicted by the consolidated EUR-Lex text**.
2. *Limits of this check.* EUR-Lex's "ALL"/document-information pages did not render the "Amended by" list through the fetch tool, and the proxy refused direct curl. The amendment list is taken from the header of the 27.07.2026 consolidated text. A postponement act adopted *after* that consolidation but not yet consolidated cannot be fully excluded. A search of EUR-Lex, Council and Commission pages found none. **What would verify this:** the founder opens the EUR-Lex "Document information" tab for CELEX 32023R1230 in a browser and confirms there is no "Amended by" entry after 32026R1744.
3. The Council document ST 6429/26 (17 Feb 2026) that surfaced in search concerns repealing RED Delegated Reg. 2022/30 from 11 Dec 2027 (CRA alignment). It does **not** concern the Machinery Regulation.

## What outreach may say

Outreach may say that, on the published text as consolidated on EUR-Lex (latest consolidation 27 July 2026), the Machinery Regulation, including Annex III 1.1.9 and 1.2.1(f), applies from 20 January 2027. It may add that industry asked for a delay but no amending act has been adopted. The current hedged wording in the drafts ("on the currently published text, scheduled to apply from 20 January 2027") is accurate and should be kept. Outreach must not say the requirements "have been postponed", and must not imply KAV knows how a postponement request will end. For the CRA, outreach may say that Art. 14 reporting has applied since 11 September 2026 and that full obligations apply from 11 December 2027. It must not use future tense for Art. 14. Re-run this check immediately before any send, because a late postponement act remains possible (note 2).

## Outreach drafts citing these dates (grep of commercial/outreach/, 2026-12-02)

| File | What it cites | Verdict |
|---|---|---|
| outreach-02.md (line 33) | MR 1.1.9 / 1.2.1 "scheduled to apply from 20 January 2027" | Correct per primary source. No change needed. |
| outreach-04.md (line 33) | MR 1.2.1(f) log "scheduled to apply from 20 January 2027" | Correct. No change needed. |
| outreach-07.md (line 33) | MR 1.1.9 and 1.2.1 "scheduled to apply from 20 January 2027" | Correct. No change needed. |
| outreach-09.md (line 33) | MR software-integrity requirements "scheduled to apply from 20 January 2027" | Correct. No change needed. |
| outreach-01.md, outreach-10.md | MR referenced, no date | Correct. No change needed. |
| outreach-01, -02, -04, -07, -09, -10 (line 23) | Pre-send check: "re-confirm … not been postponed" | This check is now answered "not postponed as of 2026-12-02". The founder may update the line to cite this file. Agent 14 did not edit the drafts. |
| outreach-03, -05, -06, -08 | No regulatory date | n/a |

No outreach draft cites a CRA date. **No draft currently cites a date that is wrong or unverified.**

## Claims and evidence

| Claim | Label | Evidence |
|---|---|---|
| MR 2023/1230 applies from 20 Jan 2027, and Art. 54 is unamended except by corrigendum C1 | established | EUR-Lex consolidated 02023R1230-20260727, Art. 54 |
| 1.1.9 and 1.2.1 carry no amendment marker or deferral | established | same, Annex III |
| Amendments to date are 2024/2748 (M1) and 2026/1744 (M2) only | established (as of the 27.07.2026 consolidation) | consolidated text header; possible later act not consolidated (note 2) |
| Reg. 2026/1744 adds AI delegated acts applying by 2 Aug 2028 and does not change 1.1.9 / 1.2.1 | established | consolidated text Art. 8; OJ L 24.7.2026 |
| No postponement act or proposal for 1.1.9 / 1.2.1 exists | observed (absence in searches of EUR-Lex, the Commission page and Council results) | this file, note 1 |
| A postponement of 1.1.9 / 1.2.1 has happened | UNVERIFIED and contradicted by primary text | no source found |
| CRA Art. 14 applies from 11 Sep 2026; full application 11 Dec 2027 | established | EUR-Lex 32024R2847 Art. 71(2); Commission CRA page (updated 23 Nov 2026) |
| Digital Omnibus COM(2025) 837 is still a proposal | established for the stage shown on the EP Legislative Train | EP Legislative Train page |
| COM(2025) 837 changes CRA reporting | UNVERIFIED | proposal text not read |

## Open questions for the founder

1. Confirm in a browser that the EUR-Lex "Document information" tab for 32023R1230 shows no amending act after 32026R1744 (two minutes, closes note 2).
2. Should the pre-send-check line in the six drafts now point to this file?
3. Do you want Agent 14 to read COM(2025) 837 to settle whether it alters CRA Art. 14 reporting routes?
