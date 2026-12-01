---
task: H4-social-drafts
agent: "18"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

> **DRAFT — NOT POSTED — requires founder approval (G1) and EV-002 conditions.**
> Audience: robotics engineering leads and product-security leads. Body word count: 277 (counted with `wc -w` on the text between the rules, placeholders counted as one word each).

---

If your robot's acceptance check compares a software hash with a hash stored next to it, it is checking less than it looks. Anyone who can change the file can usually change the stored hash too.

I wrote up a small experiment on this. RobotTrust v0.1 is a research prototype: the publisher signs a manifest (path, size, SHA-256 per file) with Ed25519, and the verifier accepts only if the signature checks under a key it already trusts and every listed file matches. It is a single-key subset of TUF targets metadata.

On a synthetic ROS 2 install space, ten scenarios were pre-registered: tampered binaries, an edited config with a recomputed hash, an attacker's key, a replayed older release and others. Every verdict matched the locked prediction. The hypothesis was not falsified (as scoped). This validates an implementation of an established, TUF-subset mechanism; not a new finding.

What it does not do matters more for your threat model:
- Files added outside the manifest are accepted unless strict mode is on. Our review rated this high.
- No protection against rollback or freeze, cross-key substitution or key compromise. No revocation.
- A pass covers the bytes as read, not what runs later. File permissions are not checked.
- It is not attestation, not machine identity, and not a safety argument.

Our internal review also caught a trust-root bug: an Ed25519 low-order public key would have let any release through. It is now rejected, with a regression test.

Next, I want to map where ROS 2 motion limits actually get their runtime values, and how many sit outside any signed release.

Note: [NOTE_URL]
Code and reviews: [REPO_URL] (commit [COMMIT])

---

## Claims and evidence

| Claim | Label | Evidence / source |
|---|---|---|
| A hash stored next to the file can be rewritten by the same attacker | established | L-001; TN-001 §2.1 |
| Mechanism and accept rule; single-key TUF subset | established mechanism; observed implementation | L-010, L-011; manifest-spec §7; EV-002 S2 |
| Ten pre-registered scenarios; every verdict matched | observed | RT-E001.md; results.json; EV-002 §1, §5 |
| "not falsified (as scoped)" + novelty sentence | wording required by EV-002 condition 2; G4 pending | EV-002 |
| Listed non-guarantees | observed | EV-001 EV1-04 to EV1-10; TN-001 §8 |
| Low-order key bug, now rejected, regression test | observed | formal argument F1; EV-001 EV1-01, EV1-02 |
| Line A study | proposal, pending founder decision | research/agenda.md line A |

## Open questions for the founder

1. "Our internal review" means AI agents you run, not people. LinkedIn readers in product security will likely assume human reviewers. Add "(AI-agent reviewers, not an external audit)"? I recommend it. It adds 8 words (285 total), which still fits under 300.
2. "Ten scenarios" vs "12 rows": RT-E001 has 10 locked tests, which became 12 rows (8a/8b, 10b). The post says ten to match the pre-registration. Is that acceptable?
