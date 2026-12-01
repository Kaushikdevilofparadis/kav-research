---
task: H2-first-principles
agent: "03"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# Trust decomposition: "Is this robot's software trustworthy?"

*Program PR-002 · Categories discussed: C1–C8 · Type: educational explainer + proposal (not a result)*

## 0. Why the question must be decomposed

"Is this robot's software trustworthy?" is not one question. Nobody can answer it directly. A verifier can only check **specific claims** against **specific evidence** under **specific trust roots**, and a relying party then applies a **policy** to the outcome. Anything not reduced to such a claim is, at present, answered by reputation or by nobody.

Scope note (observed): RobotTrust v0.1 is **specified but not yet implemented** in this repository (`projects/robottrust/README.md`: "Status: not yet implemented in this repository"). Every statement below about v0.1 refers to its *specified* scope (that README plus `research/hypotheses/RT-H001.md`), not to tested code.

## 1. Model: claims, evidence, verifiers, trust roots, policies

### 1.1 Elements

| Element | Definition used here | Example in RobotTrust v0.1 |
|---|---|---|
| **Claim** | A proposition about the machine or its software that someone asserts and someone else may check. | "File `nav/planner.so` has SHA-256 *d* and size *n*." |
| **Asserter** | The party that makes the claim and binds itself to it (usually by signing). | The publisher, via the Ed25519 signature over the manifest. |
| **Evidence** | Data the verifier receives that the claim can be checked against. | Artifact bytes; manifest; signature. |
| **Verifier** | The party that checks evidence against claims and emits a result. | The `robottrust verify` process. |
| **Trust root** | What the verifier accepts *without* checking in this transaction. | The configured publisher public key; the verifier binary; its config; SHA-256/Ed25519 hardness. |
| **Policy** | The rule that turns verification results (plus context) into a decision. | v0.1 has only an *appraisal* rule (accept iff all checks pass); no *action* policy. |
| **Relying party** | The party that acts on the result and bears the consequence if it is wrong. | Not defined by v0.1 (could be a fleet operator, an integrator, a site owner). |

This vocabulary closely tracks the IETF RATS architecture (established, RFC 9334), which separates the roles **Attester** (produces Evidence), **Verifier** ("appraises the validity of Evidence about an Attester and produces Attestation Results to be used by a Relying Party"), **Relying Party** (uses Attestation Results "to apply application-specific actions, such as authorization decisions"), **Endorser** and **Reference Value Provider** (typically manufacturers), and distinguishes the Verifier's *Appraisal Policy for Evidence* from the Relying Party's *Appraisal Policy for Attestation Results*. RFC 9334 §7 frames trust as "a choice made about another system", expressed by storing trust anchors (an authoritative entity represented by a public key and associated data) in a trust anchor store. Source: https://www.rfc-editor.org/rfc/rfc9334.html (retrieved 2026-12-01). None of this is a KAV contribution.

Important mapping difference (own analysis): v0.1 is **not** RATS attestation. In v0.1 the evidence comes from the *publisher*, not from the *machine*. The robot is never an Attester. In RATS terms the manifest is closer to signed **Reference Values** than to **Evidence**. v0.1 can say what the release should be. It cannot say what the robot is running.

### 1.2 The chain of questions

Each link below is a separate claim with its own asserter, evidence and trust root. A verifier that answers link *k* says nothing about link *k+1*.

| # | Question | Who asserts | Who checks | What the checker must already trust | Category |
|---|---|---|---|---|---|
| Q1 | Was this source what the publisher intended to ship (reviewed, unbackdoored)? | Developers / reviewers | Code review, CI | Reviewers, VCS host | outside C1–C8 (see §5) |
| Q2 | Were these binaries built from that source by an uncompromised build? | Build platform (provenance) | Provenance verifier / rebuilder | Builder identity; or reproducibility + independent rebuilder | outside C1–C8 (see §5) |
| Q3 | Did a trusted publisher issue this set of bytes as a release? | Publisher (signature) | Release verifier | Publisher public key; signature scheme | C3 |
| Q4 | Are these bytes the bytes the manifest describes? | — (mathematical check) | Release verifier | Hash function | C2 |
| Q5 | Is this the current, intended release, and is the publisher key still valid? | Publisher / update authority | Verifier with version/expiry/revocation state | Clock or monotonic state; revocation channel | C3 + C6 |
| Q6 | Which physical machine is this? | Machine (device key) / manufacturer (endorsement) | Identity verifier | Manufacturer endorsement root; key custody on device | C1 |
| Q7 | Did *this machine* load *these* bytes at boot? | Machine's root of trust | Remote attestation verifier | Hardware RoT; endorsements; reference values (= Q3/Q4 outputs) | C4 |
| Q8 | Is it still running them now, with the intended configuration? | Machine runtime measurement | Runtime verifier | Runtime measurement mechanism; freshness | C5 |
| Q9 | Is this machine permitted to perform this action, here, now? | Operator / site authority | Policy engine | Policy author; inputs from Q3–Q8; clock | C7 |
| Q10 | Will it behave safely? | Manufacturer / integrator safety case | Assessor, testing, monitoring | Hazard analysis; test coverage | C8 |

v0.1 answers **Q3 and Q4 only**, for the listed files only, and only on the copy of the bytes the verifier was given.

## 2. Mapping RobotTrust v0.1 onto C1–C8

| Cat | Status | Why |
|---|---|---|
| **C1 Machine identity** | **Not covered** | The only key in v0.1 identifies the *publisher*. The verifier learns nothing about which robot holds the files. The Ed25519 "identity demo" mentioned in the README is not part of the v0.1 verify path. |
| **C2 Artifact integrity** | **Covered, for listed artifacts, on the verified copy** | Size and SHA-256 per listed file. Covered only if (a) every file that affects execution is listed (open: does v0.1 reject *unlisted extra* files in the release directory? RT-H001 only requires every *listed* file to match), (b) the bytes checked are the bytes later executed (§3.5), and (c) SHA-256 second-preimage resistance holds (assumption). |
| **C3 Release authenticity** | **Partially covered** | Origin: covered, given a correctly configured trusted key. Not covered: freshness or rollback (RT-H001 predicts test 10 replay is *accepted*), freeze, mix-and-match across releases, single-key compromise (no threshold), and which release is *intended* for this robot. TUF (established, below) is the reference design for these gaps. |
| **C4 Hardware-rooted attestation** | **Not covered** | No root of trust, no boot measurement, no machine-generated evidence. Artifact verification is not attestation (charter §10, AGENTS.md §2.4). |
| **C5 Runtime integrity** | **Not covered** | Verification is a point-in-time check of files at rest. It says nothing about loaded code, memory, plugins loaded later, or configuration read at launch. |
| **C6 Credential lifecycle** | **Not covered** | Trust roots are static config. No key expiry, rotation, revocation, or compromise recovery. A leaked publisher key stays valid until someone edits every verifier's config by hand. |
| **C7 Authorization** | **Not covered (supplies one input)** | v0.1 emits accept or reject plus a reason code. Accepting does not authorize any action. No policy says what a robot may do given a result, an outdated release, or a verifier outage. |
| **C8 Operational safety** | **Not covered** | An authentic, intact release can still be unsafe. A correct signature is fully compatible with a dangerous bug. |

Net (own analysis): v0.1 is a **C2 + part of C3** mechanism. That is a legitimate, useful scope. Any wording that suggests more, such as "trusted robot software" or "verified robot", would be an overclaim.

## 3. Hidden assumptions and how each fails

Each assumption is something the verifier must trust without checking. Labels: all failure modes below are **own analysis** unless a source is given.

### 3.1 Key custody (publisher private key)
- **Assumed:** only the legitimate publisher can produce valid signatures (RT-H001 attacker model).
- **Fails when:** the key sits on a developer laptop or CI runner that is compromised, or is exfiltrated through backups, logs or a misconfigured repository. The attacker then signs malicious releases that v0.1 **accepts with no anomaly**. RT-E001 cannot detect this by design.
- **What limits damage (established):** threshold signatures and role separation. TUF states that "an attacker, who is able to compromise a single key or less than a given threshold of keys, cannot compromise clients" — https://theupdateframework.github.io/specification/latest/ (retrieved 2026-12-01). v0.1 has one key and no threshold.

### 3.2 Trust-root distribution
- **Assumed:** the verifier's trusted public key was obtained "out-of-band" and is the genuine one (RT-H001 §Operationalisation).
- **Fails when:** the key is delivered over the same channel as the release (same repository, same download page, same USB stick). The attacker then replaces both, and the check becomes circular. The same happens if verifier config is writable by whoever can write artifacts, or if an integrator bundles several vendors' keys and one is substituted. **Across organisational boundaries**, the charter's central case, nobody has yet named who distributes trust roots to whom. This is the least specified part of the system.

### 3.3 Clock trust
- **Assumed (implicitly, by any future expiry or freshness rule):** the verifier's clock is roughly correct.
- **Fails when:** robots start up offline, have no RTC battery, sit on isolated site networks, or take time from an unauthenticated NTP source. A clock moved backwards revives expired metadata. A clock moved forwards can deny service. v0.1 makes no time checks, so it does not depend on the clock today, but it also cannot detect freeze or replay.
- **Established context:** RFC 9334 §10 says timestamp-based freshness relies on synchronized, trustworthy clocks, and describes nonces and epoch IDs as alternatives that need no clock at the endpoint (source above). TUF uses expiry to detect freeze attacks: "Clients MUST NOT trust an expired file" (source above).

### 3.4 Configuration integrity
- **Assumed:** the release artifacts determine what the software does.
- **Fails when:** behaviour depends on inputs outside the manifest, such as launch files, parameter YAML, robot description files, maps, environment variables, calibration data, or DDS/security configuration. An attacker, or a careless technician, changes a speed limit or a safety-zone parameter. Every artifact still verifies. For robots this may be the **dominant** uncovered surface (hypothesis, RQ2). It also has no clear home in the charter's categories (§5).

### 3.5 Verify-to-execute gap (TOCTOU)
- **Assumed:** the bytes verified are the bytes executed.
- **Fails when:**
  - files are modified after `verify` returns and before or while they are loaded;
  - the verifier checks one copy (on a laptop or in CI) and a different copy is deployed;
  - the loader resolves to a different path than the one verified (symlinks, search paths, overlay filesystems, `LD_LIBRARY_PATH`, Python import path);
  - code is loaded lazily later (plugins, `pluginlib`-style dynamic loading — UNVERIFIED for specific ROS 2 behaviour; check ROS 2 docs).
  
  v0.1 produces a verification result with no binding to execution. Closing this gap requires either executing from an immutable, verified store, or measuring at load time. The second option is C4 or C5 territory.

### 3.6 Build-system integrity
- **Assumed (implicitly):** what the publisher signs is what the publisher meant to ship.
- **Fails when:** the build host or CI is compromised. The publisher then faithfully signs a backdoored binary. A signature proves *who* vouched for the bytes, not *how* they were made. SLSA (established) treats build tampering as a separate threat, "an adversary introduces an unauthorized change to a build output through tampering of the build process". SLSA lists among its threats getting a trusted control plane to sign false provenance, and notes that "provenance is only a claim that a particular artifact was built, not that it was published to a particular registry". Source: https://slsa.dev/spec/v1.0/threats (retrieved 2026-12-01).

### 3.7 Reproducible builds
- **Assumed (if used as a mitigation for 3.6):** an independent party can rebuild the release and get identical bytes.
- **Established definition:** "A build is reproducible if given the same source code, build environment and build instructions, any party can recreate bit-by-bit identical copies of all specified artifacts." Source: https://reproducible-builds.org/docs/definition/ (retrieved 2026-12-01).
- **Fails when:**
  - the build embeds timestamps, paths or nondeterministic ordering (common in C++/CMake stacks such as ROS 2 — UNVERIFIED how common; needs measurement);
  - the "same build environment" itself is untrusted, because the toolchain or base image was compromised upstream, so both builds agree on a bad result;
  - nobody actually performs the independent rebuild. Reproducibility only helps if someone independent runs it.

  v0.1 does not address reproducibility.

### 3.8 Verifier and platform integrity
- **Assumed:** the verifier binary, its Python runtime, the `cryptography` library and the OS running it are uncompromised.
- **Fails when:** the verifier runs **on the robot it is judging**. If the robot is compromised, it can report "accept" for anything. The verifier is then part of the system under test. This is circular, and only hardware-rooted measurement (C4) breaks the circle.

### 3.9 Cryptographic assumptions
- **Assumed:** SHA-256 second-preimage and collision resistance; Ed25519 unforgeability (RT-H001). These are standard assumptions, not KAV results. The more realistic failure is in **implementation and encoding**: non-canonical manifest bytes, path normalisation differences between signer and verifier, or parsing ambiguity. That is why the README requires the canonical serialisation to be specified before any signing code is written.

## 4. Three falsifiable research questions beyond RT-H001

These are proposals. None has been run. Costs are rough estimates (prediction).

### RQ1 — Does install-time verification leave an exploitable verify-to-execute gap on a ROS 2 robot? (C2, toward C5)
- **Hypothesis (RT-H002 candidate):** On a ROS 2 system where artifacts are verified with v0.1 and then launched normally, an attacker with write access as the robot's runtime user can make code that is not in the manifest execute while `verify` still reports *accept*. Possible routes: post-verify file swap, a search-path or symlink redirect, or a lazily loaded plugin. In at least 3 of 5 defined attack variants this succeeds. Executing only from a verified, read-only, content-addressed copy reduces this to 0 of 5.
- **Falsified if:** (a) fewer than 3 of 5 variants succeed against the baseline, meaning the gap is not material under this attacker model; or (b) the read-only, content-addressed mitigation still allows at least 1 variant, meaning the proposed fix is insufficient. Pre-register both thresholds before running.
- **Cost:** about 1–2 founder-weeks. Laptop plus a ROS 2 container (Docker), no hardware, no spend. Depends on the v0.1 implementation existing first.

### RQ2 — How much of a robot's safety-relevant behaviour lives outside the software release? (configuration integrity; charter gap)
- **Hypothesis:** For representative open-source ROS 2 navigation or manipulation stacks, ≥30% of parameters that bound physical motion (speed limits, acceleration, footprint and inflation, safety zones, joint limits) are set in files that are not part of the built package artifacts. Examples are site launch files, parameter overrides and maps. A manifest that covers only package artifacts therefore leaves them unprotected.
- **Falsified if:** across ≥3 stacks, the share of such parameters outside package artifacts is <10%, or standard deployment practice already places them inside versioned, signed release artifacts.
- **Method:** desk study of stack documentation and example configs, plus a container experiment that changes one external parameter and shows that verification still passes while behaviour changes in simulation. The 30% and 10% thresholds are guesses and should be fixed before data collection. Which stacks to use is UNVERIFIED and is for Agent 08 to propose.
- **Cost:** about 1 week of desk work plus 2–3 days in simulation. No spend.

### RQ3 — Can rollback be detected without trusted time, and what does each freshness policy cost? (C3 + C6)
- **Hypothesis:** A signed, monotonic release version plus a verifier-local high-water mark rejects 100% of RT-E001-style rollback replays while verifier state persists, and needs no clock. It accepts rollbacks after verifier state is reset (re-imaging, a new verifier, a replacement controller). TUF-style expiry plus a frequently re-signed freshness statement detects replay after reset, but only when the clock error is smaller than the expiry window.
- **Experiment:** a factorial grid of policy {none, high-water, expiry, both} × verifier state {persisted, reset} × clock {correct, skewed beyond the window} × attack {replay old release, freeze on current}. Measure accept and reject outcomes.
- **Falsified if:** high-water mark accepts any rollback with persisted state; **or** expiry fails to reject replay after reset with a correct clock; **or** the "both" policy fails in any cell where either component alone succeeds.
- **Novelty warning:** the mechanisms are established (TUF; RFC 9334 freshness). The only possible contribution is a measured robot-specific trade-off, especially the "state reset" and "offline clock" cells that field robots hit. This may turn out purely confirmatory, and that is acceptable.
- **Cost:** about 3–5 days. It extends RT-E001 with no new infrastructure.

## 5. Ways this decomposition could be wrong

1. **The charter categories may be incomplete (most likely error).** Two failure surfaces found above have no category:
   - *build/source provenance* (Q1, Q2: §3.6, §3.7);
   - *configuration integrity* (§3.4).
   
   Folding them into C2 ("are these bytes the bytes described?") hides the fact that *someone must decide what to describe*. If C1–C8 is treated as complete, these gaps will be reported as "covered by C2" when they are not.
2. **The categories may not be orthogonal.** C5 (runtime integrity) arguably re-asks C2 at execution time, and C7 depends on outputs of C1–C6. The table in §1.2 presents a chain. Real systems may have feedback, for example authorization decisions that change which configuration loads. In that case the chain view understates how the categories interact.
3. **Evidence may not drive real trust decisions.** The model assumes a relying party that consumes verifier output. In practice, decisions about whether a robot may operate on a site may be made through contracts, insurance, certification and liability, not through per-action evidence checks. If so, the founding thesis (charter §3) is weaker than assumed, and the useful output is *audit evidence for humans*, not machine-evaluated policy. This is testable through customer discovery, not cryptography.
4. **Placing the verifier wrongly.** I treated "independent verifier" as an off-robot party. If KAV's actual deployment runs the verifier on the robot, most of §2 still holds but §3.8 becomes the dominant failure. In that case v0.1's guarantees are much weaker than the table suggests.

## Claims and evidence

| # | Claim | Label | Evidence / source |
|---|---|---|---|
| 1 | RobotTrust v0.1 is specified but not implemented in this repo. | observed | `projects/robottrust/README.md` |
| 2 | v0.1 addresses C2 (listed artifacts, verified copy) and part of C3 (origin, not freshness). | assumption / own analysis of specified scope | `research/hypotheses/RT-H001.md`; README; untested until code exists |
| 3 | v0.1 does not address C1, C4, C5, C6, C7, C8. | own analysis | §2 reasoning; RT-H001 "would not prove" list |
| 4 | RATS defines Attester, Verifier, Relying Party, Endorser, Reference Value Provider roles; trust is expressed via trust anchors; freshness via timestamps, nonces, epoch IDs. | established | RFC 9334, https://www.rfc-editor.org/rfc/rfc9334.html (retrieved 2026-12-01) |
| 5 | In RATS terms, v0.1's manifest resembles signed reference values, not attestation evidence. | own analysis | §1.1 |
| 6 | Threshold signatures limit single-key compromise; expiry detects freeze; TUF addresses rollback and mix-and-match. | established | TUF spec, https://theupdateframework.github.io/specification/latest/ (retrieved 2026-12-01) |
| 7 | Signing does not protect against a compromised build; provenance is a claim about building, not publication. | established | SLSA v1.0 threats, https://slsa.dev/spec/v1.0/threats (retrieved 2026-12-01) |
| 8 | Definition of reproducible build. | established | https://reproducible-builds.org/docs/definition/ (retrieved 2026-12-01) |
| 9 | Hidden-assumption failure modes in §3 (custody, distribution, clock, config, TOCTOU, verifier-on-robot). | own analysis | §3; well-known in the security literature, but no specific primary source retrieved here → specific literature citations UNVERIFIED (Agent 02 to source) |
| 10 | ROS 2 lazily loads plugins / CMake builds are commonly non-reproducible. | UNVERIFIED | Needs ROS 2 docs and reproducible-builds data |
| 11 | Configuration outside release artifacts controls a large share of safety-relevant behaviour (≥30%). | hypothesis | RQ2; untested |
| 12 | Install-time verification leaves an exploitable gap on ROS 2. | hypothesis | RQ1; untested |
| 13 | High-water mark detects rollback without a clock but fails on state reset. | hypothesis (strongly expected from established TUF design) | RQ3; untested |
| 14 | Cost estimates for RQ1–RQ3. | prediction | Founder's time; no hardware or spend assumed |

## Open questions for the founder

1. **Charter gap:** should build provenance and configuration integrity become explicit categories (for example C2a and C2b, or a new C9), or be declared out of scope for PR-002?
2. **Where does the verifier run?** Is v0.1's verifier off-robot (integrator or operator laptop or CI), on-robot, or both? The answer changes which assumptions dominate (§3.8).
3. **Who distributes trust roots across organisations?** In the target scenario (vendor → integrator → site operator), who holds which public key, and how does a site operator learn it?
4. **Unlisted files:** should v0.1 reject files in the release directory that are not in the manifest? RT-H001 is silent on this, and it decides whether C2 is "covered" or only "partially covered".
5. **Which RQ next?** My suggestion is RQ3 first (cheap, extends RT-E001), then RQ1 once v0.1 code exists. RQ2 can run in parallel as desk research. This is your decision.
