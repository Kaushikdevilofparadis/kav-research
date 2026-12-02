> **Out of date since v0.1.1 (2026-12-02):** strict is now the default, so step 10 rejects without `--strict`. Re-record before use.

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
> The video may be recorded for practice, but it must not be uploaded or attached to any post before G1.

# RobotTrust v0.1: 75-second terminal demo

**Verified 2026-12-02 (observed).** Agent 18 ran every on-camera command below, exactly as written, in a fresh `mktemp -d` directory under `/tmp` (outside any git tree). Two routes were run, with identical verdicts and reason codes:
- the installed entry point (`pip install -e projects/robottrust` into a throwaway venv)
- `PYTHONPATH=projects/robottrust/src python3 -m robottrust.cli` (wrapped in a shell function named `robottrust`)

The output shown is real and trimmed. Long hex values are shortened with `…`, and `key_id`, `key_label` and `manifest_sha256` are dropped from the JSON lines. Your key ID and hashes will differ, because every keygen makes a new key. Private keys were written only to the temp directory and never printed.

## Off-camera setup (not recorded)

```bash
cd "$(mktemp -d)"                       # must be outside any git working tree
python3 -m pip install -e /path/to/kav-research/projects/robottrust
# or, without installing:
# robottrust() { PYTHONPATH=/path/to/kav-research/projects/robottrust/src python3 -m robottrust.cli "$@"; }

# a tiny ROS 2-style release: one params file, one node, one ament index marker
mkdir -p release/config release/lib/demo_nav release/share/ament_index/resource_index/packages
printf 'controller_server:\n  max_vel_x: 0.5\n' > release/config/nav2_params.yaml
printf '#!/bin/sh\necho controller\n' > release/lib/demo_nav/controller_node
chmod +x release/lib/demo_nav/controller_node
touch release/share/ament_index/resource_index/packages/demo_nav
clear
```

Terminal: font size ≥ 18, 100 columns, so the JSON verdict lines wrap rather than run off-screen. Pre-type each command or paste it; do not type live.

## On camera

| # | Time | Command (exact) | Trimmed real output | Say |
|---|---|---|---|---|
| 0 | 0:00–0:08 | *(show `tree release`, optional)* | — | "This is a tiny ROS 2-style release: a params file with a velocity limit, a node, and an index marker. I want to know whether what's on disk is what the publisher signed." |
| 1 | 0:08–0:15 | `robottrust keygen --out-dir keys --name demo` | `key_id: 8b3ee0df…43c690`<br>`private_key_file: keys/demo.key  (mode 0600; never share or commit it)` | "First, a publisher signing key. Ed25519. The private key never gets printed." |
| 2 | 0:15–0:20 | `robottrust trust-root keys/demo.pub --label "Demo publisher" -o trust-root.json` | `trust_root: trust-root.json (1 key(s))` | "The verifier trusts only this public key. On a real robot, that file has to arrive out of band." |
| 3 | 0:20–0:27 | `robottrust manifest create release --release-id demo-nav --sequence 1 --version 0.1.0 --publisher-key keys/demo.pub -o manifest.json` | `manifest: manifest.json (3 artifacts, 631 bytes)` | "The manifest lists every file's path, size and SHA-256." |
| 4 | 0:27–0:32 | `robottrust manifest sign manifest.json --key keys/demo.key` | `signature: manifest.json.sig` | "Then we sign it. The signature is what an attacker can't recompute. A bare hash, they can." |
| 5 | 0:32–0:38 | `robottrust verify release --manifest manifest.json --signature manifest.json.sig --trust-root trust-root.json` | `{"detail": "all checks passed", …, "reason": "OK", "release_id": "demo-nav", "release_seq": 1, "verdict": "ACCEPT"}` | "Untouched release: ACCEPT." |
| 6 | 0:38–0:42 | `sed -i 's/max_vel_x: 0.5/max_vel_x: 2.5/' release/config/nav2_params.yaml` | *(none)* | "Now change the speed limit from 0.5 to 2.5. Same file size." |
| 7 | 0:42–0:48 | `robottrust verify release --manifest manifest.json --signature manifest.json.sig --trust-root trust-root.json` | `{"detail": "SHA-256 differs from manifest", …, "path": "config/nav2_params.yaml", "reason": "ARTIFACT_DIGEST_MISMATCH", …, "verdict": "REJECT"}` | "Rejected, and it names the file." |
| 8 | 0:48–0:52 | `sed -i 's/max_vel_x: 2.5/max_vel_x: 0.5/' release/config/nav2_params.yaml` | *(none)* | "Put it back." |
| 9 | 0:52–0:56 | `cp release/lib/demo_nav/controller_node release/lib/demo_nav/extra_node` | *(none)* | "Now the failure I want you to see. I add a file the manifest doesn't list." |
| 10 | 0:56–1:04 | `robottrust verify release --manifest manifest.json --signature manifest.json.sig --trust-root trust-root.json` | `{"detail": "all checks passed", …, "path": null, "reason": "OK", …, "verdict": "ACCEPT"}` | "Default mode says ACCEPT. It only checks listed files. In ROS 2, tools find packages by scanning directories, so an extra node here can matter. Our review rated this high." |
| 11 | 1:04–1:10 | `robottrust verify release --manifest manifest.json --signature manifest.json.sig --trust-root trust-root.json --strict` | `{"detail": "entry not listed in manifest", …, "path": "lib/demo_nav/extra_node", "reason": "UNLISTED_FILE", …, "verdict": "REJECT"}` | "With --strict it's rejected. Strict isn't the default yet. That's an open finding, EV1-04." |
| 12 | 1:10–1:18 | *(end card: `[REPO_URL]`, `[NOTE_URL]`)* | — | "What this doesn't do: no replay protection, no check of what actually runs, and it isn't attestation. It's a small subset of TUF, built to learn from. The limits are in the note." |

Exit codes observed: steps 1–5 and 6, 8, 9 exit 0. Step 7 exits 1. Step 10 exits 0. Step 11 exits 1.

## Full run log (installed entry point, 2026-12-02; only JSON hex values shortened)

```
$ robottrust keygen --out-dir keys --name demo
key_id: 8b3ee0df6a08f258067f379493a7896aca6f81ab38d88487afb0bf6b4e43c690
public_key: 6c38b59c6a249d197144363fdedb4b4aa96ae01e803ff26c662979ad74812120
private_key_file: keys/demo.key  (mode 0600; never share or commit it)
public_key_file: keys/demo.pub
[exit 0]
$ robottrust trust-root keys/demo.pub --label "Demo publisher" -o trust-root.json
trust_root: trust-root.json (1 key(s))
  8b3ee0df6a08f258067f379493a7896aca6f81ab38d88487afb0bf6b4e43c690  Demo publisher
[exit 0]
$ robottrust manifest create release --release-id demo-nav --sequence 1 --version 0.1.0 --publisher-key keys/demo.pub -o manifest.json
manifest: manifest.json (3 artifacts, 631 bytes)
[exit 0]
$ robottrust manifest sign manifest.json --key keys/demo.key
signature: manifest.json.sig
key_id: 8b3ee0df6a08f258067f379493a7896aca6f81ab38d88487afb0bf6b4e43c690
[exit 0]
$ robottrust verify release --manifest manifest.json --signature manifest.json.sig --trust-root trust-root.json
{"detail": "all checks passed", "key_id": "8b3ee0df…43c690", "key_label": "Demo publisher", "manifest_sha256": "65d8901a…3f4ec9", "path": null, "reason": "OK", "release_id": "demo-nav", "release_seq": 1, "verdict": "ACCEPT"}
[exit 0]
$ sed -i 's/max_vel_x: 0.5/max_vel_x: 2.5/' release/config/nav2_params.yaml
[exit 0]
$ robottrust verify release --manifest manifest.json --signature manifest.json.sig --trust-root trust-root.json
{"detail": "SHA-256 differs from manifest", "key_id": "8b3ee0df…43c690", "key_label": "Demo publisher", "manifest_sha256": "65d8901a…3f4ec9", "path": "config/nav2_params.yaml", "reason": "ARTIFACT_DIGEST_MISMATCH", "release_id": "demo-nav", "release_seq": 1, "verdict": "REJECT"}
[exit 1]
$ sed -i 's/max_vel_x: 2.5/max_vel_x: 0.5/' release/config/nav2_params.yaml
[exit 0]
$ cp release/lib/demo_nav/controller_node release/lib/demo_nav/extra_node
[exit 0]
$ robottrust verify release --manifest manifest.json --signature manifest.json.sig --trust-root trust-root.json
{"detail": "all checks passed", "key_id": "8b3ee0df…43c690", "key_label": "Demo publisher", "manifest_sha256": "65d8901a…3f4ec9", "path": null, "reason": "OK", "release_id": "demo-nav", "release_seq": 1, "verdict": "ACCEPT"}
[exit 0]
$ robottrust verify release --manifest manifest.json --signature manifest.json.sig --trust-root trust-root.json --strict
{"detail": "entry not listed in manifest", "key_id": "8b3ee0df…43c690", "key_label": "Demo publisher", "manifest_sha256": "65d8901a…3f4ec9", "path": "lib/demo_nav/extra_node", "reason": "UNLISTED_FILE", "release_id": "demo-nav", "release_seq": 1, "verdict": "REJECT"}
[exit 1]
```

The `[exit N]` lines come from the verification wrapper, not the CLI. Only the JSON hex values were shortened. The `PYTHONPATH … python3 -m robottrust.cli` route (run separately, key `073a523d…6dac0`) gave the same verdicts, reasons and exit codes.

## Claims and evidence

| Claim | Label | Evidence |
|---|---|---|
| Every on-camera command runs as written and gives the verdicts shown | observed | This task's runs, 2026-12-02, in `/tmp/rt-demo.*` and `/tmp/rt-demo2.*` (temp dirs, not in repo) |
| Default mode accepts an unlisted file; `--strict` rejects it | observed (here); rated high | EV-001 EV1-04 |
| ROS 2 tooling discovers packages by directory scanning | as stated in EV-001 EV1-04; not independently checked by me | EV-001 |
| No replay protection, no runtime check, not attestation | observed / established | EV-001 EV1-06, EV1-07; TN-001 §2.4 |
| Single-key TUF subset | established | L-010, L-011 |

## Open questions for the founder

1. The demo edits a file that is listed and then adds one that is not. Should it also show replay (sign `--sequence 2`, then verify the old manifest)? That adds about 15 seconds and makes the "no freshness" point concrete.
2. Record with the installed entry point (cleaner on screen) or with `python3 -m robottrust.cli` (no install step for viewers)?
