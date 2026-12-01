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
>
> Preconditions before this release can be created (none is met as of 2026-12-02):
> 1. EV-002 conditions 1–7, in particular the clean commit (3) and README overclaim fixes (7).
> 2. A licence approved by the founder (ADR-0002 is "proposed"; `pyproject.toml` currently says `LicenseRef-KAV-Unlicensed-Pending-ADR-0002`; G5). Until then this must **not** be called an open-source release.
> 3. EV-001 conditions 1–4 applied to code or wording (strict-by-default or narrowed wording; "some trusted key / no freshness"; published test key removed from the spec example; no verify-equals-runs claim).
> 4. A G4 decision recorded on the RT-H001 wording.
>
> Text between the rules is the proposed release body. Tag: `robottrust-v0.1.0` at `[COMMIT]`.

---

# RobotTrust v0.1.0: research prototype for signed robot software release manifests

RobotTrust checks one narrow thing: **are the listed files in this release directory the bytes that a holder of a trusted Ed25519 key signed?** The publisher writes a manifest (relative path, size and SHA-256 for each file), signs its canonical bytes with Ed25519, and ships the manifest and signature alongside the release. The verifier has a trust root of public keys provisioned out of band. It returns ACCEPT only if the signature verifies under a key in that trust root **and** every listed file matches its size and digest as read during verification.

This is a **research prototype**. The mechanism is established: it is a single-role, single-key subset of TUF targets metadata ([The Update Framework](https://theupdateframework.github.io/specification/latest/)), with no freshness, key rotation or threshold signing. If you need production release security, use TUF or Uptane.

## What it is

- A Python library and CLI: `robottrust keygen | trust-root | manifest create | manifest sign | verify`
- A written spec, `projects/robottrust/docs/manifest-spec.md` (draft v1), with canonical serialization and reason codes
- One dependency, `cryptography` (pyca), for SHA-256 and Ed25519
- A test suite of 371 passing, 1 skipped and 15 strict-xfail tests (as of 2026-12-02). The 15 xfails are open review findings, written as acceptance tests that turn into failures once fixed.
- Experiment RT-E001, a pre-registered run on a synthetic 25-file ROS 2 install space: RT-H001 was **not falsified (as scoped)**. RT-E001 validates an implementation of an established, TUF-subset mechanism; it is not a new finding. See `experiments/RT-E001/` and the technical note [NOTE_URL].

## What it is not

- **Not remote attestation.** It says nothing about what is running on a robot (charter C4/C5).
- **Not machine identity** (C1), **not authorization** (C7), **not a safety argument** (C8). An authentic, intact release can still be unsafe.
- **Not freshness.** `--min-sequence` is a floor you supply. It does not prove a release is the newest.
- **Not externally audited.** Reviews EV-001 (security) and EV-002 (scientific) were done inside KAV by AI-agent reviewers. They are in the repository so you can check them.
- **Not open source yet.** [LICENCE: pending founder decision on ADR-0002]

## Install

Requires Python ≥ 3.10.

```bash
git clone [REPO_URL] kav-research
cd kav-research
git checkout [COMMIT]
python3 -m pip install -e projects/robottrust      # installs `robottrust` and cryptography>=42
robottrust --version                               # robottrust 0.1.0
```

Observed 2026-12-02 in a throwaway venv (Python 3.13.18, cryptography 50.0.1).

## Verify example

Run in a scratch directory **outside** any git working tree (`keygen` refuses to write a private key inside one). This output is real, from 2026-12-02, with key IDs and hashes shortened. Your key ID will differ.

```console
$ robottrust keygen --out-dir keys --name demo
key_id: 073a523d…6dac0
public_key: 03854ada…0263f
private_key_file: keys/demo.key  (mode 0600; never share or commit it)
public_key_file: keys/demo.pub

$ robottrust trust-root keys/demo.pub --label "Demo publisher" -o trust-root.json
trust_root: trust-root.json (1 key(s))

$ robottrust manifest create release --release-id demo-nav --sequence 1 \
    --version 0.1.0 --publisher-key keys/demo.pub -o manifest.json
manifest: manifest.json (3 artifacts, 631 bytes)

$ robottrust manifest sign manifest.json --key keys/demo.key
signature: manifest.json.sig

$ robottrust verify release --manifest manifest.json --signature manifest.json.sig \
    --trust-root trust-root.json --strict
{"detail": "all checks passed", ..., "reason": "OK", "release_id": "demo-nav", "release_seq": 1, "verdict": "ACCEPT"}
# exit 0  (1 = REJECT, 2 = usage error)
```

**Always pass `--strict` and `--release-id`** until the defaults change (see EV1-04 and EV1-05 below).

Do **not** copy the example trust root in `manifest-spec.md` §6.2: it contains the RFC 8032 test key, whose private half is published (EV1-08). [REMOVE THIS SENTENCE IF EV1-08 IS FIXED BEFORE RELEASE.]

## Known limitations (from EV-001, open unless marked)

| ID | Severity | Limitation |
|---|---|---|
| EV1-04 | high | Default (non-strict) mode **accepts files added** outside the manifest, e.g. an extra ROS 2 node with an ament index marker. `--strict` rejects them (`UNLISTED_FILE`). [UPDATE IF STRICT-BY-DEFAULT SHIPS] |
| EV1-05 | medium | **Release substitution**: trust-root keys are not scoped to release lines, and `--release-id` is optional. Any trusted key can sign any release. |
| EV1-06 | medium | **Rollback and freeze**: older authentic releases are accepted by default; above a `--min-sequence` floor, an older-than-newest release is still accepted. No verifier state. |
| EV1-07 | medium | **Verify-to-execute gap (TOCTOU)**: ACCEPT covers bytes as read. A swap during or after verification is not detected. Do not load from an attacker-writable directory. |
| EV1-08 | medium | The spec's example trust root contains a published test key, and the loader accepts it. |
| EV1-09 | medium | **Key compromise**: one key, no threshold, expiry or revocation. Removing a key by hand is the only remedy. |
| EV1-03 | low | Mixed-order Ed25519 public keys pass the trust-root check. No outsider forgery was found (0 of 2,048 attempts), but a key holder can make two conforming verifiers disagree. |
| EV1-10 | low | File metadata (mode, setuid, owner, xattrs) is not covered. |
| EV1-11, EV1-14 | low | Hard-link alias of the manifest is exempt in strict mode; trust-root file permissions are not checked. |

**Fixed before this release:** small-order and non-canonical Ed25519 trust-root keys are now rejected (`TRUST_ROOT_INVALID`). Without that check, an identity-point public key let the signature (R = identity, S = 0) verify on any message, so a single bad trust-root entry accepted every release (formal argument F1; regression tests EV1-01, EV1-02).

## Links

- Technical note TN-001: [NOTE_URL]
- Source at this release: [REPO_URL] @ [COMMIT]
- Experiment: `experiments/RT-E001/RT-E001.md`, `results.json`
- Security review: `evaluations/EV-001-security-robottrust-v0.1.md`
- Scientific review: `evaluations/EV-002-scientific-review-rt-e001.md`
- Spec: `projects/robottrust/docs/manifest-spec.md`

Issues and corrections are welcome. Please report security problems privately at [SECURITY_CONTACT — founder to supply] rather than in a public issue.

---

## Claims and evidence

| Claim | Label | Evidence / source |
|---|---|---|
| Mechanism is a single-role, single-key TUF-subset | established | L-010, L-011; EV-002 S2 |
| 371 passed, 1 skipped, 15 xfailed | observed by Agent 11 and Agent 17 on 2026-12-02 (not re-run by me) | EV-001 header; TN-001 §7 |
| `pip install -e projects/robottrust` installs a working `robottrust` 0.1.0 | observed (this task, 2026-12-02, venv in /tmp) | `robottrust --version` output |
| Verify example output | observed (this task) | `publications/social/demo-script.md` run log |
| `keygen` refuses inside a git tree | observed (README transcript) | `projects/robottrust/README.md` step 1 |
| Limitations table | observed by Agent 11 | EV-001 findings table |
| F1 fix and regression tests | observed | formal argument F1; EV1-01, EV1-02 |
| RT-H001 not falsified (as scoped) | observed outcome; G4 pending | EV-002 condition 2 |

## Open questions for the founder

1. The release needs a security contact. Which address should go in `[SECURITY_CONTACT]`?
2. Should the release go out with defaults unchanged (relying on the "always pass `--strict`" warning), or wait for strict-by-default (EV1-04)? I recommend waiting. A release whose main README example needs a warning to be safe invites copy-paste misuse.
3. Should the tag live in the lab monorepo, or should RobotTrust get its own repository before v0.1.0?
