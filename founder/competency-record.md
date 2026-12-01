# Founder Competency Record

Maintained with Agent 20 (Founder Intelligence Tutor). Evidence = something the founder produced or explained unaided, not something he read.

Scale: 0 not met · 1 can recognise · 2 can explain with help · 3 can explain unaided · 4 can implement and debug · 5 can teach and critique

| Topic | Level | Evidence | Date | Gap / next step |
|---|---|---|---|---|
| Cryptographic hashing (Lab 01) | 2–3 (self-reported) | Lab 01 + exam, prior sessions; no artifact in repo | 2026-12-01 | Re-assess in writing: L-001 (`founder/lessons/L-001-verification-pipeline.md`) §1 + Ex. 2; Q1(c), Q2 |
| Binary data & file representation | ? | — | | L-001 (`founder/lessons/L-001-verification-pipeline.md`) §3.4, Ex. 2, Ex. 5; Q1(c) |
| Incremental hashing | ? | — | | L-001 (`founder/lessons/L-001-verification-pipeline.md`) §2.3 (`crypto.sha256_fd`); Q1(a)(b) |
| Public/private keys | ? | — | | L-001 (`founder/lessons/L-001-verification-pipeline.md`) §2.1–2.2, Ex. 1, Ex. 4; Q3 |
| Digital signatures (Ed25519) | 1–2 | Robot-001 signing demo, prior session | | L-001 (`founder/lessons/L-001-verification-pipeline.md`) §3.6, §5.1–5.2; Q7 (EUF-CMA in own words), Q10(a)(b) |
| Authenticated manifests | ? | — | | L-001 (`founder/lessons/L-001-verification-pipeline.md`) §2, §3 (full `verify_release` walk), Ex. 3; Q2, Q5, Q6 |
| Canonical serialization | 0 | — | | L-001 (`founder/lessons/L-001-verification-pipeline.md`) §2.4, §3.7 (V12), §4.1, Ex. 5; Q4 |
| Trust roots | ? | — | | L-001 (`founder/lessons/L-001-verification-pipeline.md`) §2.2, §3.2, §5.2 (F1), Ex. 7; Q3, Q10 |
| Threat modelling | ? | — | | Draft attacker model for RT-E001 yourself first; then L-001 (`founder/lessons/L-001-verification-pipeline.md`) §5, Ex. 3–4, Ex. 7C; Q6 (fail-open attack), Q7 |
| Scientific hypotheses & falsification | ? | — | | L-001 (`founder/lessons/L-001-verification-pipeline.md`) §5.3, Ex. 6; Q8 |
| Experimental reproducibility | ? | — | | Only partly covered: L-001 (`founder/lessons/L-001-verification-pipeline.md`) Q8(ii) (locked prediction). Needs a dedicated session on RT-E001 reproduction (fixture digest, outcome fingerprint) |
| Agent orchestration (kavos) | 0 | — | | Read `orchestrator/kavos/runner.py`, explain topological order + approval gates (not covered by L-001; needs its own lesson) |
| API execution & cost management | 0 | — | | Explain token budget enforcement (not covered by L-001; needs its own lesson) |
| Artifact verification vs remote attestation | ? | — | | L-001 (`founder/lessons/L-001-verification-pipeline.md`) §2.6, §3.10, §5.4; Q9 |

## Unresolved learning gaps
Recorded by the tutor after each assessment.

- 2026-12-02 (Agent 20): L-001 written; no assessment attempted yet, so **no level changed**. Answers to be written in `founder/assessments/L-001-attempt-1.md` without opening `founder/lessons/L-001-answer-key.md`. Levels will be updated only from that written work plus a short oral follow-up.
