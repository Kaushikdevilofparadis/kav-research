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
> Counts use `len()` in Python, with each URL placeholder counted as 23 characters (X's t.co length). Post 6 states the result. Posts 7–8 carry the EV-002 condition-2 non-guarantees and must not be cut from the thread.

# X thread — "Why a robot's software hash is not enough" (12 posts)

Artifacts this thread points to: TN-001 `[NOTE_URL]`; code `[REPO_URL]` at `[COMMIT]`; `experiments/RT-E001/`; `evaluations/EV-001-security-robottrust-v0.1.md`; `evaluations/EV-002-scientific-review-rt-e001.md`; `research/formal/rt-h001-security-argument.md` (F1); `research/agenda.md` line A.

### 1/12

```
1/ I built a small verifier for robot software releases (RobotTrust v0.1), pre-registered a test, and had it reviewed.

This thread covers why a hash isn't enough, what the tests showed, what the verifier misses, and a key-validation bug the review caught.
```

### 2/12

```
2/ A SHA-256 digest is public and keyless. If an attacker can change max_vel_x in a params file, they can recompute its hash and overwrite the stored one.

The comparison passes. A hash only helps if you already trust the reference digest, and that's the hard part.
```

### 3/12

```
3/ The established fix: the publisher lists path, size and SHA-256 for each file in a manifest and signs it with Ed25519.

The verifier holds the publisher's public key, set up out of band. ACCEPT only if the signature checks under a trusted key AND every listed file matches.
```

### 4/12

```
4/ None of this is new. It is a single-role, single-key subset of TUF targets metadata, with no freshness, rotation or threshold signing.

I built it to learn the failure modes and to have a baseline I can measure. It is not a replacement for TUF.
```

### 5/12

```
5/ Experiment RT-E001, on a synthetic ROS 2 install space (25 files):
1 untouched release
2 one flipped bit
3 edited manifest
4 edited config + recomputed hash
5 attacker's key
6 deleted file
7 bad signature
8 malformed manifest
9 no trust root
10 older release replayed
```

### 6/12

```
6/ Prediction locked before running: 1 accept, 2–9 reject, 10 accept (no freshness policy). All matched, across 4 runs with fresh keys.

RT-H001 not falsified (as scoped). This validates an implementation of an established, TUF-subset mechanism; not a new finding.
```

### 7/12

```
7/ What it doesn't catch:
- Files not in the manifest. Default mode ACCEPTs an added ROS 2 node (review: high). --strict rejects it.
- Replay: an older signed release is accepted without a policy.
- TOCTOU: ACCEPT covers bytes as read, not what later runs.
```

### 8/12

```
8/ Also out of scope: any trusted key can sign any release line, a stolen key signs anything, no revocation, file permissions unchecked.

And it isn't attestation. It says nothing about machine identity or what is running, and an authentic release can still be unsafe.
```

### 9/12

```
9/ The bug: our formal review found pyca/cryptography loads the Ed25519 identity point as a public key. Under it, the signature (R=identity, S=0) verified on every message tried.

One such entry in a trust root, by mistake or tampering, and every release is accepted. Silently.
```

### 10/12

```
10/ Fix: the trust-root loader now rejects non-canonical and small-order keys (TRUST_ROOT_INVALID).

Adversarial review: check off, all 8 small-order keys give a forged ACCEPT; check on, all rejected. Mixed-order keys still pass (low; no forgery found).
```

### 11/12

```
11/ Why build this if TUF exists? The open question is robot-specific: which bytes have to be in the signed release at all.

Next study: where do ROS 2 motion limits (max velocity, footprint, joint limits) get their runtime values, and how many sit outside any signed release?
```

### 12/12

```
12/ Note: [NOTE_URL]
Code: [REPO_URL] @ [COMMIT]
Reviews EV-001/EV-002 are in the repo. They are internal (AI agents I run), not an external audit.

If you ship ROS 2 to customers and know where your limits really live, I'd like to hear where I'm wrong.
```

## Character counts

| Post | Characters |
|---|---|
| 1 | 256 |
| 2 | 265 |
| 3 | 276 |
| 4 | 247 |
| 5 | 270 |
| 6 | 264 |
| 7 | 256 |
| 8 | 268 |
| 9 | 277 |
| 10 | 253 |
| 11 | 276 |
| 12 | 279 |

## Claims and evidence

| Post | Claim | Label | Evidence / source |
|---|---|---|---|
| 2 | Anyone can recompute a SHA-256 digest; comparison against an unprotected stored digest passes after tampering | established | FIPS 180-4 [L-001]; TN-001 §2.1 |
| 3 | Signed manifest + out-of-band trust root; ACCEPT rule | established mechanism; observed implementation | TN-001 §2.2; `projects/robottrust/docs/manifest-spec.md` §7 |
| 4 | Single-role, single-key subset of TUF targets metadata, no freshness/rotation/threshold | established | L-010, L-011; EV-002 S2 |
| 5 | 25-file synthetic fixture; the ten scenarios as listed | observed | `experiments/RT-E001/RT-E001.md`; TN-001 §5–6 |
| 6 | Prediction locked before execution; all locked rows matched; 4 executions with fresh keys gave identical verdicts | observed | RT-E001.md; `results.json`, `results-run2.json`; EV-002 §5. Note: only 2 of the 4 outputs survive (EV-002 S6) |
| 6 | "RT-H001 not falsified (as scoped)" | observed outcome; G4 decision pending | EV-002 condition 2 |
| 7 | Default mode accepts an added node; strict rejects; rated high | observed | EV-001 EV1-04 |
| 7 | Replay accepted without policy; TOCTOU | observed | RT-E001 test 10; EV-001 EV1-06, EV1-07 |
| 8 | Cross-key substitution, key compromise, no revocation, metadata uncovered | observed | EV-001 EV1-05, EV1-09, EV1-10 |
| 8 | Not attestation, not identity, not safety (C1, C4–C8) | established (charter definitions) | TN-001 §2.4; RFC 9334 [L-007] |
| 9 | pyca loads the identity point; (R=identity, S=0) verified on every message tried (3/3) | observed | formal argument §2.3 item 3, F1 |
| 10 | Check rejects small-order keys; with it disabled, all 8 give universal forgery | observed | EV-001 EV1-01, EV1-02 |
| 10 | Mixed-order keys pass; no outsider forgery in 2,048 attempts | observed (0/2,048); "no advantage" remains a hypothesis | EV-001 EV1-03 |
| 11 | Line A study of where ROS 2 motion limits come from | proposal (pending founder decision) | `research/agenda.md` §2 line A |

## Open questions for the founder

1. EV-002 condition 2 asks that *every* public statement carry the non-guarantees. On X a reader can see post 6 without posts 7–8. Is the thread-as-unit acceptable, or should post 6 itself end with "limits in 7–8"? There are 16 characters of room.
2. Post 6 says "4 runs". Only 2 outputs survive (EV-002 S6). Would you prefer "2 recorded runs" to avoid a claim a reader cannot check?
3. Post 9 should not read as a KAV discovery. Small-order Ed25519 keys are a known edge case. Should post 10 say so explicitly (it would need a citation added to the literature map first)?
4. Post 11 commits publicly to line A before you have approved the agenda. Keep it, or soften it to "One thing I want to study next"?
