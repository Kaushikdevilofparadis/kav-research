---
task: H4-community-map
agent: "19"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# Draft reply 03: "Is OTA for ROS 2 robots a solved problem?"

- Thread: https://discourse.openrobotics.org/t/is-ota-for-ros-2-robots-a-solved-problem/58933
- Status when retrieved (2026-12-01): open. Opened 2026-10-18 by `maxh1t`. Last reply 2026-10-23, about 5 weeks ago. Recent.
- Gate: G2. The vendor-flag norm from thread 57050 applies here too, so keep the reply technical.

## The thread's actual question (paraphrased)
The author built a Raspberry Pi updater that pulls container images from GitHub releases, health-checks them, and rolls back on failure. They found it harder than plain Docker, and the updater can't update itself. They ask production operators what they use and what pain points remain with Mender, balena, etc. Replies say signed releases are a requirement (without explaining how) and describe OSTree + Uptane/Aktualizr (Toradex). Nobody explains how signing works in practice for ROS 2 container updates, or how to verify which version is actually running.

## Draft reply

> Not an operator answer, but on the parts that stayed open (signing, self-update, knowing what's running), here's what I'd add to a GitHub-releases + containers setup like yours:
>
> **Pin and verify by digest, on the robot.** Pulling `image:tag` trusts whoever can move the tag. Have the release publish a small manifest listing `image@sha256:…` digests, sign it (or sign the images, e.g. with cosign), and have the robot verify the signature **before** switching. "CI checked it" isn't enough on its own. With Sigstore keyless signing, also pin the expected signer identity (workflow and issuer), otherwise "has a valid signature" means "signed by anyone". Robots that are often offline can verify against a stored bundle and trust root.
>
> **A signature alone doesn't stop rollback or freeze.** An attacker or a stale mirror can serve an *older, validly signed* release, or simply keep serving nothing new. The standard fixes are signed metadata that is versioned (reject versions lower than what you've installed) and expires (reject stale metadata). That's what TUF formalises, and Uptane (which Daniel mentioned) extends it to multi-ECU systems, which is a close match for a robot with a computer plus MCUs. ENISA's November 2026 technical advisory on secure update mechanisms lists the same controls (anti-rollback counters, metadata expiry, binding multi-artefact releases together to prevent mix-and-match), if you want a checklist that isn't tied to one tool.
>
> **Self-updating updater.** The usual answer is to make the updater something you don't update the same way: ship it inside the immutable OS image (OSTree / A/B), as Daniel described, so it updates with the OS. Or use a tiny, rarely-changed stage-0 that can only verify and swap the updater.
>
> **Knowing what's running.** Have the robot report the digests it is *actually running* (from the container runtime, not the config it was told to run) next to the release it thinks it's on. Log which digest it rolled back *to*. When something fails in the field, that's the first question, and it's cheap to answer if you record it from day one.
>
> _Disclosure (include only if RobotTrust is public at posting time and the founder judges it directly relevant): I'm at KAV Research, working on an open-source prototype for signing and independently verifying robot release manifests. It covers the "pin and verify" step only, not rollback protection or runtime attestation._

## Self-check
- Answers the actual question: yes, on the parts left unanswered (signing in practice, rollback/freeze, self-update, version verification). It doesn't pretend to be an operator survey.
- Promotion: optional disclosed line, scoped down to what v0.1 actually does.
- Sources behind claims: ENISA advisory v1.0, Nov 2026 (retrieved, see communities.md §2.7). TUF/Uptane roles are established (theupdateframework.io, uptane.org). Cosign identity pinning and offline bundles are general knowledge; check against current Sigstore docs before posting.
