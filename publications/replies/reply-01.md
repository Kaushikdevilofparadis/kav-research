---
task: H4-community-map
agent: "19"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# Draft reply 01: Open AD Kit #215 (release evidence binding)

- Thread: https://github.com/autowarefoundation/openadkit/issues/215
- Status when retrieved (2026-12-01): **open**, opened 2026-11-17 by `oguzkaganozt`, 0 comments, no linked PRs. Recent.
- Gate: G2. Do not post without founder approval. The founder must personally check every technical statement below against the repo's actual `validate_release.sh` and `create-manifest.sh`, which this agent did **not** read.

## The thread's actual question (paraphrased)
The release gate checks that images passed scanning and evidence, but six links are loose. (1) Evidence is tied to build tag and commit, not to image digests, so re-running a job can ship new digests under old evidence. (2) Scan age is not limited. (3) Build tools float. (4) There is no provenance, signature or SBOM, and `create-manifest.sh` drops BuildKit provenance. (5) `install-compose.sh` gets its checksum from the same release as the binary. (6) `release/*` branches and tags are unprotected. "Done when a release can only ship images that its own scan and evidence ran, built with pinned tools."

## Draft reply

> Nice write-up. Item 1 seems like the one the others depend on, so a few thoughts on it plus the freshness and checksum items:
>
> **1. Bind evidence to digests, not to a hash of build-metadata.** Hashing `build-metadata.json` into `evidence-summary.json` works only if that file lists every image digest and cannot be overwritten by a re-run under the same name. A tighter version: have the scan/evidence job write the exact `repo@sha256:…` digests it ran against into `evidence-summary.json`, and have `validate_release.sh` require **set equality** between those digests and the digests in the release manifest. Not "tag matches", and not "at least one matches". A re-run that pushes new digests then fails the gate by construction, with no timing window.
>
> If you add signing/provenance (item 4) anyway, you can go one step further and attach the scan result as an attestation *to the digest itself* (in-toto statement with the image digest as subject, e.g. via `cosign attest` or GitHub artifact attestations). The evidence then travels with the image, and the gate verifies "this digest has a scan attestation from our workflow identity" instead of correlating files across jobs.
>
> **2. Freshness.** Record in the evidence the scanner version and the vulnerability-DB timestamp/version used, and have the gate reject evidence older than N days *at promotion time*. Alternatively, rescan the exact release digests during promotion. Either way the rule becomes checkable rather than implied by artifact retention.
>
> **5. Checksums from the same release.** Agreed. Pinning in the repo moves trust to the repo's history, so it depends on item 6 (protected branches/tags) to mean much. Worth doing 6 alongside 5.
>
> **4. Dropped BuildKit provenance.** If `create-manifest.sh` assembles a multi-arch index from per-arch images, check whether the attestation manifests survive that step. If they don't, attaching provenance/signature to the final index digest after creation may be simpler than preserving the per-arch ones. (I haven't read your script, so treat this as a thing to check, not a diagnosis.)
>
> One scoping note for the docs: a signature plus provenance shows *which workflow built this digest from which commit*. It doesn't show the image is free of vulnerabilities or behaves correctly. Saying that explicitly in `verification.md` tends to prevent over-reading later.
>
> _Disclosure (include only if RobotTrust is public and relevant at posting time): I work on KAV Research, which is prototyping signed release manifests for robot software. Nothing here depends on that._

## Self-check
- Answers the actual question: yes, gives concrete mechanisms for items 1, 2, 4 and 5 and links 5 to 6.
- Promotion: none in the body. The disclosure line is optional.
- Unverified technical points: the internals of the repo's scripts (not read); whether `create-manifest.sh` uses `buildx imagetools` (stated as a conditional).
