# RobotTrust Core

Authenticated software-release verification for robot software artifacts. Research prototype — **not** remote attestation, not a certification, not a safety guarantee.

**Status (2026-12-03): v0.1.2, research release candidate, not for production.** Implements `docs/manifest-spec.md` (draft v1) plus machine identity statements. Reviewed independently in EV-001, EV-003 and EV-005 (commit 75bccfa); the EV5-01 fix was re-checked separately (EV-005 addendum). 445 tests pass, 1 skipped, 25 expected failures (each one an open finding), observed in the cloud workspace (`python3 -m pytest -q`). No claim about RT-H001 is made here: the official RT-E001 run belongs to its own harness. Earlier RobotTrust work (Lab 01 hashing, Ed25519 identity demo, manifest exploration) was recorded as living on the founder's machine. Import it before building on it, so that history stays visible.

## v0.1 scope (Day 001, Hour 02)
1. SHA-256 fingerprint of an artifact (streamed/incremental)
2. Release manifest: relative path, size, digest per artifact
3. Ed25519 key generation (private key 0600, outside repo)
4. Sign canonical manifest bytes
5. Verify signature against configured trusted public key(s)
6. Verify actual artifact digests and sizes
7. Structured verification result with reason codes
8. Reject modification, path traversal, malformed input
9. CLI: `robottrust keygen | manifest create | manifest sign | verify`
10. Docs, tests, RT-E001 harness

Use `cryptography` (pyca) for primitives; no hand-rolled cryptography. Canonical serialization must be specified exactly in `docs/manifest-spec.md` before signing code is written.

## Usage

Install for development: `pip install -e projects/robottrust`. That provides the `robottrust` command. Without installing, run `PYTHONPATH=src python3 -m robottrust.cli ...` from this directory.

The transcript below was run on 2026-12-01 in the cloud workspace with a throwaway key and a two-file release (`config/params.yaml` = `rate: 10\n`, empty `share/nav/.keep`). The output is real. Long lines are wrapped, and the scratch home directory is shown as `~`. Your key_id will differ, because every keygen makes a new key.

**1. Generate a signing key.** This writes `~/.kav/keys/NAME.key` (PKCS#8 PEM, mode 0600) and `NAME.pub` (64 hex characters). It refuses to overwrite either file, and it refuses to write inside a git working tree unless you pass `--allow-in-repo`. It never prints the private key.

```
$ robottrust keygen
key_id: d7d76a28c589b86cb3cdff64b1a0723201f09e6d84f3fb3210bd68cafad4857b
public_key: b11d7242a51f9ed48632cd2abe5f945fae33befa2cd1e76657421a3b2b232439
private_key_file: ~/.kav/keys/robottrust-signing.key  (mode 0600; never share or commit it)
public_key_file: ~/.kav/keys/robottrust-signing.pub

$ cd /home/claude/kav-research && robottrust keygen --out-dir keys        # exit 1
robottrust: error: refusing to write a private key inside the git working tree /home/claude/kav-research (AGENTS.md section 4); choose another --out-dir or pass --allow-in-repo
```

**2. Build the verifier's trust root** from public keys. This is a convenience command. On a real verifier, the trust root must reach the machine out-of-band (spec §6.2).

```
$ robottrust trust-root ~/.kav/keys/robottrust-signing.pub --label "Example publisher" -o trust-root.json
trust_root: trust-root.json (1 key(s))
  d7d76a28c589b86cb3cdff64b1a0723201f09e6d84f3fb3210bd68cafad4857b  Example publisher
```

**3. Create and sign the manifest.** Keep the manifest and signature outside the release directory.

```
$ robottrust manifest create release --release-id example-nav-stack --sequence 3 \
      --version 0.3.0 --publisher-key ~/.kav/keys/robottrust-signing.pub
manifest: robottrust-manifest.json (2 artifacts, 473 bytes)

$ robottrust manifest sign robottrust-manifest.json --key ~/.kav/keys/robottrust-signing.key
signature: robottrust-manifest.json.sig
key_id: d7d76a28c589b86cb3cdff64b1a0723201f09e6d84f3fb3210bd68cafad4857b
```

**4. Verify.** The command prints one spec §7.3 JSON object and exits 0 (ACCEPT), 1 (REJECT) or 2 (usage error, no verdict).

```
$ robottrust verify release --manifest robottrust-manifest.json \
      --signature robottrust-manifest.json.sig --trust-root trust-root.json
{"detail": "all checks passed", "key_id": "d7d76a28…857b", "key_label": "Example publisher",
 "manifest_sha256": "41a77fc7…98ef", "path": null, "reason": "OK",
 "release_id": "example-nav-stack", "release_seq": 3, "verdict": "ACCEPT"}
# exit 0

$ printf 'rate: 99\n' > release/config/params.yaml               # tamper, same length
$ robottrust verify release --manifest robottrust-manifest.json \
      --signature robottrust-manifest.json.sig --trust-root trust-root.json
{"detail": "SHA-256 differs from manifest", ..., "path": "config/params.yaml",
 "reason": "ARTIFACT_DIGEST_MISMATCH", ..., "verdict": "REJECT"}
# exit 1

$ robottrust verify release ... --release-id example-nav-stack --min-sequence 4   # (file restored)
{"detail": "release_seq 3 < minimum 4", ..., "reason": "ROLLBACK_DETECTED", ..., "verdict": "REJECT"}
# exit 1

$ robottrust verify release ... --min-sequence 4
robottrust verify: usage error: min_release_seq requires expected_release_id
# exit 2
```

| Command | Arguments | Exit codes |
|---|---|---|
| `keygen` | `[--out-dir DIR]` (default `~/.kav/keys`) `[--name NAME]` (default `robottrust-signing`) `[--allow-in-repo]` | 0 ok · 1 refused · 2 usage |
| `trust-root` | `PUB... [--label L ...] [-o trust-root.json] [--force]` | 0 · 1 · 2 |
| `manifest create` | `RELEASE_DIR --release-id ID --sequence N --version V --publisher-key PUB [--created T] [-o robottrust-manifest.json] [--force]` | 0 · 1 · 2 |
| `manifest sign` | `MANIFEST --key PRIVATE [-o MANIFEST.sig] [--force]` | 0 · 1 · 2 |
| `verify` | `RELEASE_DIR --manifest M --signature S --trust-root T [--release-id ID] [--min-sequence N] [--allow-unlisted]` | 0 ACCEPT · 1 REJECT (any reason code, including `IO_ERROR`) · 2 usage/internal |

How the flags map to the spec: `--sequence` → `release_seq`, `--version` → `release_version`, and `--created` → `created` (default: now, UTC). On `verify`, `--release-id` → `expected_release_id`, and `--min-sequence` → `min_release_seq`, which requires `--release-id` (§7). Output files are never overwritten without `--force`.

**What ACCEPT means.** The listed files, as read during verification, match a manifest signed by a key in *this* trust root. That covers C2 and C3 only. It is not remote attestation, says nothing about what is running, does not prove freshness unless you pass `--min-sequence`, and does not mean the software is safe.

## Changes in v0.1.2 (2026-12-03)

- **More published keys refused (EV-003 EV3-06, F-001).** The denylist now also holds the two RFC 8032 §7.2 keys and the sign-flipped encoding (−A) of every listed key: 14 encodings in all. This is **hygiene against copy-pasting documentation keys, not a security control**: no list of published keys can be complete. Only trust keys made with `robottrust keygen` whose `key_id` you confirmed out of band.
- **`strict` must be a real boolean (EV3-01).** `strict=None`, `0` or `""` used to switch the added-file check off silently; the library now refuses any non-boolean with a usage error.
- Measured in pre-registered experiment RT-E003 (`experiments/RT-E003/`).
- **Machine identity statements (Mission 001).** `robottrust.identity` signs and verifies "I am machine X, and this is my key" with the same trust root and signature format. The trust-root `label` of a machine's key must equal its `machine_id`. Each machine label must be unique in the trust root (EV5-12). Use a separate trust root for machines and for release publishers (no key roles yet, EV5-02). Library only for now. A static statement does **not** prove freshness: it verifies again if replayed. Since v0.1.3, `robottrust.challenge` adds challenge-response: the verifier issues a single-use, expiring 256-bit nonce and the robot signs an answer bound to that nonce and verifier (pre-registered test RT-E005). Real-time relay of a live challenge is not addressed.
- **One threat model:** `docs/threat-model.md`.

## Changes in v0.1.1 (2026-12-02)

- **Strict by default (EV-001 EV1-04).** `verify` now rejects any file in the release directory that the manifest does not list (`UNLISTED_FILE`). `--strict` is kept and is a no-op; `--allow-unlisted` (library: `strict=False`) is the explicit opt-out.
- **Published test keys refused (EV1-08).** A trust root containing any RFC 8032 §7.1 test public key is `TRUST_ROOT_INVALID`, and `robottrust trust-root` refuses to write one.
- Measured in pre-registered experiment RT-E002 (`experiments/RT-E002/`).
