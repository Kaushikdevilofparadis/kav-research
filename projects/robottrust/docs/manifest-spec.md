---
task: H2-architecture-spec
agent: "06"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# RobotTrust Release Manifest — Specification v1 (draft)

Normative for RobotTrust v0.1. Covers charter categories **C2 (artifact integrity)** and **C3 (release authenticity)** only.
The key words MUST, MUST NOT, SHOULD and MAY are normative. If an implementation and this document disagree, this document wins until it is revised.

Nothing here is new cryptography. SHA-256 (FIPS 180-4) and Ed25519 (RFC 8032) are established mechanisms. Signed release manifests are established practice (TUF, in-toto and Sigstore all use them). KAV's contribution is limited to a minimal, exactly specified profile and the experiment that tests it (RT-H001 / RT-E001).

---

## 1. Objects and files

A verification takes four inputs, and each one is a file or directory:

| Input | Default name | Trusted? |
|---|---|---|
| Trust root | `trust-root.json` (verifier-local config) | **Yes.** Provisioned out-of-band. |
| Manifest | `robottrust-manifest.json` | No. Authenticated by signature. |
| Signature | `robottrust-manifest.json.sig` | No. |
| Artifact root | a directory | No. Contents verified against manifest. |

The manifest and signature files SHOULD be kept outside the artifact root. For the case where they sit inside it, see §7 step V18.

Key identifier, used everywhere: `key_id = lowercase_hex(SHA-256(raw_public_key))`, where `raw_public_key` is the 32-byte Ed25519 public key encoding from RFC 8032 §5.1.5. The result is always 64 characters matching `^[0-9a-f]{64}$`.

---

## 2. Manifest schema (`kav.robottrust.manifest/1`)

The manifest is one JSON object with **exactly** these seven members. Any other member is rejected, and so is any missing member.

| Member | Type | Constraint (regex is anchored, matched against the decoded string) |
|---|---|---|
| `schema` | string | Exactly `kav.robottrust.manifest/1` |
| `release_id` | string | `^[a-z0-9][a-z0-9._-]{0,127}$`. Names a release line (product/component). |
| `release_seq` | integer | 1 ≤ n ≤ 9007199254740991 (2^53−1). Monotonic per (publisher, `release_id`), enforced by the publisher and **not** by v0.1 verifiers unless given a minimum (§7 V15). |
| `release_version` | string | `^[A-Za-z0-9][A-Za-z0-9.+_-]{0,63}$`. Human label such as `1.4.0-rc1`. **Informational only. MUST NOT be used for ordering.** |
| `publisher_key_id` | string | `^[0-9a-f]{64}$`. The key_id of the signing key. |
| `created` | string | `^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$`, a valid proleptic-Gregorian UTC date-time with hour 00–23, minute 00–59, second 00–59 (no leap second). **Informational only. Not a freshness proof.** |
| `artifacts` | array | 1 to 65536 entries, **sorted strictly ascending by `path` as unsigned bytes** |

Each `artifacts[]` entry is an object with **exactly**:

| Member | Type | Constraint |
|---|---|---|
| `path` | string | Safe relative path, defined in §3 |
| `sha256` | string | `^[0-9a-f]{64}$`, the SHA-256 of the file's full contents |
| `size` | integer | 0 ≤ n ≤ 9007199254740991, the file length in bytes |

Integers are JSON numbers written as plain decimal digits: no sign, no fraction, no exponent, and no leading zero except the single value `0`.
`true`, `false`, `null`, floats and negative numbers do not appear in a valid manifest.

---

## 3. Path rules

An artifact `path` is valid if and only if **all** of these hold. Any failure gives `PATH_UNSAFE`.

1. Its length is 1–1024 characters.
2. Every character is in the POSIX portable filename character set (`A–Z a–z 0–9 . _ -`) or is `/`.
3. It does not start with `/` (no absolute paths) and does not end with `/`.
4. Splitting on `/` gives segments that are all non-empty (no `//`) and each at most 255 characters long.
5. No segment is `.` or `..`.

Consequences, stated explicitly so implementers do not have to work them out:

- **Backslash** (`\`) is not in the set, so it is rejected. It is never treated as a separator.
- **Absolute paths**, **drive letters** (`C:`, which contains `:`), **UNC paths**, NUL, control characters and spaces are all rejected.
- **`..` traversal** is rejected at manifest-validation time, before any filesystem access.
- **Non-ASCII, non-UTF-8 and non-NFC names** cannot be expressed in a v1 manifest. Unicode normalization therefore never comes into play: a name is a byte string over a 65-character ASCII alphabet. Names like these that exist on disk are only relevant in strict mode (§7 V18), where they are `UNLISTED_FILE`.
- Segments that begin with `.` (for example `.keep`) or `-` are allowed.

**Collisions** (`DUPLICATE_PATH`). These are rejected:
(a) two entries with byte-identical paths;
(b) two entries whose paths are equal after ASCII lower-casing (they would alias on case-insensitive filesystems);
(c) an entry whose path equals another entry's path followed by `/` and more (a file/directory conflict, as in `a` and `a/b`).

---

## 4. Canonical serialization (KAV-C14N-1)

### 4.1 Decision

v1 uses a **strict profile** and does not support general RFC 8785 (JCS):

- No whitespace anywhere. No BOM. No trailing newline.
- Object members are sorted by key, compared as unsigned bytes. All keys are ASCII, so this order is the same as UTF-16 code-unit order.
- Array order is preserved. The order of `artifacts` is fixed by §2 (sorted by path).
- Strings are written as `"` + the raw characters + `"`. After §2/§3 validation every string value is printable ASCII with no `"` and no `\`, so **no escape sequence ever appears**.
- Integers use the form in §2. There are no floats.
- Encoding is ASCII, which is a subset of UTF-8.

**The manifest file MUST be exactly the canonical bytes.** A verifier does not canonicalize and then trust the result. It parses the bytes, re-serializes them with the rules above and requires **byte equality** with the file. Any difference gives `MANIFEST_MALFORMED`. This closes the "signed bytes ≠ interpreted value" gap: any parsed value has exactly one byte string that can be signed.

### 4.2 Justification

RFC 8785 (JCS) was published June 2020 as an *Informational, Independent Submission* document, not a standards-track one. It sorts property names as UTF-16 code units. It serializes numbers with the ECMAScript double-precision algorithm (ECMA-262 §7.1.12.1), emits non-ASCII characters as raw UTF-8 and requires I-JSON input (RFC 7493). I checked RFC 8785 on 2026-12-01. These features matter for general JSON. A release manifest needs none of them, and each one is a place where two implementations can disagree: float formatting, UTF-16 versus code-point sorting, surrogate handling, and Unicode normalization, which JCS does not perform. The strict profile removes all of them. A correct verifier needs only a JSON parser with duplicate-key detection and a 20-line serializer.

**Compatibility property (derived; to be confirmed by a test vector):** for every manifest that is valid under this spec, KAV-C14N-1 bytes equal the RFC 8785 output for the same value. The reasons are: (1) ASCII keys, so UTF-16 order and byte order agree; (2) no string needs escaping; (3) every integer is ≤ 2^53−1 < 10^21, and ECMAScript prints such integers as plain decimal digits. The format can therefore move to JCS later without re-signing existing manifests.

### 4.3 Strict parse requirements

A parser used in V6 MUST reject, with `MANIFEST_MALFORMED`:

- invalid UTF-8, a UTF-8 BOM, or a lone surrogate (`\uD800`-style) escape;
- **duplicate member names in any object**. Many JSON libraries silently keep the last one, and that MUST be overridden;
- `NaN`, `Infinity` or `-Infinity` tokens. Some libraries accept these by default;
- any number with a `-`, `.`, `e` or `E`, a leading zero, or a value > 2^53−1;
- nesting depth > 4, or trailing data after the top-level value.

---

## 5. What is signed

```
message = "KAV-ROBOTTRUST-MANIFEST-v1\n" || manifest_bytes
```

- The prefix is the 27 ASCII bytes `4B 41 56 2D … 76 31 0A` (`KAV-ROBOTTRUST-MANIFEST-v1` followed by one LF).
- `manifest_bytes` is the exact content of the manifest file. By §4 it is already canonical.
- The algorithm is **pure Ed25519** (RFC 8032 §5.1) with an empty context. Ed25519ctx and Ed25519ph are not used. Domain separation comes from the prefix, so any future KAV signed object type MUST use a different prefix, and any change to §2–§4 MUST bump both the schema string and the prefix version.
- The publisher SHOULD build `message` in memory from the same bytes it writes to disk.
- The signer MUST refuse to sign if the manifest is not canonical-valid (V6–V12) or if its `publisher_key_id` is not the signer's own key_id.

---

## 6. File formats

### 6.1 Signature file (detached)

The file is exactly **202 bytes**, matching `^ed25519 [0-9a-f]{64} [0-9a-f]{128}\n$`:

```
ed25519 <key_id: 64 lowercase hex> <signature: 128 lowercase hex = 64 bytes R||S>\n
```

Fields are separated by a single space (0x20), and the file ends with a single LF (0x0A). There is no CR and nothing else.
Hex is used instead of base64 because lowercase hex has exactly one encoding per value and is validated with a regex. Base64 decoders differ in how they treat padding and non-zero trailing bits. The extra 40 bytes do not matter.
The `key_id` in this file is only a **lookup hint**. Trust comes from the signature verifying under the trusted key that the hint selects. The verifier never tries other keys.

### 6.2 Trust-root file (`kav.robottrust.trustroot/1`)

The trust root is verifier-local configuration. It MUST be provisioned out-of-band, and it is the root of every guarantee. It is parsed under §4.3 rules but **does not** have to be canonical, so humans can edit it.

```json
{
  "schema": "kav.robottrust.trustroot/1",
  "keys": [
    {
      "key_id": "26d19108efc8a770edff206b23d598c191f2e545b0424a794d2cb5d6afc1b030",
      "label": "Example publisher (private half discarded - illustration only)",
      "public_key": "e5847bd487cfb23c102f46158c84b0773e7076a3838767071dedd65e57051f05"
    }
  ]
}
```

- The top level has exactly `schema` and `keys`. Each key entry has exactly `key_id`, `label` and `public_key`. No other members are allowed.
- `keys` has 1–64 entries. `public_key` is `^[0-9a-f]{64}$` (raw 32 bytes). `label` is 1–128 characters in 0x20–0x7E, excluding `"` and `\`.
- The verifier MUST recompute `key_id` from `public_key` and require equality. It MUST reject duplicate `key_id`s and any `public_key` that does not decode as an Ed25519 point. Since v0.1.1 it MUST also reject published RFC 8032 test public keys, whose private halves are printed in the RFC (EV-001 EV1-08): since v0.1.2 the five §7.1 keys, the two §7.2 keys, and the sign-flipped encoding of each (EV3-06). This list is hygiene, not a security property: a trust root must contain only keys whose private halves no one but the publisher knows (RT-H001 v1.2, assumption 2). The example above uses a freshly generated key whose private half was discarded on 2026-12-02; it was previously the RFC 8032 TEST 1 key.
- Any violation of these rules, an unknown schema or a file larger than 1 MiB gives `TRUST_ROOT_INVALID`. An empty or absent file gives `TRUST_ROOT_MISSING`. **The verifier never falls back to "no trust root = accept".**

---

## 7. Verification algorithm

**Inputs:** `trust_root_path`, `manifest_path`, `signature_path`, `artifact_root`, and the options `strict` (bool, **default true since v0.1.1**; `false` is an explicit opt-out, CLI `--allow-unlisted`), `expected_release_id` (string or null) and `min_release_seq` (integer or null).
**Usage rule:** `min_release_seq` without `expected_release_id` is a **usage error** (exit 2, no verdict). A minimum sequence is meaningless if a different release line can be substituted.

Steps run in this order. **The first failing step decides the verdict, and its reason code is reported.** There is no partial accept and no warning mode. Any unexpected exception or OS error not mapped below gives `IO_ERROR` (reject). Within the artifact list, entries are processed in manifest order, and within an entry, checks run in the order listed.

| Step | Check | On failure |
|---|---|---|
| V1 | Read and validate the trust root (§6.2) | `TRUST_ROOT_MISSING` / `TRUST_ROOT_INVALID` |
| V2 | Read the manifest file: absent or unreadable → `MANIFEST_MISSING`; larger than 8 MiB (8388608 bytes; read at most limit+1) → `MANIFEST_MALFORMED` | as stated |
| V3 | Read the signature file: absent → `SIGNATURE_MISSING`; not exactly matching §6.1 → `SIGNATURE_INVALID` | as stated |
| V4 | Look up the signature file's `key_id` in the trust root | `KEY_UNTRUSTED` |
| V5 | Ed25519-verify `prefix ‖ manifest_bytes` with that public key. MUST reject S ≥ L (RFC 8032 §5.1.7) and non-decodable R. | `SIGNATURE_INVALID` |
| V6 | Strict-parse the manifest (§4.3) | `MANIFEST_MALFORMED` |
| V7 | Top-level value is an object whose `schema` member is a string; anything else → `MANIFEST_MALFORMED`. If the string ≠ `kav.robottrust.manifest/1` → `SCHEMA_UNSUPPORTED` | as stated |
| V8 | Exact member sets, types and constraints of §2 for the top level and each entry, **except `path` content** (unknown, missing or ill-typed members, regex or range failures, artifact count) | `MANIFEST_MALFORMED` |
| V9 | Each `path` satisfies §3 rules 1–5 (first failing entry) | `PATH_UNSAFE` |
| V10 | No collisions, §3 (a)–(c) | `DUPLICATE_PATH` |
| V11 | `artifacts` strictly ascending by path bytes | `MANIFEST_MALFORMED` |
| V12 | Re-serialize under §4.1; must equal `manifest_bytes` byte-for-byte | `MANIFEST_MALFORMED` |
| V13 | `publisher_key_id` == the key_id used in V5 | `KEY_ID_MISMATCH` |
| V14 | If `expected_release_id` is set, `release_id` must equal it | `RELEASE_MISMATCH` |
| V15 | If `min_release_seq` is set, `release_seq` ≥ `min_release_seq` | `ROLLBACK_DETECTED` |
| V16 | `artifact_root` exists and is a directory. It is resolved **once** (symlinks in the root path itself are allowed and resolved here). | `IO_ERROR` |
| V17 | For each entry, see §7.1 | `ARTIFACT_MISSING` / `PATH_UNSAFE` / `ARTIFACT_SIZE_MISMATCH` / `ARTIFACT_DIGEST_MISMATCH` / `IO_ERROR` |
| V18 | If `strict`, see §7.2 | `UNLISTED_FILE` |
| V19 | Accept | `OK` |

The signature is verified (V5) **before** the manifest is parsed (V6). JSON parsing therefore runs only on bytes a trusted key has signed, which shrinks the unauthenticated attack surface to a size check and one regex. Because of this ordering, a tampered manifest always reports `SIGNATURE_INVALID`, never `MANIFEST_MALFORMED`. RT-E001 should expect that.

### 7.1 Per-artifact check (V17)

For entry `(path, size, sha256)`, with segments `s1/…/sn`:

1. Open each `s1…s(n-1)` relative to the previous directory handle as a directory **without following symlinks** (POSIX: `openat(dirfd, s, O_RDONLY|O_DIRECTORY|O_NOFOLLOW)`). Open `sn` with `O_RDONLY|O_NOFOLLOW|O_NONBLOCK`.
   - A segment does not exist (ENOENT), or an intermediate segment is not a directory (ENOTDIR) → `ARTIFACT_MISSING`.
   - Any segment is a **symlink** (ELOOP / detected by lstat) → `PATH_UNSAFE`. Symlinks are never followed, even when they point inside the root.
   - Permission or other OS error → `IO_ERROR`.
2. `fstat` the opened handle. If it is not a regular file (directory, FIFO, socket or device) → `PATH_UNSAFE`.
3. If `st_size` ≠ `size` → `ARTIFACT_SIZE_MISMATCH`. Checking size first is cheap and bounds hashing work.
4. Stream SHA-256 over the **same handle**, counting bytes. If the count ≠ `size` (the file changed during the read) → `ARTIFACT_SIZE_MISMATCH`. If the lowercase hex digest ≠ `sha256` → `ARTIFACT_DIGEST_MISMATCH`.

Hard links are not detected and need no special handling, because content is verified. An implementation without `openat`/`O_NOFOLLOW` MAY use per-component `lstat` followed by open, but it MUST document the resulting time-of-check/time-of-use window.

### 7.2 Strict mode (V18)

Walk `artifact_root` recursively without following symlinks, visiting entries in byte-sorted name order so reporting is deterministic. Directories are descended into, and empty directories are permitted. Every other entry MUST be a regular file whose root-relative path exactly equals (byte comparison) a listed `path`, **or** be the manifest file or signature file itself (identified by device+inode). Anything else gives `UNLISTED_FILE`. That includes unlisted regular files, symlinks, FIFOs, sockets and devices, and names that are non-UTF-8, non-NFC or outside the §3 alphabet. On a case-insensitive filesystem, a manifest path `A/x` that resolved to on-disk `a/x` in V17 is reported here as `UNLISTED_FILE`.

### 7.3 Result

The verifier emits one JSON object (any key order) and an exit code: **0** for accept, **1** for reject, **2** for usage error.

```json
{"verdict":"ACCEPT|REJECT","reason":"<CODE>","detail":"<human text>","path":null,
 "key_id":null,"key_label":null,"release_id":null,"release_seq":null,"manifest_sha256":null}
```

- `verdict` is `ACCEPT` **if and only if** `reason` is `OK`.
- `path` is set for path-related reasons and is JSON-escaped.
- `key_id` and `key_label` are set from V5 onward. `release_id`, `release_seq` and `manifest_sha256` (SHA-256 of the manifest file bytes) are set only after V12 passes, so unvalidated manifest content is never echoed as fact.

### 7.4 Reason codes (complete list)

| Code | Meaning |
|---|---|
| `OK` | All checks passed |
| `TRUST_ROOT_MISSING` | No trust-root file, or it is empty |
| `TRUST_ROOT_INVALID` | Trust root fails §6.2 |
| `MANIFEST_MISSING` | Manifest file absent or unreadable |
| `MANIFEST_MALFORMED` | Too large, unparseable, wrong members/types/ranges, unsorted, or not canonical |
| `SCHEMA_UNSUPPORTED` | `schema` is a string other than `kav.robottrust.manifest/1` |
| `SIGNATURE_MISSING` | Signature file absent |
| `SIGNATURE_INVALID` | Signature file malformed, or Ed25519 verification failed |
| `KEY_UNTRUSTED` | Signature key_id not in the trust root |
| `KEY_ID_MISMATCH` | Manifest `publisher_key_id` ≠ signing key |
| `RELEASE_MISMATCH` | `release_id` ≠ the expected one (only when expected is given) |
| `ROLLBACK_DETECTED` | `release_seq` < `min_release_seq` (only when a minimum is given) |
| `PATH_UNSAFE` | Path violates §3, a symlink was encountered, or the target is not a regular file |
| `DUPLICATE_PATH` | Path collision per §3 (a)–(c) |
| `ARTIFACT_MISSING` | A listed artifact does not exist |
| `ARTIFACT_SIZE_MISMATCH` | Size differs, or changed during read |
| `ARTIFACT_DIGEST_MISMATCH` | SHA-256 differs |
| `UNLISTED_FILE` | Strict mode only: an extra or non-regular entry under the root |
| `IO_ERROR` | Any other OS or unexpected error. **Always a reject.** |

---

## 8. Worked example (values computed 2026-12-01)

The key is RFC 8032 §7.1 TEST 1. Its public key is `d75a9801…f707511a`, a published test key whose private half is public, so it must **never** be trusted in practice; since v0.1.1 the verifier refuses it in a trust root (`TRUST_ROOT_INVALID`). It is used here only to make the manifest bytes reproducible from the RFC. Its key_id is `21fe31dfa154a261626bf854046fd2271b7bed4b6abe45aa58877ef47f9721b9`.
Artifacts: `config/params.yaml` containing the 9 bytes `rate: 10\n`, and an empty `share/nav/.keep`.

Canonical manifest bytes, 473 bytes, one line, no trailing newline:

```
{"artifacts":[{"path":"config/params.yaml","sha256":"88a1da8549c05c0496aa7ab416a9e75f5a87db090e58a3ba464c4b3c2e628d66","size":9},{"path":"share/nav/.keep","sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","size":0}],"created":"2026-12-01T00:00:00Z","publisher_key_id":"21fe31dfa154a261626bf854046fd2271b7bed4b6abe45aa58877ef47f9721b9","release_id":"example-nav-stack","release_seq":3,"release_version":"0.3.0","schema":"kav.robottrust.manifest/1"}
```

- SHA-256(manifest bytes) = `dfe1c2fa7deee537493c37f35af06cb189e0fd6e4f08aa1341e6f85af37f6459`
- The signed message is 500 bytes (27 + 473). SHA-256(message) = `72279a73a600493b6ec80a55a87eb56aefeec5794e049487c8103116858a4c21`
- The signature value is **not** given here. It will be produced by the implementation's test suite and added as a test vector after review, along with one negative vector per reason code.

---

## 9. What a v1 `OK` proves and does not prove

An `OK` verdict means: *the bytes of every listed file under the artifact root, as read during verification, have the listed sizes and SHA-256 digests, and that list (together with release_id and release_seq) was signed by the private key matching a public key in this verifier's trust root.* This holds only under the assumptions that SHA-256 is collision- and second-preimage-resistant, that Ed25519 is EUF-CMA secure, that the private key was not compromised, and that the trust root is correct.

| Category | v1 status |
|---|---|
| **C2** Artifact integrity | **Addressed** for the listed files at read time, and for unlisted files by default since v0.1.1 (strict walk). Not addressed if the caller opts out with `strict=false`. |
| **C3** Release authenticity | **Addressed**, conditional on the trust root and key secrecy. |
| C1 Machine identity | Not addressed by manifests. A first, separate step exists since v0.1.2: signed machine identity statements (`identity.py`, `docs/threat-model.md`), with no freshness yet. For identity statements the trust-root `label` is a binding, not free text (EV5-12); see the threat model. |
| C4 Hardware-rooted attestation | Not addressed. A software verifier's verdict is not a measurement by a root of trust. |
| C5 Runtime integrity | Not addressed. Says nothing about what is loaded or running, or about changes after verification (TOCTOU between verify and use). |
| C6 Credential lifecycle | Not addressed. No expiry, revocation or rotation. A compromised key stays trusted until removed from the trust root by hand. |
| C7 Authorization | Not addressed. Being authentic does not mean the release is permitted on this machine now. |
| C8 Operational safety | Not addressed. An authentic release can be buggy, vulnerable or unsafe. |

It also does **not** prove freshness. An older authentic release is accepted unless `min_release_seq` is supplied, and v0.1 keeps no state to supply it automatically. That is RT-E001 test 10, expected to *accept*. It does not prove that `created` is true, and it does not prove that the publisher intended this release for this machine.

---

## Claims and evidence

| Claim | Label | Evidence / source |
|---|---|---|
| RFC 8785 is Informational (Independent Submission), June 2020. It sorts keys by UTF-16 code units, uses ECMAScript number serialization, emits non-ASCII as raw UTF-8, requires I-JSON and forbids duplicate names | established | RFC 8785, rfc-editor.org, read 2026-12-01 |
| Ed25519 public keys are 32 bytes and signatures 64 bytes. Pure Ed25519 has an empty context. Verify MUST reject S outside 0 ≤ S < L. The cofactorless equation is "sufficient, but not required" | established | RFC 8032 §5.1, §5.1.7, §7, read 2026-12-01 |
| RFC 8032 TEST 1 public key `d75a9801…511a` | established | RFC 8032 §7.1 |
| Its key_id is `21fe31df…21b9`. The example manifest is 473 bytes with SHA-256 `dfe1c2fa…6459`, and the message SHA-256 is `72279a73…4c21` | observed | Computed with `sha256sum` in the cloud workspace on 2026-12-01. Re-run the commands in runs/day001-live/outputs/H2-architecture-spec.md |
| The example manifest equals Python `json.dumps(sort_keys=True, separators=(',',':'), ensure_ascii=True)` of itself | observed | One-off check, same session. Not a JCS check |
| KAV-C14N-1 output equals RFC 8785 output for every valid v1 manifest | hypothesis (derived argument in §4.2) | Needs a test against an independent JCS implementation |
| The POSIX portable filename character set is `A–Z a–z 0–9 . _ -` | established (secondary source) | Boost.Filesystem portability guide, which cites IEEE Std 1003.1 Base Definitions ch. 3. Primary text not read: UNVERIFIED at primary level |
| Some JSON libraries accept NaN/Infinity and silently keep the last duplicate key | assumption | Commonly documented for Python `json`. Not re-checked today. UNVERIFIED |
| Base64 decoders differ on non-canonical padding bits | assumption | UNVERIFIED. The hex choice does not depend on it |
| Ed25519 implementations differ on cofactored vs cofactorless verification of crafted signatures | assumption | UNVERIFIED. RFC 8032 permits both. Mitigated because trust-root keys are honestly generated |
| Signed release manifests are established practice (TUF, in-toto, Sigstore) | established, citation pending | Primary specs not read in this task. Agent 02/literature should attach them |

## Open questions for the founder

See runs/day001-live/outputs/H2-architecture-spec.md.
