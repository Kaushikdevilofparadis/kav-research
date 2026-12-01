---
adr: 0004
title: API credentials and signing keys never enter the repository
status: accepted-pending-founder
date: 2026-12-01
---

## Decision
- **API keys** come only from environment variables (`ANTHROPIC_API_KEY`), optionally loaded from a local `.env` that is git-ignored. `.env.example` documents names, never values. Logs record that a key was present, never the key.
- **Signing keys**: private keys are written with `0600` permissions outside the repository by default (`~/.kav/keys/`). Tests generate throwaway keys in temporary directories. `*.key`, `*.pem`, `*_private*` are git-ignored, and `tests/test_repo_hygiene.py` fails if any tracked file contains a PEM private-key header.
- **Release signing key** for public RobotTrust releases is a separate key from any development key, created by the founder on his own machine, never handled by an agent. Its public half is published in the repo and on the website.
- **Revocation** (v0.1): none beyond removing a key from the verifier's trust roots. Documented as a limitation.

## Founder action
Enable GitHub secret scanning and push protection when the repository is created.
