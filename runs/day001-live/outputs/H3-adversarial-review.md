---
task: H3-adversarial-review
agent: "11"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H3: Adversarial review of RobotTrust v0.1

Full evaluation: [`evaluations/EV-001-security-robottrust-v0.1.md`](../../../evaluations/EV-001-security-robottrust-v0.1.md). This file summarises it for the run record. I authored none of the reviewed code or documents. No library code was modified, and nothing was committed.

## What was done

- **Attack tests** in `projects/robottrust/tests/adversarial/`:
  - `test_adv_ed25519_keys.py`
  - `test_adv_canonical.py`
  - `test_adv_filesystem.py`
  - `test_adv_trust_policy.py`
  - `_ed25519_ref.py`: a test-only, independent Edwards25519 reference. It derives the torsion points from the group structure, models a mixed-order key holder, and provides a cofactored reference verifier.
- **Convention:** a test that demonstrates an unfixed weakness asserts the desired behaviour and is `xfail(strict=True)` with its finding id. Every xfail was re-run with `--runxfail` to confirm it fails at the intended assertion.
- **Off-repo:** a one-off comparison against libsodium's `crypto_core_ed25519_is_valid_point` (PyNaCl 1.6.2 in a `/tmp` venv, not a repository dependency).
- **External source:** the TUF spec v1.0.37 attack list, retrieved 2026-12-02.

**Observed run** (2026-12-02, `cd projects/robottrust && PYTHONPATH=src python3 -m pytest -q`):

| Suite | Result |
|---|---|
| Full suite | **371 passed, 1 skipped, 15 xfailed** |
| Pre-existing tests only | 306 passed, 1 skipped |
| Adversarial tests | 65 passed, 15 xfailed (stable over 4 runs) |

## Findings by severity

| Severity | IDs |
|---|---|
| Critical | none |
| High | **EV1-04**: default (non-strict) verification ACCEPTS attacker-added files, e.g. a ROS 2 package marker plus an executable node |
| Medium | **EV1-05** release-line and cross-publisher substitution (keys unscoped; accepted even with `--release-id`); **EV1-06** rollback by default, and freeze even with `--min-sequence`; **EV1-07** verify-to-execute gap (OK returned while the path already points at attacker content); **EV1-08** spec example trust root uses the published RFC 8032 TEST 1 key, accepted by the loader and CLI; **EV1-09** no revocation, expiry or threshold, fast-forward possible with a stolen key (partly theoretical) |
| Low | **EV1-03** mixed-order trust-root keys pass the check (no outsider forgery: 0/2 048; key holder can split cofactored and cofactorless verdicts); **EV1-10** mode, setuid and xattr not covered; **EV1-11** inode-based exemption of manifest and signature in strict mode; **EV1-14** trust-root file permissions unchecked; **EV1-16** overclaiming and stale docs |
| Info | **EV1-01/02** the hand-written point check is correct and load-bearing for all 8 small-order points (universal forgery without it); **EV1-12** 25 signed non-canonical manifest variants all rejected (V12 holds); **EV1-13** rule (c) not case-folded; **EV1-15** raw control characters in the library result (CLI escapes them); **EV1-17** symlink races, `/proc`, sparse, device files and mix-and-match all closed; **EV1-18** runtime compromise, case-insensitive FS and key dedication (theoretical) |

### Priority 1 answer: the hand-written Ed25519 key check

- The arithmetic is correct line by line.
- It agrees exactly with libsodium except on mixed-order points: 0 non-mixed disagreements in 20 000 random encodings.
- It rejects all 8 small-order points, their aliases, and all 38 encodings with y ≥ p.
- A mixed-order trusted key gave **no outsider forgery** with pyca/OpenSSL, either in testing or by argument (hypothesis). It only lets the key holder break cross-implementation determinism.
- **Recommendation:** keep the check and add no more hand-written arithmetic. Use libsodium either as a test-only oracle (preferred now) or as the runtime validator (if the founder accepts the dependency). Pin cofactorless verification in the spec and state that mixed-order keys are out of contract.

## Verdict

**accept-with-changes** as a C2/C3 research prototype for *listed* files under an honestly provisioned trust root. Before any G4 claim:

- fix or re-word EV1-04;
- re-word C3 as "some trusted key" and state "no freshness" (EV1-05, EV1-06);
- remove the published test key from the spec (EV1-08);
- keep the verify-to-execute gap out of every claim (EV1-07).

The exact wording changes are in EV-001's overclaiming check.

## Claims and evidence

| Claim | Label | Evidence |
|---|---|---|
| Test counts above | observed | pytest run 2026-12-02 |
| Point check correct; equal to libsodium except for mixed order | observed | `test_adv_ed25519_keys.py::test_ev1_01_*`; off-repo PyNaCl script (EV-001 claim 4) |
| Universal forgery for all 8 small-order keys without the check | observed | `test_ev1_02_*` |
| Mixed-order key: no outsider forgery | hypothesis (argument plus 0/2 048 empirical) | EV-001 EV1-03 |
| EV1-04 to EV1-08, EV1-10, EV1-11, EV1-14, EV1-15 reproduce | observed | strict-xfail tests named in EV-001 |
| TUF attack list | established | TUF spec v1.0.37 |
| ROS 2 discovers packages and plugins by directory scan | assumption, UNVERIFIED | EV-001 claim 17 |

## Open questions for the founder

1. Use PyNaCl as a test-only oracle or as a runtime dependency (EV1-03)?
2. Make strict the default now, or only narrow the claim (EV1-04)?
3. Make `--release-id` mandatory in the CLI (EV1-05)?
4. May a denylist of the RFC 8032 test *public* keys be stored (EV1-08)?
5. Should RT-E001 add scenarios for an added file, cross-publisher substitution and freeze, as recorded expected-accepts?
