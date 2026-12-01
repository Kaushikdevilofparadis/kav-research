# RobotTrust Core

Authenticated software-release verification for robot software artifacts. Research prototype — **not** remote attestation, not a certification, not a safety guarantee.

**Status: not yet implemented in this repository.** Earlier RobotTrust work (Lab 01 hashing, Ed25519 identity demo, manifest exploration) lives on the founder's machine. Import it here before building on it, so prior work is preserved and its history is visible.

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
