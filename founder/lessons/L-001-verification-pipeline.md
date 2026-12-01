---
task: H4-founder-lesson
agent: "20"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# L-001: The RobotTrust verification pipeline

**For:** Kaushik. **Prerequisites:** Lab 01 (hashing) and the Robot-001 Ed25519 signing demo.
**Goal:** by the end you can explain, without notes, every check that `robottrust verify` makes, the order it makes them in, and what an ACCEPT does and does not prove.
**Code under study:** `projects/robottrust/src/robottrust/` as it stands on 2026-12-01. Line numbers below refer to these files as they are now. If someone edits them, the numbers will drift, so check the quoted code rather than the number.

How to use this lesson:
1. Read §1–§3 with the code open beside you. Do not skim §3, because it is the core of the lesson.
2. Do the exercises in §6 **yourself**, in a terminal. Before each command, write down your prediction.
3. Attempt the assessment in §7 in writing, **without** opening `L-001-answer-key.md`.
4. Send me (Agent 20) your written answers. I record the result in `founder/competency-record.md`. Reading this lesson does not raise any level by itself.

A note on credit. Nothing in this pipeline is a KAV invention. SHA-256 (FIPS 180-4), Ed25519 (RFC 8032), signed release metadata (TUF and others) and canonical encodings are established work by others. What KAV built is a small, exactly specified profile of these ideas and an experiment (RT-E001) that tests it.

---

## 1. The problem: why a hash alone is not enough

In Lab 01 you learned that SHA-256 maps any byte string to 32 bytes, and that no one can feasibly find a second input with the same digest. So if I hand you a file plus its SHA-256, you can detect any change to the file.

**The question to ask is who can recompute the hash.** The answer is everyone. SHA-256 takes no key. If an attacker can modify the file in transit or at rest, the attacker can also modify the hash that travels next to it. The attacker edits `base_params.yaml` to raise `max_linear_velocity`, runs `sha256sum` on the result, and replaces the published digest. Your check then passes, because the file does match the digest. It is simply the attacker's digest.

A hash therefore moves the problem rather than solving it. "Is this file authentic?" becomes "is this **digest** authentic?" A hash gives integrity **relative to a reference value you already trust**. It cannot create that trust.

There are three ways to get a trusted reference value:

| Approach | How the reference digest reaches you | Weakness |
|---|---|---|
| Compare out of band | You read the digest from a trusted channel, such as a phone call or a printed sheet | Does not scale to 25 files per release and many releases |
| Message authentication code (HMAC) | Digest is keyed with a shared secret | Every verifier holds the secret, so every verifier can also *forge*. One leaked robot compromises the fleet |
| **Digital signature** | The digest list is signed with a private key, and verifiers hold only the public key | The verifier can check but cannot forge. The trust problem shrinks to "which public key do I trust?", and that is decided once, out of band |

RobotTrust uses the third approach. It does not sign each file. It signs **one manifest**, a list of `(path, size, sha256)` for every file, and the signature covers all of them through their digests.

So the end-to-end chain is:

```
trusted public key  --(Ed25519 verify)-->  exact manifest bytes  --(parse + canonical check)-->  list of (path, size, sha256)  --(SHA-256 each file)-->  artifact bytes
```

If any link breaks, the verifier rejects. If all links hold, the artifact bytes are the ones the key holder described. That conclusion holds **only** under the assumptions in §5.

Charter mapping: this chain addresses **C2 (artifact integrity)** and **C3 (release authenticity)**. It addresses nothing else (see §5.4).

---

## 2. Architecture walk: keygen → manifest create → canonical bytes → sign → verify

Each step answers a different question. For each one, note what it **proves**, because several steps prove nothing on their own.

### 2.1 `keygen` — `cli.py:115-140`, `crypto.py:127-153`

```python
key = crypto.generate_private_key()            # cli.py:129
crypto.write_private_key(key, priv_path)       # cli.py:131  (0600, O_EXCL, O_NOFOLLOW)
```

- `Ed25519PrivateKey.generate()` (pyca/cryptography, backed by OpenSSL) draws a 32-byte secret seed from the OS random number generator. The public key is derived from it as a point on the curve edwards25519 (RFC 8032 §5.1.5).
- The private key is written as PKCS#8 PEM with file mode 0600, using `O_EXCL` so an existing key is never overwritten and `O_NOFOLLOW` so a planted symlink is never followed (`crypto.py:145`).
- The CLI refuses to write a key inside a git working tree (`cli.py:119-122`). This enforces AGENTS.md §4: never commit private keys.
- It prints `key_id = SHA-256(raw 32-byte public key)` as 64 hex characters (`crypto.py:66-71`).

**Proves:** nothing to anyone. It creates a secret. Later, the *ability to produce valid signatures* is the evidence that you hold that secret.

### 2.2 `trust-root` — `cli.py:147-169`

This writes `trust-root.json`, which maps key_id to public key. It is **the verifier's local configuration** and the only input the verifier trusts without checking a signature (spec §1 table).

**Proves:** nothing cryptographically. It records a human decision: "I trust whoever holds the private half of this key to describe releases." Every guarantee downstream depends on that decision being right (assumption E1 in the formal argument). §5.2 covers what happens when it is wrong.

### 2.3 `manifest create` — `manifest.py:31-93`

`_walk` (lines 31-57) goes through the release directory using directory file descriptors and `lstat`. It **refuses** symlinks, FIFOs, sockets, devices and file names a v1 manifest cannot express. It never silently skips anything. For each regular file it streams SHA-256 over the open handle (`crypto.sha256_fd`, 1 MiB chunks, which is incremental hashing). It then builds the seven-member object and serialises it with `canonical_bytes`. Finally it **re-runs the verifier's own parser on the output** (line 90) so the builder can never emit something the verifier would call malformed.

**Proves:** nothing. A manifest is a *claim* about which bytes exist. Anyone can write one, including the attacker in RT-E001 test 4 and in Exercise 3 below.

### 2.4 Canonical bytes (KAV-C14N-1) — `canonical.py:236-257`

```python
def _ser(v) -> str:
    if isinstance(v, dict):
        items = sorted(v.items(), key=lambda kv: kv[0].encode("ascii"))
        return "{" + ",".join(_ser(k) + ":" + _ser(x) for k, x in items) + "}"
```

The rules are: no whitespace, keys sorted bytewise, strings written raw (any character that would need escaping is refused), integers only, ASCII only.

Why this matters: `{"a":1,"b":2}`, `{"b":2,"a":1}` and `{ "a": 1, "b": 2 }` are the **same JSON value** but **different byte strings**. A signature covers bytes, not meaning. Without a single canonical byte form, two problems appear:
- you could not re-derive the signed bytes from the value, and
- two parsers could read the same signed bytes as different values (a "parser differential").

KAV-C14N-1 gives **exactly one byte string per valid value**. The verifier enforces this with check V12 (§3.6).

**Proves:** nothing by itself. It makes "the statement" a single, unambiguous byte string that a signature can then bind.

### 2.5 `manifest sign` — `manifest.py:96-118`

```python
value = parse_manifest(manifest_bytes)   # line 111: refuse non-canonical input
...
if value["publisher_key_id"] != kid:     # line 115: refuse to sign for someone else
...
sig = crypto.sign(key, signing_message(manifest_bytes))   # line 117
return signature_file_bytes(kid, sig)    # 202-byte detached signature file
```

The signed message is `b"KAV-ROBOTTRUST-MANIFEST-v1\n" + manifest_bytes` (`canonical.py:14`, `manifest.py:96-98`). The prefix provides **domain separation**: a signature made for a RobotTrust manifest cannot be reused as a signature for some other kind of message that the same key might sign. The detached file has the form `ed25519 <key_id> <128 hex of R||S>\n`, which is exactly 202 bytes (spec §6.1).

**Proves:** under Ed25519 unforgeability, and provided the private key is secret, that **the key holder signed exactly these manifest bytes**. It does not prove when they were signed, whether this is the newest release, or whether the software is safe.

### 2.6 `verify` — `verify.py:235-311`

Steps V1–V19 of spec §7 run in a fixed order, and the first failure decides the verdict. §3 goes through every line.

**Proves (on ACCEPT):** *the bytes of every listed file under the artifact root, as read during verification, have the listed sizes and SHA-256 digests, and that list (with release_id and release_seq) was signed by the private key matching a public key in this verifier's trust root* (spec §9). Nothing more.

### 2.7 One diagram

```
PUBLISHER (has private key)                         VERIFIER (has trust-root.json only)
---------------------------                         -----------------------------------
release dir ──_walk + sha256_fd──> entries          trust-root.json ── V1 load + validate keys
entries ──canonical_bytes──> manifest_bytes          manifest file ──── V2 read once (≤ 8 MiB)
manifest_bytes ──parse_manifest (self-check)         .sig file ──────── V3 exact 202-byte format
PREFIX‖manifest_bytes ──Ed25519 sign──> σ            key_id hint ────── V4 look up in trust root
"ed25519 kid σ\n" ──> .sig                           σ over PREFIX‖bytes V5 Ed25519 verify   ◄── before any JSON parsing
                                                     same bytes ─────── V6–V12 strict parse, schema, paths, canonical
                       (untrusted channel)           V13–V15 key binding, release line, rollback floor
             ───────────────────────────────►        V16–V18 open root once, check each file, optional strict walk
                                                     V19 ACCEPT
```

---

## 3. Line-by-line: `verify_release()` in `verify.py`

A naming point first. The function the CLI calls is **`verify.verify_release`** (`verify.py:235`). `crypto.verify` (`crypto.py:172`) is a three-line wrapper around one Ed25519 check that `verify_release` calls at V5. "The verify function" in this lesson means `verify_release`.

### 3.0 Signature and usage checks (lines 235-245)

```python
235 def verify_release(trust_root_path, manifest_path, signature_path, artifact_root, *,
236                    strict: bool = False, expected_release_id: str | None = None,
237                    min_release_seq: int | None = None) -> VerifyResult:
238     """Run V1-V19. Returns a VerifyResult; raises only UsageError (no verdict)."""
239     if min_release_seq is not None and expected_release_id is None:
240         raise UsageError("min_release_seq requires expected_release_id")
241     if min_release_seq is not None and (type(min_release_seq) is not int or min_release_seq < 1):
242         raise UsageError("min_release_seq must be a positive integer")
```

- **235-237.** There are four inputs, matching the four objects in spec §1. The `*` makes the options keyword-only, so a caller cannot accidentally pass `True` positionally as `strict`.
- **238.** The docstring states the contract: the function *returns* a verdict, and the only thing it raises is `UsageError`, which means "you called me wrongly, so there is no verdict". The CLI maps that to exit code 2 (`cli.py:237-239`).
- **239-240.** A rollback floor without a release line makes no sense. "Sequence ≥ 2" is meaningless if the attacker can substitute a different release line whose numbering is unrelated. This is caught **before** any file is read.
- **241.** `type(x) is not int`, not `isinstance`. In Python `bool` is a subclass of `int`, so `isinstance(True, int)` is `True`. The exact-type check stops `min_release_seq=True` from quietly meaning 1. The same idiom is used in `canonical.py:167-168`.

```python
244     details: dict = {"path": None, "key_id": None, "key_label": None,
245                      "release_id": None, "release_seq": None, "manifest_sha256": None}
```

- **244-245.** The result fields all start as `None` and are filled in **only after the check that justifies them has passed**. Watch where each one is set: key_id and label after V4 (line 269), release fields only after V12 (lines 279-281). This ensures that unverified manifest content is never echoed back as if it were fact (spec §7.3).

### 3.1 The fail-closed skeleton (lines 246, 306-311)

Read the frame before the contents:

```python
246     try:
            ... V1 ... V18 ...
306     except Reject as r:
307         details["path"] = r.path
308         return VerifyResult(False, r.reason, r.message, details)
309     except Exception as e:  # fail closed: anything unexpected is a reject
310         return VerifyResult(False, "IO_ERROR", f"{type(e).__name__}: {e}", details)
311     return VerifyResult(True, "OK", "all checks passed", details)                # V19
```

- Every check signals failure by **raising** `Reject(reason, message, path)` (class at lines 69-74). The first raise jumps straight to line 306, so later checks never run. That is how "the first failing step decides the verdict" is implemented.
- **309-310.** Any *other* exception (a bug, `MemoryError`, a `RecursionError` from absurd input, an OS error no check anticipated) becomes a **reject** with code `IO_ERROR`. It is never swallowed and never turned into an accept.
- **311.** This is the **only** line in the function that can produce `ok=True`, and it sits *outside* the `try`. Execution reaches it only if every statement inside the `try` completed without raising. No branch in the middle returns success early.

That structure is what **fail-closed** means: the default outcome is reject, and an accept has to be earned by passing every check. Compare the fail-open anti-pattern:

```python
try:
    check_everything()
except Exception:
    log("verification error")   # ...and carry on as if it passed
```

Note that `except Exception` does not catch `KeyboardInterrupt` or `SystemExit`, because those derive from `BaseException`. They abort with **no** verdict, and no verdict is not an accept either.

### 3.2 V1: trust root (line 248 → `load_trust_root`, lines 111-156)

```python
247         # V1
248         trusted = load_trust_root(trust_root_path)
```

Inside `load_trust_root`:

```python
116     try:
117         data, _ = _read_capped(path, TRUST_ROOT_MAX)
118     except FileNotFoundError:
119         raise Reject("TRUST_ROOT_MISSING", "trust root file not found")
...
121     if len(data) == 0:
122         raise Reject("TRUST_ROOT_MISSING", "trust root file is empty")
```

- **`_read_capped`** (lines 88-104) opens the file with `os.open(path, O_RDONLY | O_NONBLOCK)`. `O_NONBLOCK` means that if someone substitutes a FIFO, the open does not hang waiting for a writer. It then `os.fstat`s **the open handle** and refuses anything that is not a regular file (`stat.S_ISREG`). It reads **at most limit+1 bytes**: one byte over the limit is enough to know the file is too big, and the verifier never allocates more than that.
- **118-122.** A missing file and an empty file both give `TRUST_ROOT_MISSING`. **There is no path where "no trust root" means "accept everything".** The docstring at line 114 says so explicitly.

```python
130         obj = strict_parse(data)
...
133     if not isinstance(obj, dict) or set(obj) != {"schema", "keys"}:
...
138     if not isinstance(keys, list) or not 1 <= len(keys) <= 64:
...
142         if not isinstance(k, dict) or set(k) != {"key_id", "label", "public_key"}:
...
147             pub = crypto.public_key_from_hex(k["public_key"])
...
150         kid = crypto.key_id(pub)
151         if k["key_id"] != kid:  # recompute; never trust the stated key_id
...
153         if kid in out:
154             raise bad("duplicate key_id")
```

- **133, 142.** The check is `set(obj) != {...}`, meaning exact member sets. An unknown extra field is a reject, not something silently ignored.
- **138.** The trust root must contain 1 to 64 keys. Zero keys is invalid, which closes another "empty means accept" path.
- **147.** `crypto.public_key_from_hex` is where **finding F1** is defended (§5.2). It requires 64 lowercase hex characters and then calls `public_key_problem` (`crypto.py:90-106`), which rejects non-canonical encodings, the eight low-order points and off-curve bytes **before** handing the key to pyca.
- **150-152.** The `key_id` written in the file is **recomputed** from the public key, never believed. Otherwise a hand-edited file could label key B with key A's id.

### 3.3 V2: read the manifest once (lines 250-255)

```python
250         try:
251             manifest_bytes, man_st = _read_capped(manifest_path, MANIFEST_MAX)
252         except OSError as e:
253             raise Reject("MANIFEST_MISSING", f"manifest absent or unreadable: {e.strerror}")
254         if len(manifest_bytes) > MANIFEST_MAX:
255             raise Reject("MANIFEST_MALFORMED", "manifest larger than 8 MiB")
```

- **251.** This is the **only** read of the manifest file. `manifest_bytes` is one in-memory buffer. V5 verifies the signature over it, V6–V12 parse it, and line 281 hashes it. Because the file is never re-read, an attacker cannot swap the file between the signature check and the parse. That is a time-of-check-to-time-of-use (TOCTOU) race *inside* verification, and this design prevents it (finding F4, module docstring lines 10-14).
- **252-253.** Any `OSError` (absent, permission denied, is a directory) gives `MANIFEST_MISSING`, as spec V2 says ("absent or unreadable").
- **254-255.** The 8 MiB cap bounds memory and work **before** any cryptography or parsing runs. `man_st` (the `stat` result) is kept for strict mode (line 302).

### 3.4 V3: signature file format (lines 257-264)

```python
37 SIG_RE = re.compile(rb"ed25519 ([0-9a-f]{64}) ([0-9a-f]{128})\n")  # fullmatch => exact
38 SIG_LEN = 202
...
257         try:
258             sig_bytes, sig_st = _read_capped(signature_path, SIG_LEN)
259         except FileNotFoundError:
260             raise Reject("SIGNATURE_MISSING", "signature file not found")
261         m = SIG_RE.fullmatch(sig_bytes)
262         if len(sig_bytes) != SIG_LEN or m is None:
263             raise Reject("SIGNATURE_INVALID", "signature file does not match section 6.1")
264         sig_kid, sig_hex = m.group(1).decode(), m.group(2).decode()
```

- **37.** This is a *bytes* regex (`rb"..."`) matched against raw file bytes. No text decoding happens before validation.
- **258.** The read cap is 202, so at most 203 bytes are ever read.
- **259.** Only `FileNotFoundError` maps to `SIGNATURE_MISSING`. Any other OS error propagates to line 309 and becomes `IO_ERROR`. That is still a reject.
- **261.** `fullmatch`, not `match` and not `^...$`. In Python, `$` also matches just *before* a trailing `\n`, so `^...$` would quietly accept an extra newline (finding F2). `fullmatch` anchors at both ends of the whole input.
- **262.** The length check is technically redundant: the regex alone forces 8 + 64 + 1 + 128 + 1 = 202 bytes. It is belt-and-braces and costs nothing.
- **264.** The groups are bytes made of hex digits only, so `.decode()` cannot fail.
- Why hex rather than base64? Lowercase hex has **exactly one** encoding per value and is validated by a regex. Base64 decoders differ on padding and stray bits (spec §6.1). This is the same "one value, one byte string" principle as canonical JSON.

### 3.5 V4: look up the key (lines 265-269)

```python
265         # V4: the key_id is only a lookup hint; we never try other keys
266         key = trusted.get(sig_kid)
267         if key is None:
268             raise Reject("KEY_UNTRUSTED", "signature key_id is not in the trust root")
269         details["key_id"], details["key_label"] = key.key_id, key.label
```

- **266.** `dict.get` returns `None` when the key is absent. The `key_id` in the signature file is **attacker-controlled**, so it selects a key but confers no trust. Trust comes only from V5 succeeding under the key it selected.
- **265.** "We never try other keys." The alternative, "try every trusted key until one verifies", would multiply the work, make the reported signer ambiguous, and widen exposure (with 64 keys, every bad key in the trust root would be tried on every attacker message).
- **269.** `key_id` and `key_label` are reported from here on. Note that they come from the **trust root** (trusted data), not from the manifest. That is why they can be shown even if V5 later fails. This is assessment Q10(b).

### 3.6 V5: Ed25519, before any parsing (lines 270-273)

```python
270         # V5: Ed25519 over prefix || exact file bytes, BEFORE any JSON parsing
271         if not crypto.verify(key.public_key, bytes.fromhex(sig_hex),
272                              SIGNING_PREFIX + manifest_bytes):
273             raise Reject("SIGNATURE_INVALID", "Ed25519 verification failed")
```

- **`bytes.fromhex(sig_hex)`** turns 128 hex characters into the 64-byte signature `R || S`. The regex has already guaranteed it is valid hex.
- **`SIGNING_PREFIX + manifest_bytes`** rebuilds the exact message the publisher signed (§2.5): the 27-byte domain-separation prefix followed by the exact file bytes, not a re-serialisation.
- **`crypto.verify`** (`crypto.py:172-178`):
  ```python
  try:
      pub.verify(signature, message)
  except InvalidSignature:
      return False
  return True
  ```
  pyca's `Ed25519PublicKey.verify` **returns nothing on success and raises `InvalidSignature` on failure**. The wrapper turns this into a boolean. Any *other* exception from pyca is not caught here, so it reaches line 309 and becomes `IO_ERROR`. Fail-closed again.
- What the library checks (established, RFC 8032 §5.1.7): it decodes R and S, rejects S ≥ L (the group order), computes `k = SHA-512(R ‖ A ‖ M)` and checks `[S]B = R + [k]A`. Agent 04 observed that pyca 50.0.1 with OpenSSL 4.0.2 uses this **cofactorless** equation and rejects S ≥ L (formal argument §2.3).

**Why signature-before-parse?**
1. **Attack surface.** Before V5, attacker-controlled bytes touch only a size cap, a regex and a dictionary lookup. The JSON parser (V6) runs **only on bytes a trusted key has signed**. Parsers are complicated: duplicate keys, deep nesting, huge integers and Unicode edge cases have all caused real bugs in parsers generally (that general claim is an *assumption*, see Claims). The safest parser bug is one an outsider cannot reach.
2. **Nothing interpreted before it is authenticated.** No field of the manifest is used to make any decision until the signature has passed.
3. **Visible consequence:** a tampered manifest *always* reports `SIGNATURE_INVALID`, never `MANIFEST_MALFORMED` or `ROLLBACK_DETECTED`. In RT-E001, tests 3, 4, 7 and 8a all report `SIGNATURE_INVALID`. The only way to reach the parser with bad bytes is to have the **trusted key** sign them (RT-E001 test 8b; your Exercise 5).

### 3.7 V6–V12: parse and canonical check (lines 274-281 → `canonical.parse_manifest`, lines 264-279)

```python
274         # V6-V12
275         try:
276             manifest = parse_manifest(manifest_bytes)
277         except ManifestError as e:
278             raise Reject(e.reason, e.message, e.path)
279         details["release_id"] = manifest["release_id"]
280         details["release_seq"] = manifest["release_seq"]
281         details["manifest_sha256"] = hashlib.sha256(manifest_bytes).hexdigest()
```

Inside `parse_manifest`:

```python
273         obj = strict_parse(data)                       # V6
...
276     validate_manifest_value(obj)                       # V7-V11
277     if canonical_bytes(obj) != data:                   # V12
278         raise _malformed("manifest bytes are not canonical (KAV-C14N-1)")
```

- **V6 `strict_parse`** (`canonical.py:104-122`) wraps Python's `json.loads` with hooks. `object_pairs_hook=_reject_duplicates` is needed because Python's default keeps the **last** duplicate key silently. `parse_int=_parse_int` rejects negatives and anything above 2^53−1, and refuses strings longer than 16 digits before converting them. `parse_float=_no_float` rejects any `.`, `e` or `E`. `parse_constant=_no_constant` rejects NaN and Infinity, which Python accepts by default. It also rejects a BOM, invalid UTF-8, lone surrogates and nesting deeper than 4.
- **V7–V11 `validate_manifest_value`** (lines 182-229) checks the schema string (or `SCHEMA_UNSUPPORTED`), exact member sets, regexes via `fullmatch`, ranges, safe paths (`PATH_UNSAFE`: no `..`, no absolute paths, no backslash, ASCII portable set only), collisions including case-insensitive aliases (`DUPLICATE_PATH`), and strictly ascending path order.
- **V12 (line 277)** is the load-bearing line. It **re-serialises the parsed value and requires byte equality with the signed bytes.** If any parser quirk (duplicate keys, `e` escapes, `\/`, extra whitespace, a trailing newline, number spellings) let some byte string parse to a value, that string is still not the *canonical* form of the value, so it is rejected. After V12, exactly one value corresponds to these bytes, and every conforming parser on every machine would read the same value (formal argument, Lemma 2).
- **276-278 in verify.py.** `ManifestError` already carries a spec reason code, and it is converted to `Reject` unchanged.
- **279-281.** Only now are release fields placed in the result. `manifest_sha256` is computed over the **same buffer** that was signed and parsed.

### 3.8 V13–V15: bindings and policy (lines 282-291)

```python
283         if manifest["publisher_key_id"] != key.key_id:
284             raise Reject("KEY_ID_MISMATCH", "publisher_key_id is not the signing key")
286         if expected_release_id is not None and manifest["release_id"] != expected_release_id:
287             raise Reject("RELEASE_MISMATCH", "release_id is not the expected one")
289         if min_release_seq is not None and manifest["release_seq"] < min_release_seq:
290             raise Reject("ROLLBACK_DETECTED",
291                          f"release_seq {manifest['release_seq']} < minimum {min_release_seq}")
```

- **V13.** The signed content must name the key that actually signed it. This matters when the trust root has several keys: it stops a manifest that says "publisher A" from being accepted on B's signature. The signer refuses to create this mismatch (`manifest.py:115`), so in practice V13 catches a misbehaving signer or a hand-made signature.
- **V14 / V15** are **optional policy**. Without `--release-id`, any authentic release from any trusted key is accepted (finding F5). Without `--min-sequence`, an older authentic release is accepted. That is RT-E001 test 10 and your Exercise 6.

### 3.9 V16–V18: the files themselves (lines 292-305)

```python
293         try:
294             root_fd = os.open(artifact_root, os.O_RDONLY | os.O_DIRECTORY)
295         except OSError as e:
296             raise Reject("IO_ERROR", f"artifact root unusable: {e.strerror}")
297         try:
298             for entry in manifest["artifacts"]:                     # V17, manifest order
299                 _check_artifact(root_fd, entry)
300             if strict:                                              # V18
301                 listed = {e["path"].encode("ascii") for e in manifest["artifacts"]}
302                 own = {(man_st.st_dev, man_st.st_ino), (sig_st.st_dev, sig_st.st_ino)}
303                 _strict_walk(root_fd, b"", listed, own)
304         finally:
305             os.close(root_fd)
```

- **294.** The root directory is opened **once** as a handle. Every artifact is then reached *relative to this handle*, so swapping the root path mid-verification has no effect. A symlink in the root path itself is deliberately allowed (spec V16).
- **298-299.** Files are checked in manifest order, so the first bad file reported is deterministic. Inside `_check_artifact` (lines 180-207):
  - each path segment is opened with `os.open(seg, flags, dir_fd=cur)` (that is `openat`) using `O_NOFOLLOW`, so **symlinks are never followed**, even ones pointing inside the root. A symlink anywhere gives `PATH_UNSAFE`;
  - `os.fstat(cur)` on the opened handle: if it is not a regular file, `PATH_UNSAFE`;
  - **size is compared first** (line 197). This is cheap and bounds the hashing work;
  - `crypto.sha256_fd(cur, limit=entry["size"])` streams SHA-256 over **the same handle**, reading at most size+1 bytes. If the byte count changed during the read, `ARTIFACT_SIZE_MISMATCH`. If the digest differs, `ARTIFACT_DIGEST_MISMATCH`;
  - the `finally` closes every descriptor it opened.
- **300-303.** Strict mode walks the whole tree. Any entry that is not a directory, a listed regular file, or the manifest or signature file itself (identified by device and inode) gives `UNLISTED_FILE`. **Non-strict mode ignores extra files.** RT-H001's accept rule covers listed artifacts only. Exercise 8 shows the difference.
- **304-305.** The root handle is always closed, even on a reject.

### 3.10 What the code admits it does not do

The module docstring (lines 15-18) says plainly that an OK covers **the bytes as read**. Anyone who can write the artifact root can change files *after* verification (the verify-then-use gap). That gap belongs to C5 (runtime integrity), not C2/C3.

---

## 4. Alternatives considered, and why v0.1 chose what it did

### 4.1 Canonical form: RFC 8785 (JCS) vs the strict KAV-C14N-1 profile

| | RFC 8785 JCS | KAV-C14N-1 (chosen) |
|---|---|---|
| Status | Informational, Independent Submission, June 2020 (spec §4.2, read 2026-12-01) | KAV profile in `manifest-spec.md` §4 |
| Handles | Any I-JSON: floats (ECMAScript number formatting), non-ASCII, escapes, UTF-16 key sort | Only what a manifest needs: ASCII, no escapes, integers ≤ 2^53−1 |
| Verifier needs | A full JCS implementation | A strict parser plus a ~20-line serializer |
| Divergence risk | Every feature is a place two implementations can disagree (float printing, surrogates, sort order) | Those features are excluded from the format |

**Why v0.1 chose strict:** a smaller format leaves fewer ways for two implementations to disagree. **Escape hatch:** for every valid v1 manifest, KAV-C14N-1 output *should* equal JCS output, because keys are ASCII, no string needs escaping, and integers print as plain digits. Agent 04 checked this on 5,000 random manifests against two JCS libraries with zero differences (observed, formal argument §5.4). The general claim remains a *hypothesis*. If it holds, v2 could move to JCS without re-signing old manifests.

### 4.2 Sign raw bytes then parse (chosen) vs parse, canonicalise, then verify

- **Parse-then-verify** (the approach in TUF's examples, among others): the verifier parses the received document, re-canonicalises the `signed` part and checks the signature over that. TUF's spec says that when calculating the digest of an object it uses the "canonical JSON" subdialect (established, TUF spec §Metaformat). Advantage: the signature can be embedded inside the JSON document. Cost: the **parser runs on unauthenticated bytes**, and security depends on the verifier's canonicaliser matching the signer's exactly.
- **Sign-then-parse** (RobotTrust): the signature is detached and covers the exact file bytes. The verifier checks it first and parses afterwards. Advantages: a minimal unauthenticated attack surface, and the canonicaliser is used only as a **check** (V12), never to reconstruct the signed message. Cost: a separate `.sig` file, and the file **must** already be canonical when it is signed. The signer enforces that (`manifest.py:111`).

### 4.3 Existing tools: GPG, minisign, Sigstore, TUF

| Tool | What it is (sourced) | Why not used as-is in v0.1 |
|---|---|---|
| **GPG / OpenPGP** | General-purpose signing and encryption with keyrings and a web of trust | A large, complex packet format and key-management model for a job that needs one key type and one message type. *My claims about GPG's complexity are not checked against RFC 9580 today (UNVERIFIED; the fetch was blocked).* |
| **minisign** | "A dead simple tool to sign files and verify signatures". It "uses the Ed25519 public-key signature system", and supports a trusted comment "that will be verified" (minisign README, retrieved 2026-12-01) | **Honest position: minisign signing our manifest file would provide most of C3.** It would not define *what* the manifest says (paths, sizes, safe-path rules, canonical form, reason codes), and those are what RT-H001 and RT-E001 test. A reasonable v0.2 question is whether to keep our own signature file or adopt minisign's. |
| **Sigstore (cosign)** | "Keyless signing" with "the Fulcio certificate authority and Rekor transparency log". The signer authenticates "via OIDC", and verifiers check "the expected certificate subject and certificate issuer" (cosign README, retrieved 2026-12-01) | It ties signatures to an **online identity provider and a public log**. That is valuable for open-source supply chains, but a fielded robot may verify offline, and an OEM may not want release metadata in a public log. It also adds infrastructure the experiment does not need. A candidate for later, *not* rejected on the merits. |
| **TUF** | "A framework for securing software update systems" (v1.0.37). Roles **root, targets, snapshot, timestamp**, each with keys and "a threshold of signatures". Metadata carries `expires`. It defends against rollback, indefinite freeze, mix-and-match and key-compromise attacks (TUF spec, retrieved 2026-12-01) | It is the right *eventual* model. Too much to build, explain and test on day one. |

### 4.4 The honest position: v0.1 is a teaching subset of TUF

Map RobotTrust v0.1 onto TUF's roles:

| TUF | RobotTrust v0.1 |
|---|---|
| Root role: signed, rotatable, threshold of keys; "the client-side of the framework MUST ship with trusted root keys" | `trust-root.json`: unsigned local file, edited by hand, no rotation |
| Targets role: "signs metadata that describes these files, not the actual target files themselves" | **The manifest. This is what v0.1 actually implements.** One key, threshold 1, no delegation |
| Snapshot role (prevents mix-and-match) | Absent |
| Timestamp role (prevents replay of stale metadata) | Absent. Hence test 10 |
| `expires` on all metadata | Absent. `created` is informational only |
| Thresholds and key-compromise resilience | Absent. One leaked key means total compromise until it is removed by hand (C6) |

So v0.1 is roughly **TUF's targets metadata with a single key and a static root**. It is not a competitor to TUF and makes no claim to be. Its value is that it is small enough for you to understand every line, and small enough for RT-E001 to test exhaustively. If you ever find yourself saying "RobotTrust is like TUF", say instead "RobotTrust v0.1 implements the targets-metadata subset of what TUF does".

---

## 5. Assumptions and failure cases

### 5.1 The assumptions behind an ACCEPT

From RT-H001 and the formal argument (§2):

| ID | Assumption | Type | If it fails |
|---|---|---|---|
| A1/A2 | SHA-256 is collision- and second-preimage-resistant | established primitive, assumed hard | A different file with the same digest passes V17 |
| A3 | Ed25519 is EUF-CMA secure **for honestly generated keys** | established (Brendel et al. 2021, via formal argument) | Forged manifests pass V5 |
| E1 | The trust root contains only intended, honestly generated keys | engineering assumption | **Everything fails**. See §5.2 |
| E2 | The private key is secret and used only for RobotTrust manifests | engineering assumption | The key holder is no longer the only possible signer |
| E3 | The code implements V1–V19 as specified, with one buffer and one root handle | engineering assumption, tested by 361 tests | Internal TOCTOU, wrong verdicts |
| E4 | The bytes later used equal the bytes verified | engineering assumption, **not provided** | Verify-then-use gap (C5) |

**EUF-CMA in one line:** even an attacker who can ask the key holder to sign any messages they choose cannot produce a valid signature on any *new* message. That is why test 4 (recompute the hash, keep the old signature) fails: the edited manifest is a new message.

### 5.2 Finding F1: low-order public keys, and why a "valid signature" can be meaningless

**Background (established).** Ed25519 public keys are points on the curve edwards25519. Honestly generated keys lie in the large prime-order subgroup of size L ≈ 2^252. The curve also has **8 small-order points**: the identity and points of order 2, 4 and 8. They have valid 32-byte encodings.

**What Agent 04 observed today** (formal argument §2.3 item 3; reproduced in this lesson's dry-run, see Exercise 7):
- `Ed25519PublicKey.from_public_bytes(01 00 … 00)` loads the **identity point** (the encoding of (0, 1)) **without error** in pyca 50.0.1.
- The 64-byte "signature" `R = identity, S = 0` then **verifies against every message**.

**Why, in your own algebra.** The check is `[S]B = R + [k]A`. With A = identity (so [k]A = identity for every k), R = identity and S = 0, the left side is [0]B = identity and the right side is identity + identity = identity. The equation holds **whatever the message is**, because the message enters only through k, and k is multiplied by a point that absorbs it.

**Why this does not contradict Ed25519's security proof.** EUF-CMA is a statement about keys produced by honest KeyGen. The identity point is not such a key: nobody holds a "private key" for it, because none is needed. The signature equation is satisfied, but "valid signature" was only ever *evidence of possession of the private key* **under the assumption that the public key is honest**. Break that assumption and the word "valid" means nothing.

**How it could happen in practice:** a placeholder key in a provisioning template, a copy-paste error, or an attacker who can write the trust root once. Agent 04 rated it **High**. It is the only configuration found where the property fails completely, and it fails **silently**: every release, forged or not, gets ACCEPT.

**The fix in the code** (`crypto.py:74-122`, called from `verify.py:147`):
- `public_key_problem` decodes the encoding as arithmetic on public data. It rejects y ≥ p (non-canonical), y in the set of small-order y-coordinates `{0, 1, p−1, y8, p−y8}`, x = 0 with the sign bit set, and any y with no valid x (off-curve, checked with Euler's criterion).
- The comment says openly that this is a reviewed exception to "no hand-rolled crypto". It can only **add** rejections. It never accepts anything pyca would reject.
- Tests: `tests/test_verify.py:97-140` (all small-order, non-canonical and off-curve encodings give `TRUST_ROOT_INVALID`), `tests/test_cli.py:156-160`, and `tests/adversarial/test_adv_ed25519_keys.py`.

**Remaining gap (stated in `crypto.py:112-114`):** *mixed-order* keys (a prime-order point plus a small torsion component) are not detected, because that needs a scalar multiplication. Honestly generated keys never have torsion. This is open question 2 below.

**Lesson:** a signature check is only as meaningful as the public key it is checked against. The trust root is not configuration trivia. It is the root of every guarantee.

### 5.3 Other failure cases you must be able to name

| Case | v0.1 behaviour | Category |
|---|---|---|
| Replay of an older authentic release (test 10) | **ACCEPT** unless `--release-id` and `--min-sequence` are given; v0.1 stores no state | Freshness, outside RT-H001's scope |
| Freeze (attacker withholds newer releases) | Undetectable | Freshness |
| Any trusted key signs any release line (F5) | ACCEPT unless `--release-id` is given | C3 scoping |
| Private key stolen | Attacker signs anything; ACCEPT until the key is removed by hand | C6 |
| Extra file dropped into the release dir | ACCEPT in non-strict mode; `UNLISTED_FILE` in `--strict` | C2 scope |
| File changed after verification | Undetected | C5 |
| Authentic but buggy or malicious release | ACCEPT | C8 |
| Symlink inside the release | `PATH_UNSAFE`; never followed | C2 |
| Attacker blocks or corrupts everything | REJECT (denial of service is always possible) | Availability |

### 5.4 What an ACCEPT is not

Spec §9: C1 (machine identity), C4 (hardware-rooted attestation), C5 (runtime integrity), C6 (credential lifecycle), C7 (authorization) and C8 (operational safety) are **not addressed**. An ACCEPT is a software verifier's statement about bytes it read from a disk. It is not a measurement by a hardware root of trust, and it says nothing about what a robot is running or how it will behave.

---

## 6. Hands-on exercises (run these yourself)

**Rules.** Before each command, **write down your predicted verdict and reason code**, then run it. Predictions and expected results are in the answer key; open it only after you have recorded your own. All of this uses **fresh throwaway keys in a temp directory**. Never reuse these keys, and never put them in the repo.

Setup (once per terminal):

```bash
REPO=/home/claude/kav-research                 # or your local checkout
export PYTHONPATH=$REPO/projects/robottrust/src
RT="python3 -m robottrust.cli"
W=$(mktemp -d); cd "$W"; echo "working in $W"
python3 $REPO/experiments/fixtures/generate_fixture.py release | tail -1
#   observe: fixture_digest must be c8a352518653152c8095aa730a574f901e131a04ed4c3f17117828c831d84c80
```

### Exercise 1: the honest pipeline

```bash
$RT keygen --out-dir keys --name publisher
$RT keygen --out-dir keys --name attacker > /dev/null
$RT trust-root keys/publisher.pub --label "Lesson publisher" -o trust-root.json
$RT manifest create release --release-id kav-demo-robot --sequence 2 --version 0.1.0 \
    --publisher-key keys/publisher.pub --created 2026-12-01T00:00:00Z -o m.json
$RT manifest sign m.json --key keys/publisher.key
$RT verify release --manifest m.json --signature m.json.sig --trust-root trust-root.json; echo "exit=$?"
```

Observe:
- `ls -l keys/`: what are the modes of `.key` and `.pub`, and why do they differ?
- `wc -c m.json m.json.sig`: is the sig exactly 202 bytes? `head -c 300 m.json`: are there any spaces or newlines? Are the keys alphabetical?
- Does the `key_id` printed by keygen equal `python3 -c "import hashlib;print(hashlib.sha256(bytes.fromhex(open('keys/publisher.pub').read().strip())).hexdigest())"`? Explain why it must.
- Which fields in the JSON result are non-null, and the exit code?

### Exercise 2: one flipped bit in a binary

```bash
cp -r release r2
python3 -c "
p='r2/install/kav_demo_base/lib/kav_demo_base/base_controller_node'
b=bytearray(open(p,'rb').read()); b[1000]^=0x01; open(p,'wb').write(b)"
$RT verify r2 --manifest m.json --signature m.json.sig --trust-root trust-root.json; echo "exit=$?"
```

Observe: the reason code, and the `path` field. Which step (V-number) failed? Why did size not catch it?

### Exercise 3: the "just recompute the hash" attack (RT-E001 test 4)

You are the attacker. You have the public key, as everyone does.

```bash
cp -r release r3
sed -i 's/max_linear_velocity: 1.2/max_linear_velocity: 9.9/' \
    r3/install/kav_demo_base/share/kav_demo_base/config/base_params.yaml
$RT manifest create r3 --release-id kav-demo-robot --sequence 2 --version 0.1.0 \
    --publisher-key keys/publisher.pub --created 2026-12-01T00:00:00Z -o m3.json
cmp m.json m3.json
$RT verify r3 --manifest m3.json --signature m.json.sig --trust-root trust-root.json; echo "exit=$?"
$RT verify r3 --manifest m.json  --signature m.json.sig --trust-root trust-root.json; echo "exit=$?"
```

Observe: the two reason codes, and which V-step produced each. Why is `release_id` null in one result but not the other? Why was the file size unchanged (and why does that not help the attacker)?

### Exercise 4: the attacker signs

```bash
$RT manifest sign m3.json --key keys/attacker.key -o m3.att.sig; echo "exit=$?"     # (a)
$RT manifest create r3 --release-id kav-demo-robot --sequence 2 --version 0.1.0 \
    --publisher-key keys/attacker.pub --created 2026-12-01T00:00:00Z -o m4.json
$RT manifest sign m4.json --key keys/attacker.key
$RT verify r3 --manifest m4.json --signature m4.json.sig --trust-root trust-root.json; echo "exit=$?"   # (b)
```

Observe: (a) which line of `manifest.py` refused, and why that refusal is a **convenience, not a security control**. Who could bypass it? (b) the reason code, and why the verifier never even tried the Ed25519 check.

### Exercise 5: same JSON, different bytes (canonicalisation)

```bash
python3 -c "import json;d=json.load(open('m.json'));open('m5.json','w').write(json.dumps(d,indent=2))"
python3 -c "import json;print('same value:', json.load(open('m.json'))==json.load(open('m5.json')))"
$RT verify release --manifest m5.json --signature m.json.sig --trust-root trust-root.json; echo "exit=$?"   # (a)
$RT manifest sign m5.json --key keys/publisher.key -o m5.sig; echo "exit=$?"                              # (b)
```

Now simulate a careless or compromised build step that signs whatever it is given, bypassing the signer's checks. Write this file yourself and **read every line before running it**:

```bash
cat > insider_sign.py <<'EOF'
import sys
from robottrust import crypto
from robottrust.canonical import SIGNING_PREFIX
from robottrust.manifest import signature_file_bytes
key = crypto.load_private_key(sys.argv[1])
data = open(sys.argv[2], "rb").read()
sig = crypto.sign(key, SIGNING_PREFIX + data)          # no validation at all
open(sys.argv[3], "wb").write(signature_file_bytes(crypto.key_id(key.public_key()), sig))
EOF
python3 insider_sign.py keys/publisher.key m5.json m5.sig
$RT verify release --manifest m5.json --signature m5.sig --trust-root trust-root.json; echo "exit=$?"   # (c)
```

Observe: three different outcomes for the same JSON *value*. For (c), the signature is genuinely valid, so which line rejected it, and why does it matter that it did?

### Exercise 6: replay (RT-E001 test 10)

```bash
python3 $REPO/experiments/fixtures/generate_fixture.py old --seed kav-rt-e001-fixture-v0.0.9 | tail -1
$RT manifest create old --release-id kav-demo-robot --sequence 1 --version 0.0.9 \
    --publisher-key keys/publisher.pub --created 2026-11-01T00:00:00Z -o m-old.json
$RT manifest sign m-old.json --key keys/publisher.key
$RT verify old --manifest m-old.json --signature m-old.json.sig --trust-root trust-root.json; echo "exit=$?"            # (a)
$RT verify old --manifest m-old.json --signature m-old.json.sig --trust-root trust-root.json \
    --release-id kav-demo-robot --min-sequence 2; echo "exit=$?"                                                       # (b)
$RT verify old --manifest m-old.json --signature m-old.json.sig --trust-root trust-root.json --min-sequence 2; echo "exit=$?"   # (c)
```

Observe: three different exit codes. For (a), was the verifier *wrong*? For (b), where did the number 2 come from, and who would supply it on a real robot? For (c), why is there no verdict at all?

### Exercise 7: F1, the identity key

Part A: see the library's raw behaviour (this is *why* the check exists).

```bash
cat > f1_demo.py <<'EOF'
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from robottrust import crypto
raw = bytes([1]) + bytes(31)                   # encoding of the identity point
pub = Ed25519PublicKey.from_public_bytes(raw)  # does pyca refuse it?
sig = bytes([1]) + bytes(31) + bytes(32)       # R = identity, S = 0
for msg in (b"hello", b"KAV-ROBOTTRUST-MANIFEST-v1\n{}", b"anything at all"):
    print(msg[:20], "verifies:", crypto.verify(pub, sig, msg))
print("robottrust check says:", crypto.public_key_problem(raw))
EOF
python3 f1_demo.py
```

Part B: try to get it into a trust root, both through the CLI and by hand.

```bash
printf '01%062d\n' 0 > evil.pub
$RT trust-root evil.pub -o evil-root.json; echo "exit=$?"
python3 - <<'EOF'
import hashlib, json
raw = bytes([1]) + bytes(31)
json.dump({"schema": "kav.robottrust.trustroot/1", "keys": [{"key_id": hashlib.sha256(raw).hexdigest(),
          "label": "placeholder", "public_key": raw.hex()}]}, open("evil-root.json", "w"), indent=2)
EOF
$RT verify release --manifest m.json --signature m.json.sig --trust-root evil-root.json; echo "exit=$?"
```

Part C: the counterfactual. Turn the check **off** in memory only (no file is modified) and forge a release with no private key at all.

```bash
cat > f1_forge.py <<'EOF'
import sys
from robottrust import crypto, verify
from robottrust.manifest import build_manifest, signature_file_bytes
crypto.public_key_problem = lambda raw: None            # simulate the code BEFORE the F1 fix
raw = bytes([1]) + bytes(31)
kid = crypto.key_id(raw)
data = build_manifest(sys.argv[1], release_id="kav-demo-robot", release_seq=99,
                      release_version="9.9.9", publisher_key_id=kid, created="2026-12-01T00:00:00Z")
open("forged.json", "wb").write(data)
open("forged.json.sig", "wb").write(signature_file_bytes(kid, bytes([1]) + bytes(63)))
print(verify.verify_release("evil-root.json", "forged.json", "forged.json.sig", sys.argv[1]).to_json_dict())
EOF
python3 f1_forge.py r3
```

Observe: in C, `r3` still contains the 9.9 m/s velocity edit from Exercise 3. Read the verdict, and then explain in one sentence why this is the most important exercise in the lesson.

### Exercise 8: strict vs non-strict

```bash
cp -r release r8; echo 'echo pwned' > r8/install/backdoor.sh
$RT verify r8 --manifest m.json --signature m.json.sig --trust-root trust-root.json; echo "exit=$?"
$RT verify r8 --manifest m.json --signature m.json.sig --trust-root trust-root.json --strict; echo "exit=$?"
```

Observe: the two verdicts. Does the non-strict result contradict RT-H001? (Re-read its "Accept iff" line.)

### Exercise 9 (stretch): read the tests

Run `cd $REPO/projects/robottrust && python3 -m pytest -q`. Then open `tests/test_verify.py:97-140` and explain to yourself what `SMALL_ORDER`, `NON_CANONICAL` and `OFF_CURVE` each contain, and why the test checks pyca's raw behaviour *as well as* the verifier's.

Clean up afterwards with `rm -rf "$W"`. The keys were throwaway.

---

## 7. Assessment (10 questions, easy → hard)

**Instructions.** Answer in writing, in your own words, **without** the answer key and without pasting code. Code references are welcome, such as "line 277 does X because Y". Save your answers as `founder/assessments/L-001-attempt-1.md` (create it yourself) and tell Agent 20.

**Adaptive rule.**
- Tier A = Q1–Q3, Tier B = Q4–Q7, Tier C = Q8–Q10.
- Start at Q1. If you answer all of Tier A fully without looking anything up, you may go straight to Tier B.
- If you miss **two questions in a row**, stop. Re-read the lesson sections listed for those questions, redo the matching exercise, and come back in a later session. Agent 20 will then give you *new* questions on the same topic rather than repeating these.
- A question counts as "unaided" only if you wrote the answer before opening the lesson again.

**Tier A: foundations**

**Q1.** (§1, Exercise 2) RobotTrust hashes files in 1 MiB chunks (`crypto.sha256_fd`) instead of reading the whole file and hashing it once. (a) Is the digest the same either way? Why? (b) Why stream at all? (c) In Exercise 2 one bit changed. Why did size not catch it, and why is SHA-256 guaranteed to?

**Q2.** (§1) In one paragraph: why does publishing a SHA-256 next to a file give no protection against an attacker who controls the download channel? What exactly has to be added, and what does the verifier then need to have obtained beforehand?

**Q3.** (§2.1–2.2, §3.2) What is a `key_id` in RobotTrust, how is it computed, and why does `load_trust_root` recompute it instead of believing the value in the file (`verify.py:150-152`)?

**Tier B: mechanism**

**Q4.** (§2.4, §3.7, Exercise 5) The pretty-printed manifest `m5.json` decodes to exactly the same Python dict as `m.json`. Explain why the verifier must still reject it even when the trusted key has signed it, using the words "byte string", "value" and "parser". Which line rejects it?

**Q5.** (§3.6) RT-E001 test 3 changed `release_seq` from 2 to 99 in the manifest and kept the old signature. Its reason code is `SIGNATURE_INVALID`, not `ROLLBACK_DETECTED` or `MANIFEST_MALFORMED`. Explain why, and give **two** reasons the designers put V5 before V6.

**Q6.** (§3.1) Point to the single line of `verify_release` that can return an ACCEPT, and explain why a bug that raises an unexpected exception inside `_check_artifact` cannot produce an ACCEPT. Then write (or describe) a two-line change to lines 309-310 that would make the verifier **fail-open**, and say what attack it would enable.

**Q7.** (§5.1, Exercise 3) State EUF-CMA in your own words, without symbols. Then use it to explain why the attacker in Exercise 3, who had the public key, the fixture and the ability to recompute every hash, still could not get an ACCEPT. Name the RT-H001 assumption that, if broken, would let them.

**Tier C: scope, claims and failure**

**Q8.** (RT-H001, RT-E001, Exercise 6) **Explain in your own words why test 10 (replay of an older authentic release) being ACCEPTed is not a falsification of RT-H001.** Your answer must refer to (i) the exact wording of the hypothesis and its falsification criterion, (ii) the prediction being recorded *before* the run, and (iii) what would change if someone widened the claim to include freshness. Finally, say why 10b passing does **not** mean "RobotTrust prevents rollback".

**Q9.** (§5.4) **Explain the difference between artifact verification (C2/C3) and remote attestation (C4/C5).** A prospective customer says: "So RobotTrust proves the robot is running the approved software." Write the two- or three-sentence correction you would send. Your answer must say *who* produces the evidence in each case, *what* the evidence is about (files on disk vs the state of a running machine), and *what* additional mechanism attestation needs that RobotTrust v0.1 does not have.

**Q10.** (§5.2, Exercise 7) (a) Using the equation `[S]B = R + [k]A`, explain why the identity public key makes `(R = identity, S = 0)` verify for every message. (b) Explain why this does **not** contradict Ed25519's EUF-CMA security, and what that tells you about the meaning of "valid signature". (c) Which line of `verify.py` calls the defence, and what residual gap does `crypto.py` admit? (d) In Exercise 3, a `SIGNATURE_INVALID` result still showed `key_id` and `key_label` but not `release_id`. Why is it safe to show the first two and not the third?

---

## 8. Common misconceptions to watch for

1. **"The hash proves the file is authentic."** It proves the file matches *a* digest. Authenticity comes from the signature over the digest list, and from trusting the right key.
2. **"The signature signs the files."** It signs `PREFIX ‖ manifest bytes`. Files are covered only *through* their SHA-256 digests in the manifest, which is why A1/A2 are needed as well as A3.
3. **"The key_id in the .sig file tells the verifier who signed."** It is an attacker-controlled lookup hint. Who signed is established only by V5 succeeding under a key from the trust root.
4. **"Valid signature means trustworthy."** Valid relative to *which* key? With a bad key (F1) every signature is valid. Even with a good key, it means "the key holder signed these bytes": not new, not safe, not intended for this robot.
5. **"Same JSON means same signature."** Signatures cover bytes. That is the entire reason for KAV-C14N-1 and V12.
6. **"Canonicalisation is a formatting nicety."** V12 is what makes interpretation unique. Without it, two parsers could read one signed manifest as listing different files.
7. **"MANIFEST_MALFORMED is what you'd see for a tampered manifest."** No. Tampering shows up as `SIGNATURE_INVALID`, because V5 comes first. `MANIFEST_MALFORMED` means the *trusted key* signed something bad.
8. **"Test 10 accepting means the experiment failed."** The prediction said it would accept. The hypothesis excludes freshness. It is a documented scope limit.
9. **"An ACCEPT means the robot runs this software."** It is a statement about files read from disk at one moment by a software verifier: C2/C3, not C4/C5. Nothing measured what was loaded, nothing was rooted in hardware, and files can change right after.
10. **"Fail-closed means it rejects a lot."** It means *unexpected conditions* produce a reject rather than an accept. A fail-closed verifier still accepts every honest release (RT-E001 test 1).
11. **"`created` is a timestamp proof."** It is a signed, informational claim by the publisher. It proves nothing about when signing happened or whether the release is current.
12. **"RobotTrust is like TUF."** v0.1 implements roughly the targets-metadata subset, with no snapshot, no timestamp, no expiry, no thresholds and no root rotation.
13. **"Non-strict ACCEPT with an extra file is a bug."** It matches RT-H001's accept rule (listed artifacts only). Whether deployments should *default* to strict is a policy question for you.
14. **"We hand-rolled crypto."** We did not. `public_key_problem` is validation arithmetic that can only add rejections. Signing and verification are pyca/OpenSSL. Still, it is a reviewed exception, and you should be able to say why it was allowed.

---

## Claims and evidence

| # | Claim | Label | Evidence / source |
|---|---|---|---|
| 1 | All exercise commands in §6 run as written and produce the outcomes recorded in the answer key | observed | Dry-run by Agent 20 in a scratch dir (`/tmp/l001.*`, not persisted), 2026-12-01, CPython 3.13, cryptography 50.0.1. Reproduce by running §6 |
| 2 | Line numbers and quoted code match `verify.py`, `canonical.py`, `crypto.py`, `cli.py`, `manifest.py` as of 2026-12-01 | observed | `cat -n` of each file in this session |
| 3 | pyca 50.0.1 loads the identity-point public key, and `(R=identity, S=0)` verifies on arbitrary messages | observed | Agent 04, `research/formal/rt-h001-security-argument.md` §2.3; reproduced by Agent 20 (Exercise 7A) |
| 4 | With `public_key_problem` disabled in memory, a release with no private key behind it gets ACCEPT | observed | Agent 20 dry-run of Exercise 7C, 2026-12-01 |
| 5 | robottrust test suite: 361 passed, 1 skipped, 1 xfailed | observed | `python3 -m pytest -q` in `projects/robottrust`, 2026-12-01. The first run in this session showed 1 failure (`test_adv_canonical.py::…[key_order]`) that did not reproduce in a full re-run or in 25 isolated re-runs; cause not investigated (possibly concurrent edits by another agent). UNVERIFIED cause |
| 6 | RT-E001 tests 3, 4, 7, 8a report SIGNATURE_INVALID; test 10 ACCEPT; 10b ROLLBACK_DETECTED | observed | `experiments/RT-E001/RT-E001.md`, `results.json` (Agent 12) |
| 7 | SHA-256 collision/second-preimage resistance; Ed25519 EUF-CMA for honest keys; RFC 8032 verification equation and S < L check | established | FIPS 180-4; RFC 8032 §5.1.7; Brendel et al., IEEE S&P 2021, as cited in the formal argument (not re-read by Agent 20) |
| 8 | edwards25519 has 8 small-order points | established | RFC 7748 / RFC 8032 curve cofactor 8; as used in `crypto.py:84-87` and tested in `tests/adversarial/test_adv_ed25519_keys.py`. Primary text not re-read today |
| 9 | TUF v1.0.37 defines root, targets, snapshot, timestamp roles with signature thresholds; `expires` field; defends rollback, indefinite-freeze, mix-and-match; uses canonical JSON for digests; "MUST ship with trusted root keys" | established | `theupdateframework/specification` `tuf-spec.md` (raw.githubusercontent.com), retrieved 2026-12-01, sha256 `87c71362…71ff` |
| 10 | minisign: "dead simple tool to sign files", uses Ed25519, trusted comment "that will be verified" | established (project README) | `jedisct1/minisign` README, retrieved 2026-12-01, sha256 `652c531d…3576` |
| 11 | cosign keyless signing uses Fulcio CA, Rekor transparency log and OIDC identity | established (project README) | `sigstore/cosign` README, retrieved 2026-12-01, sha256 `69f7d299…0530` |
| 12 | OpenPGP/GPG is a large, complex format and key model | assumption | RFC 9580 fetch blocked by proxy. UNVERIFIED |
| 13 | JSON parsers have historically had bugs around duplicates, depth, numbers and Unicode | assumption | General knowledge, not sourced here. UNVERIFIED. The design does not depend on it |
| 14 | RFC 8785 is Informational / Independent Submission (June 2020) | established | As read by Agent 06, spec §4.2. Not re-read by Agent 20 |
| 15 | KAV-C14N-1 = JCS for all valid v1 manifests | hypothesis (strongly supported) | Agent 04, 5,000-sample check, formal argument §5.4 |
| 16 | "v0.1 ≈ TUF targets metadata with one key and a static root" | assumption (Agent 20's structural comparison) | Compare §4.4 table against the TUF spec; not reviewed by Agent 11/13 |
| 17 | Nothing in the pipeline is a KAV discovery | established | Spec header; AGENTS.md §2.3 |

## Open questions for the founder

1. **Default to strict?** Non-strict ACCEPT with an extra `backdoor.sh` (Exercise 8) matches RT-H001, but is it the right *default* for the CLI? Your call. It is a policy choice, not a bug.
2. **Mixed-order keys.** `crypto.py` admits it does not detect prime-order-plus-torsion keys. Should v0.2 add the scalar-multiplication check (`[L]A == identity`), and would that still count as "validation only, not hand-rolled crypto"?
3. **minisign vs our own `.sig` format.** Would adopting minisign's signature container (keeping our manifest spec) reduce what we must maintain and explain? I recommend you read the minisign README yourself before deciding.
4. **Who supplies `--min-sequence` on a robot?** Exercise 6 shows the floor works only if something stores the last-seen sequence. Is that a v0.2 RobotTrust feature (local state), or is it explicitly delegated to the update agent? This decides whether freshness enters a future hypothesis.
5. **Spec wording on result fields.** Spec §7.3 says `key_id` and `key_label` are set "from V5 onward". The code sets them right after V4 succeeds, so a V5 failure reports them (Exercise 3). I read this as consistent with the spec, since the values come from the trust root, but Agent 06 should confirm the intended reading.
