---
task: H4-pilot-offer
agent: "16"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# Outreach 05: Universal Robots (Teradyne Robotics)

**DRAFT. NOT SENT. Requires founder approval (G2).** Pricing is not mentioned, by design (G6).

| Field | Value |
|---|---|
| Recipient | Egil Rausner, Cyber Security Manager (per the UR blog post of 2026-09-29) |
| Contact source | https://www.universal-robots.com/blog/teradyne-robotics-achieves-iec-62443-4-1-ml3-certification/ (contacts.csv, retrieved 2026-12-01) |
| Address / channel | Not on file. **Do not use the PSIRT / vulnerability-report channel**: this is not a report. The founder chooses a verified channel. |
| Prospect score | 11, Tier A |
| Framing | **Discovery-interview request** (research, no offer) |
| Verified fact used | UR's product security policy lists "update and supply chain integrity", described as "software update mechanisms, signing and verification, and any way to get unauthorised code onto a robot", as in scope (https://www.universal-robots.com/product-security/, re-checked 2026-12-02) |

---

**Subject:** Research interview on release verification (not a vulnerability report)

Dear Mr Rausner,

UR's product security policy explicitly lists software update mechanisms, signing and verification as in scope. To be clear from the start: this message is **not** a vulnerability report, and we have not tested any UR product.

I run KAV Research, an independent lab studying how robot software releases can be verified by someone other than the publisher, such as an integrator, an end customer or an auditor. UR has one of the most visible product-security programmes in the industry, so I'd value your view on a narrow question: when an integrator or customer needs to know which PolyScope release is on a given robot, and that it's unmodified, what do they rely on today, and what do they ask you for?

Would you be open to a 20-minute research interview? I'm not selling anything, and I'll share the anonymised findings.

**Disclosure:** RobotTrust, the tool we would use, is an early research prototype. It is not a product, a certification or a compliance tool, and it has only been tested on simulated releases.

Kaushik Ravi
Founder, KAV Research
[link: only after the founder approves a public page (G1)]
