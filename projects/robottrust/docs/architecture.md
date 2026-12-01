---
task: H2-architecture-spec
agent: "06"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# RobotTrust v0.1 — Architecture

Scope: **C2 artifact integrity and C3 release authenticity** for a directory of robot software artifacts (RT-H001). This is a research prototype. It is not remote attestation, not runtime integrity and not a safety guarantee. All formats and the verification order are normative in [`manifest-spec.md`](manifest-spec.md). This document explains how the parts fit together.

## 1. Components

| # | Component | Responsibility | Inputs → outputs | Holds secrets? |
|---|---|---|---|---|
| 1 | **fingerprint** | Streaming SHA-256 of one already-opened file handle, returning (digest, byte count) | fd → (hex digest, n) | No |
| 2 | **manifest builder** | Walk an artifact directory, reject symlinks, special files and paths that fail spec §3, fingerprint every regular file, sort by path bytes, emit canonical KAV-C14N-1 bytes | dir + release_id/seq/version + publisher key_id → `robottrust-manifest.json` | No |
| 3 | **signer** | Re-validate the manifest (spec V6–V12), check that `publisher_key_id` is its own key, sign `prefix ‖ bytes` with Ed25519, write the 202-byte `.sig` | manifest + private key → `.sig` | **Yes.** Private key only |
| 4 | **trust store** | Load and validate `trust-root.json`, recompute key_ids, look up a key by key_id. Read-only | file → {key_id → (pubkey, label)} | No (public keys) |
| 5 | **verifier** | A pure decision procedure, spec §7 V1–V19. Returns one structured result and does no I/O beyond reads | trust root, manifest, sig, artifact root, options → result | No |
| 6 | **CLI** | `robottrust keygen`, `manifest create`, `manifest sign`, `verify`. Argument parsing, file paths, exit codes 0/1/2, JSON output. No security logic of its own | — | Passes the key path to the signer |

Primitives come from pyca `cryptography` (SHA-256 also from `hashlib`). There is no hand-rolled cryptography. `keygen` writes the private key with mode 0600 to `~/.kav/keys/` by default, outside the repository (ADR-0004), and prints the raw public key hex and its key_id for out-of-band distribution.

**Dependency rule:** the verifier depends on fingerprint and trust store only. It MUST NOT import the builder or signer, so a verifier-only build carries no signing code. The builder and the verifier share the path validator and canonical serializer. A bug there would affect both sides together, so cross-implementation test vectors are required (see Open questions in the run summary).

## 2. Trust boundaries

| Boundary | Inside (trusted) | Outside (untrusted) | What crosses it |
|---|---|---|---|
| **TB1 Publisher signing environment** | private key, signer | everything else | only the `.sig` and manifest go out |
| **TB2 Distribution channel** (network, USB, mirror, storage) | — (fully attacker-controlled under RT-H001) | artifacts, manifest, sig | all release data |
| **TB3 Verifier host configuration** | verifier code, trust-root file, `expected_release_id` / `min_release_seq` options | — | public keys, provisioned **out-of-band** |
| **TB4 Artifact root on the verifier host** | — | file contents, names and types (symlinks, FIFOs) | read-only via no-follow opens |

Everything the verifier reads from TB2/TB4 is hostile until spec V5 (signature) and V17 (digests) pass. The trust root is the single point of trust. If an attacker can write it, they can pass any release, and v0.1 cannot detect that. **Verify-then-use gap:** an `OK` covers the bytes read during verification. If the consumer re-opens the files later, an attacker with write access to TB4 can swap them in between. Consumers should install from a location the attacker cannot write, or verify a copy they then own. Closing this gap properly belongs to C5 and is out of scope.

## 3. Data flow

```mermaid
flowchart LR
  subgraph TB1["TB1 Publisher signing environment"]
    K[(Ed25519 private key<br/>0600, outside repo)]
    B[manifest builder] -->|canonical bytes| M1[robottrust-manifest.json]
    M1 --> S[signer]
    K --> S
    S --> SIG1[manifest.json.sig]
    F1[fingerprint] --> B
    A1[(artifact dir)] --> F1
  end

  subgraph TB2["TB2 Distribution channel (untrusted)"]
    T[artifacts + manifest + sig]
  end

  subgraph TB3["TB3 Verifier host (trusted config)"]
    TR[(trust-root.json<br/>out-of-band)] --> TS[trust store]
    OPT[options: strict,<br/>expected_release_id,<br/>min_release_seq] --> V
    TS --> V[verifier V1–V19]
    F2[fingerprint] --> V
    V --> R{{result JSON<br/>ACCEPT / REJECT + reason}}
  end

  subgraph TB4["TB4 Artifact root (untrusted contents)"]
    A2[(received artifacts)]
  end

  A1 --> T
  M1 --> T
  SIG1 --> T
  T --> A2
  T -->|manifest, sig| V
  A2 -->|no-follow opens| F2
  PUB[public key + key_id] -. out-of-band .-> TR
  K -. derive .-> PUB
```

Verification order (spec §7): trust root → manifest size → signature file → key lookup → **signature check** → strict parse → schema → fields → paths → collisions → sort → canonical equality → key_id binding → release_id → rollback floor → per-artifact open/size/digest → strict-mode walk → OK.

## 4. Failure behaviour

- **Fail closed, everywhere.** The verifier returns `ACCEPT` only on `OK`. Every exception, OS error or unmapped condition is `IO_ERROR`, which is a reject. There is no "warn" mode, no "skip missing", and no flag that downgrades a reject.
- **First failure wins.** The reason code is deterministic for a given input, so independent implementations and RT-E001 can compare codes exactly.
- **No trust-on-first-use, no fallback.** A missing or empty trust root is `TRUST_ROOT_MISSING`. A key_id that is not configured is `KEY_UNTRUSTED`. The verifier never tries "any trusted key".
- **Bounded work before authentication.** Before V5 the verifier reads at most 8 MiB + 1 bytes of manifest and 202 bytes of signature, and evaluates one regex. It parses no JSON from an unauthenticated source except the locally trusted trust root.
- **Builder and signer refuse rather than repair.** An unsafe path, a symlink, a special file or a non-portable name in the source tree aborts manifest creation with a non-zero exit. The builder never silently skips files.
- **Signer safety.** The signer refuses non-canonical manifests and manifests naming a different `publisher_key_id`. It never prints or logs private key material.

## 5. Deferred features (not in v0.1)

| Feature | Why deferred |
|---|---|
| Automatic rollback/freshness (verifier state store, timestamps, TUF-style timestamp/snapshot roles) | RT-H001 is scoped to C2+C3. Test 10 (replay) is *expected* to pass in v0.1 and documents the limitation. Only a manual `min_release_seq` floor is provided. |
| Key rotation, revocation, expiry (C6) | No hypothesis covers it yet. Per ADR-0004, revocation means removing a key from the trust root by hand. |
| Threshold / multi-signature manifests, delegated roles | No requirement. Adds format and policy complexity before the single-key case is tested. |
| Transparency log (e.g. Sigstore Rekor), keyless signing | External dependency and a different trust model. Worth a separate hypothesis. |
| Build provenance (in-toto / SLSA attestations) | Answers "how was it built", which is a different question from C2/C3. |
| Unicode, case-sensitive-only and Windows path support | Strict ASCII-portable paths remove normalization and aliasing ambiguity. Can be widened later with test vectors. |
| Full RFC 8785 (JCS) canonicalization | Not needed while manifests are integer- and ASCII-only. v1 bytes are designed to be JCS-identical, so migration is cheap. |
| Encrypted private keys, HSM/TPM-backed signing keys | v0.1 is a research prototype using throwaway or founder-held keys. Hardware keys belong to a later step. |
| Hardware-rooted / remote attestation (C4), runtime integrity (C5), authorization policy (C7) | Separate research programs. A software verifier verdict is not attestation. |
| ROS 2 package / container image formats | Directory-of-files is the smallest unit that tests RT-H001. Format adapters come after the core result. |
| Reporting all failures instead of the first | Optional diagnostic later. The first-failure code is the normative verdict. |

## 6. Claims and evidence

| Claim | Label | Evidence |
|---|---|---|
| The design achieves C2+C3 under the RT-H001 attacker model | hypothesis | To be tested by RT-E001 and reviewed by Agent 11 |
| Signature-before-parse reduces the unauthenticated parsing surface to one size check plus one regex | assumption (design argument) | spec §7 ordering. Needs adversarial review |
| A trust-root writer can defeat v0.1 | established consequence of the design | spec §6.2, §9 |
| A TOCTOU gap exists between verify and use | established consequence of the design | spec §7.1, §9 |
| pyca `cryptography` rejects Ed25519 signatures with S ≥ L | UNVERIFIED | Must be confirmed by a negative test vector before relying on it |

## 7. Open questions for the founder

See runs/day001-live/outputs/H2-architecture-spec.md.
