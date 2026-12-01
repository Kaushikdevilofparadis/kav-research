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
> Placeholders: `[REPO_URL]`, `[NOTE_URL]`, `[COMMIT]` must be filled only after the clean commit (EV-002 condition 3) and licence decision (ADR-0002, G5). Character counts below treat each URL placeholder as 23 characters (X's t.co length) and were computed with `len()` in Python.

# X — three standalone posts

None of these three states the RT-H001 result, so none needs the full EV-002 condition-2 block. If any is edited to mention the experiment outcome, it must use "not falsified (as scoped)" plus the novelty sentence and link to the note's limitations.

## Post 1 — why a hash alone is not enough (artifact: TN-001 §2, RobotTrust README)

```
Comparing a robot's software hash to a stored hash proves little if an attacker can edit both.

RobotTrust v0.1 signs a manifest of path, size and SHA-256 with Ed25519 instead. It's a small subset of TUF, not a new idea. Write-up, including its gaps: [NOTE_URL]
```

Characters: **274** / 280

## Post 2 — the low-order-key bug our own review caught (artifact: formal argument F1, EV-001 EV1-01/EV1-02)

```
Caught by our internal review: pyca/cryptography loads the Ed25519 identity point as a public key, and (R=identity, S=0) then verified on every message tried.

One such trust-root key = any release accepted. Now rejected; regression test EV1-02: [REPO_URL]
```

Characters: **269** / 280

Note for founder: "internal review" means KAV's AI-agent reviewers (Agent 04 formal argument, Agent 11 adversarial review), not an external audit. Small-order Ed25519 keys are a known edge case, not a KAV discovery; do not present it as one. See Open questions.

## Post 3 — a limitation, shown (artifact: EV-001 EV1-04, `test_ev1_04_default_mode_rejects_added_ros2_package`)

```
Known gap in RobotTrust v0.1: by default it only checks files listed in the signed manifest. Drop an extra node into a ROS 2 install space and verify still says ACCEPT. --strict rejects it.

Our review rated this high. Strict-by-default is still open: [REPO_URL]
```

Characters: **275** / 280

Before posting, re-check EV1-04 status. If strict-by-default has shipped, rewrite this post as "fixed in [COMMIT]" instead of "still open".

## Claims and evidence

| # | Claim | Label | Evidence / source |
|---|---|---|---|
| 1 | A stored hash is useless if the attacker can edit both file and hash | established | FIPS 180-4 [L-001] limitations; TN-001 §2.1 |
| 2 | RobotTrust v0.1 is a single-role, single-key subset of TUF targets metadata | established | L-010, L-011; EV-002 S2 |
| 3 | pyca loads the identity point; (R=identity, S=0) verified on every message tried (3/3) | observed | `research/formal/rt-h001-security-argument.md` §2.3 item 3, F1 |
| 4 | The loader now rejects small-order/non-canonical keys; EV1-02 is the regression test | observed | EV-001 EV1-01, EV1-02 |
| 5 | Default mode accepts an added ROS 2 node; `--strict` rejects it with `UNLISTED_FILE` | observed | EV-001 EV1-04; reproduced with the CLI in `demo-script.md` (2026-12-02) |
| 6 | EV1-04 was rated high and strict-by-default is not yet implemented | observed | EV-001 findings table; TN-001 §7 |

## Open questions for the founder

1. Should the posts say plainly that the "internal review" is done by AI agents you run? I recommend yes, in at least post 2 or a pinned reply.
2. Post 2 calls the low-order key "a bug our review caught". It is a known Ed25519 edge case. Do you want a citation (one must first be added to the literature map) or the phrase "known edge case" in the post itself? Adding the phrase costs about 20 characters, so another line would have to be cut.
