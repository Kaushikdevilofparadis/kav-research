---
task: H3-infrastructure
agent: "10"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H3-infrastructure: making RobotTrust reproducible in CI

## What changed

| File | Change |
|---|---|
| `projects/robottrust/pyproject.toml` | Finalised the packaging. Name `robottrust` 0.1.0, src layout, runtime dependency `cryptography>=42` only, `dev = ["pytest>=8"]`, console script `robottrust = robottrust.cli:main`, `readme`, and pytest `testpaths = ["tests"]`. The licence is set to `LicenseRef-KAV-Unlicensed-Pending-ADR-0002`, with a comment. ADR-0002 (Apache-2.0) is still **proposed**, so the field matches the root `LICENSE` placeholder ("all rights reserved") and does not assert Apache-2.0. The SPDX string form needs `setuptools>=77`, so the build requirement moved from `>=68` to `>=77`. |
| `.github/workflows/ci.yml` | The existing `test` job (kavos) is unchanged. I added a `robottrust` job on Python 3.11 and 3.13. Its steps: install `projects/robottrust[dev]`, print the environment (Python, HEAD, `pip freeze`), `robottrust --help`, the full `pytest -q -rsx` in `projects/robottrust` (which collects `tests/adversarial/` automatically), RT-E001 with `--out $RUNNER_TEMP/...`, a summary check, `tests/test_repo_hygiene.py`, and an upload of the scratch results JSON. The summary check fails unless locked rows passed = total, `all_rows_passed`, `falsifying_scenarios` is empty, and `outcome_fingerprint` equals the value recorded in RT-E001.md. Actions are pinned to major versions (`checkout@v4`, `setup-python@v5`, `upload-artifact@v4`). The workflow keeps `permissions: contents: read`, sets `persist-credentials: false` on checkout, and uses no secrets. |
| `README.md` | New "Reproduce (tests + RT-E001)" section with the exact commands, plus "Environment capture for experiments", a manual stand-in for `kav env`, which does not exist. |
| `.gitignore` | Added `venv/`, `experiments/**/scratch/`, `experiments/**/*.tmp.json`, `.tox/`, `.coverage` and `htmlcov/`. `experiments/RT-E001/results.json` and `results-run2.json` are **not** ignored (checked with `git check-ignore`). |

I changed no library code and no tests, and I did not modify or weaken any test.

## Commands run and observed results (2026-12-01, cloud workspace)

pip could reach the package index, so I did not need the PYTHONPATH fallback.

```bash
cd /home/claude/kav-research
python3 -m venv /tmp/rt-venv                                   # Python 3.13.18
/tmp/rt-venv/bin/pip install -e "projects/robottrust[dev]"     # OK: robottrust 0.1.0, cryptography 50.0.2, pytest 9.2.0
/tmp/rt-venv/bin/pip install -e ".[dev]"                       # OK: kavos 0.1.0, PyYAML 6.0.4
export PATH=/tmp/rt-venv/bin:$PATH
robottrust --help                                              # exit 0; subcommands keygen, trust-root, manifest, verify
robottrust --version                                           # robottrust 0.1.0
(cd projects/robottrust && python -m pytest -q -rsx)           # see note below
python -m pytest -q                                            # 19 passed (root tests incl. repo hygiene)
kav validate                                                   # registry ok: 20 agents; prompts in sync; graph ok: day001.yaml (20 tasks); exit 0
python experiments/RT-E001/run_experiment.py --out /tmp/rt-e001-local.json
    # 12 rows PASS; "locked rows passed: 11/11; falsifying: none;
    #  outcome_fingerprint: 068f9bd13cebcec17ef231fe51ca75c43eddbf0c70376ea6052fa41b78191513"; exit 0
python -m pytest -q tests/test_repo_hygiene.py                 # 2 passed
kav run tasks/day001.yaml --provider mock                      # exit 2 (accepted by CI: approval gates pending)
```

The CI summary-check script ran locally against `/tmp/rt-e001-local.json` and printed `11 11 True`, exit 0. The workflow parses as YAML with jobs `['test', 'robottrust']`.

I repeated the RobotTrust steps on **Python 3.11.18** in `/tmp/rt-venv311`: install OK, `robottrust 0.1.0`, `368 passed, 1 skipped, 8 xfailed`, RT-E001 exit 0 with 11/11 and the same fingerprint, and hygiene 2 passed.

**The RobotTrust test count moved while I worked, because Agent 11 was adding files to `tests/adversarial/` at the same time.** I observed these runs in sequence:
1. `323 passed, 1 skipped, 1 xfailed`
2. **`1 failed, 360 passed, 1 skipped, 1 xfailed`**. `test_adv_canonical.py` had just appeared. An immediate re-run gave
3. `361 passed, 1 skipped, 1 xfailed`, and later (py3.11)
4. `368 passed, 1 skipped, 8 xfailed`.

I did not capture the identity of the single failure. Most likely it caught a test file mid-write, but I did not verify that. The skip is `test_verify.py:445` ("root ignores file permissions"). The xfails are Agent 11's documented findings, for example EV1-03: "mixed-order keys pass the trust-root check". CI runs with `-rsx`, so skips and xfails stay visible in the log.

I did not overwrite `experiments/RT-E001/results.json`. All runs wrote to `/tmp`. The mock dry-run created `runs/20261201T163834Z-day001/`, a git-ignored scratch run of mine, and I deleted it afterwards. Nothing was committed.

**I did not run CI on GitHub.** The workflow is verified only by running its steps locally.

## Claims and evidence

| Claim | Label | Evidence |
|---|---|---|
| A fresh venv installs both packages and `robottrust --help` works (py3.13 and py3.11) | observed | commands above |
| RT-E001 reproduces 11/11 locked rows with fingerprint `068f9bd1…191513` on py3.13 and py3.11, cryptography 50.0.2 (the original run used 50.0.1) | observed | `/tmp/rt-e001-local.json`, `/tmp/rt-e001-py311.json` (scratch, not tracked) |
| The new CI job will pass on GitHub-hosted runners | prediction | not run on GitHub |
| **A fresh clone of current HEAD (`41e2451`) does NOT reproduce any of this** | observed | `git status`: `projects/robottrust/src/`, `tests/`, `pyproject.toml`, `experiments/RT-E001/` and `experiments/fixtures/` are untracked |
| `test_repo_hygiene.py` does not scan untracked files, because it uses `git ls-files` while a `.git` directory exists | observed | `tests/test_repo_hygiene.py` source; the new RobotTrust code is untracked |
| `setuptools>=77` is needed for the SPDX string `license` | established | PEP 639; setuptools 77 changelog. UNVERIFIED by me against the changelog text. The install itself succeeded with the build-isolated setuptools. |

## Open questions for the founder

1. **Commit the RobotTrust work.** The library, tests, harness and fixture are all untracked. Until they are committed, "a fresh clone reproduces RT-E001" is false, and CI will fail: `projects/robottrust[dev]` cannot be installed from a clone. Which agent or human commits, and when?
2. **Licence (G5).** Approve ADR-0002? If you approve it, change `license` in `projects/robottrust/pyproject.toml` to `"Apache-2.0"` and replace the root `LICENSE`.
3. **Fingerprint pin in CI.** CI now fails if RT-E001's outcome fingerprint changes (any verdict or reason code). That is deliberately strict. Do you want this, or only the locked accept/reject rows enforced?
4. **xfail policy.** Agent 11's adversarial findings land as `xfail` (8 at last count). CI passes with them. Should any xfail become a hard failure before a release (for example EV1-03)?
5. **Concurrent edits.** One transient failure occurred while another agent was writing tests. Should agents work on branches so that CI and harness runs see a stable tree?
6. **`kav env`.** Should a real `kav env` subcommand be added to kavos? It would be orchestrator code, which this task did not touch.
