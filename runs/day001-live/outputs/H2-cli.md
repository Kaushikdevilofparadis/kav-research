---
task: H2-cli
agent: "09"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H2-cli — RobotTrust command-line interface

A thin argparse CLI (standard library only) on top of the H2 library. It contains no cryptography and no verification logic of its own. Every security decision is a call into `crypto`, `manifest` or `verify`. The library was not modified.

## Files

| File | Change |
|---|---|
| `projects/robottrust/src/robottrust/cli.py` | **New.** `keygen`, `trust-root`, `manifest create`, `manifest sign`, `verify`, and `main()` |
| `projects/robottrust/tests/test_cli.py` | **New.** 58 tests (counting parametrized cases) |
| `projects/robottrust/pyproject.toml` | **New, minimal.** `[project.scripts] robottrust = "robottrust.cli:main"`, src layout, depends on `cryptography>=42`. Agent 10 finalises packaging |
| `projects/robottrust/README.md` | Status line replaced. Usage section added, built from a real transcript |

No new dependencies.

## Command surface (as built)

| Command | Arguments | Library call | Exit codes |
|---|---|---|---|
| `keygen` | `[--out-dir DIR=~/.kav/keys] [--name NAME=robottrust-signing] [--allow-in-repo]` | `crypto.generate_private_key`, `write_private_key` | 0 ok / 1 refused / 2 usage |
| `trust-root` *(added, see Q1)* | `PUB... [--label L]... [-o trust-root.json] [--force]` | output re-checked with `verify.load_trust_root` | 0 / 1 / 2 |
| `manifest create` | `RELEASE_DIR --release-id --sequence N --version V --publisher-key PUB [--created T] [-o robottrust-manifest.json] [--force]` | `manifest.build_manifest` | 0 / 1 / 2 |
| `manifest sign` | `MANIFEST --key PRIVATE [-o MANIFEST.sig] [--force]` | `manifest.sign_manifest` | 0 / 1 / 2 |
| `verify` | `RELEASE_DIR --manifest --signature --trust-root [--release-id ID] [--min-sequence N] [--strict]` | `verify.verify_release` | 0 ACCEPT / 1 REJECT / 2 usage or internal |

Where these differ from the task wording:

- **`verify --release-id`.** The task gave only `--min-sequence`. The spec (§7) says `min_release_seq` without `expected_release_id` is a usage error, so the CLI adds `--release-id` and exits 2 when `--min-sequence` is given without it.
- **Output format.** `verify` prints the spec §7.3 object (`verdict`, `reason`, `detail`, `path`, `key_id`, `key_label`, `release_id`, `release_seq`, `manifest_sha256`), not the task's `ok/reason/message/details`. The spec says it wins on conflicts. The two carry the same information: `verdict == "ACCEPT"` corresponds to ok, and `detail` to message.
- **`IO_ERROR` exits 1, not 2.** Spec §7 makes it a reject. Exit 2 is reserved for argparse errors, `UsageError` and exceptions raised in the CLI itself, outside the verifier.
- **Public key file format.** `.pub` is 64 lowercase hex characters plus LF, which is the raw key from spec §1. It is parsed with `crypto.public_key_from_hex`, so off-curve and low-order keys are refused (tested with the identity point).
- **`--sequence` and `--min-sequence`** accept plain digits only, so `+3`, `1_0`, ` 3`, `0` and `-1` are usage errors. Python's `int()` alone would accept the first three.
- **Overwrites.** Every output file is written with `O_EXCL|O_NOFOLLOW`. `--force` exists for the manifest, signature and trust root, but never for keys.

## Test results (observed)

```
cd /home/claude/kav-research/projects/robottrust && PYTHONPATH=src python3 -m pytest -q
306 passed, 1 skipped in 3.90s          # 248 library tests (unchanged) + 58 CLI tests
cd /home/claude/kav-research && python3 -m pytest -q tests
19 passed in 1.05s                      # includes repo secret-hygiene test
```

- The skip is the existing library test `test_unreadable_artifact_is_io_error`, because the workspace runs as uid 0.
- One iteration failed: the test used `--version -x`, and argparse reads `-x` as a flag, so it gave exit 2. That was a test bug. The value was changed to `_bad`, which is still invalid under the spec regex.
- Python 3.13.18, pytest 9.1.1, cryptography 50.0.1.

What `test_cli.py` covers:

- **keygen.** Private key mode 0600 and key directory 0700. The printed key_id matches the key on disk. The default directory is `$HOME/.kav/keys`. Refuses to overwrite, including when only the `.pub` exists, and then writes nothing. Refuses inside a git tree (`.git` as a directory or as a worktree file); `--allow-in-repo` overrides. Unsafe `--name` values are rejected. Neither stdout nor stderr contains the PEM body, the raw seed or `PRIVATE KEY`.
- **trust-root.** Round trip through `load_trust_root`. Identity-point key refused. Label count and label charset checked. Overwrite and `--force`.
- **manifest create.** Bytes identical to `build_manifest`. Sequence parsing. Invalid release_id, version and created refused with no output file. Symlink in the release refused. Missing directory and bad or PEM `.pub` input refused. Overwrite and `--force`. Warning when the output is inside the release directory.
- **manifest sign.** The `.sig` is 202 bytes. A wrong key is refused (key binding). A non-canonical manifest is refused. An invalid key file is refused without echoing its contents. Warning on a 0644 key. Overwrite and `--force`, and re-signing gives identical bytes because Ed25519 is deterministic.
- **verify.**
  - The end-to-end path keygen → trust-root → create → sign → verify gives ACCEPT and exit 0 (strict). A same-length tamper then gives `ARTIFACT_DIGEST_MISMATCH` and exit 1.
  - A tampered manifest gives `SIGNATURE_INVALID`.
  - `SIGNATURE_MISSING`, `MANIFEST_MISSING`, `TRUST_ROOT_MISSING`, `ARTIFACT_MISSING`, `ARTIFACT_SIZE_MISMATCH`, `KEY_UNTRUSTED`, `UNLISTED_FILE` (strict only), `RELEASE_MISMATCH`, `ROLLBACK_DETECTED` and `IO_ERROR` each give exit 1.
  - `--min-sequence` without `--release-id` gives exit 2 and no JSON. Six malformed command lines give exit 2. An injected CLI-side exception gives exit 2.
- **Real process.** `python -m robottrust.cli` runs the whole flow as a subprocess on the 25-file simulated ROS 2 fixture (`experiments/fixtures/generate_fixture.py`): ACCEPT, then a one-bit flip gives `ARTIFACT_DIGEST_MISMATCH` with exit 1.
- **Console script.** `pip install --no-deps --no-build-isolation projects/robottrust` into a throwaway venv, then `robottrust --version` printed `robottrust 0.1.0`. The venv and build artifacts were deleted afterwards.

**Hygiene.** No `*.key` or `*.pem` file exists in the repository. Tests use `tmp_path` and a temporary `$HOME`, so `~/.kav` was never created in the workspace's real home. The README transcript used a scratch `$HOME` under `/tmp`, which was deleted afterwards.

## Findings

- **C1: no library bug found** in the paths the CLI exercises. No xfail test was needed.
- **C2 (spec gap, same family as library F6).** A *directory* given as `--signature` or `--trust-root` gives `IO_ERROR`, not `SIGNATURE_MISSING` or `TRUST_ROOT_MISSING`. Observed by a manual run. It is still a reject (exit 1), so this is fail-closed. The spec only defines "absent".
- **C3.** `keygen` creates `~/.kav/keys` with mode 0700, but any missing parent such as `~/.kav` gets the umask default (observed 0755). The private key file is 0600 either way.
- **C4.** `keygen` checks for existing files before writing and then writes `.key` before `.pub`. If the `.pub` write fails because of a race, a `.key` without a `.pub` is left behind. That is safe, since nothing gets overwritten, but untidy.
- **C5.** The git-tree check looks for a `.git` entry in the output directory or any parent, after resolving symlinks. It does not run git, so a repository in an unusual layout (`GIT_DIR` elsewhere, a bare repo) is not detected. This guards against accidents; it is not a security control. `.gitignore` and the hygiene test remain the backstop.
- **C6.** `manifest sign` warns on a group- or world-accessible key file but still signs (unlike ssh, which refuses). See Q2.
- **C7.** The README quotes RobotTrust as "306 passed, 1 skipped". That number will go stale as tests are added. Agent 10 may prefer to point to CI.

## Claims and evidence

| Claim | Label | Evidence |
|---|---|---|
| The CLI and library pass 306 tests, with 1 skipped | observed | Command above, run 2026-12-01 in the cloud workspace |
| The CLI adds no crypto and no verification logic, and the library is unchanged | observed | `cli.py` imports and calls the library. No library file was edited in this task |
| keygen writes a 0600 private key, refuses overwrite and refuses in-repo output | observed | `test_keygen_*`. Manual run in the README transcript |
| No CLI output contains private key material | observed for the tested paths | `test_keygen_never_prints_private_key_material`, `test_manifest_sign_bad_key_file_does_not_echo_contents` |
| End-to-end accept, then tamper gives reject with exit 1 | observed | `test_end_to_end_accept_then_tamper_reject`, `test_module_entry_point_end_to_end_on_rt_e001_fixture`, README transcript |
| The README examples ran as written | observed | Transcript captured 2026-12-01. Paths and long lines trimmed as the README states |
| ACCEPT covers C2/C3 only, and is not attestation, runtime integrity, freshness or safety | established consequence of the spec | manifest-spec.md §9 |
| These results test or support RT-H001 | **not claimed** | The official RT-E001 harness is owned by Agent 12 |

## Open questions for the founder

1. **Extra `trust-root` command.** I added `robottrust trust-root PUB... -o trust-root.json` so the README example runs without hand-editing JSON. It makes the trust root easy to build on the publisher's machine, while spec §6.2 wants it provisioned out-of-band on the verifier. Keep it, rename it, or drop it?
2. **Loose key permissions.** Should `manifest sign` *refuse* a private key file readable by group or others, as ssh does, instead of warning?
3. **Exit code for `IO_ERROR`.** I followed the spec: `IO_ERROR` is a reject, exit 1. Do you want automation to be able to tell "environment broken" from "release rejected", for example by exiting 3 on `IO_ERROR`? That would need a spec change.
4. **JSON field names.** The task said `ok/reason/message/details`, and the spec §7.3 says `verdict/reason/detail/...`. I followed the spec. Confirm, or ask Agent 06 to change the spec.
5. **Public key file format.** `.pub` is raw hex, matching the trust-root encoding. Should the spec define it (and the private-key format, library Q2) so other implementations interoperate?
