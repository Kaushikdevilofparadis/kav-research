---
task: H4-community-map
agent: "19"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# Draft reply 04: "Should robot software have execution authorization separate from deployment?"

- Thread: https://discourse.openrobotics.org/t/should-robot-software-have-execution-authorization-separate-from-deployment/57585
- Status when retrieved (2026-12-01): open. Opened 2026-08-21 by `RLSOK`. 7 replies, of which 6 are the author's own updates. Last activity 2026-09-22, about 10 weeks ago. Recency is borderline.
- **Context warning:** an early reply (`mjcarroll`) said the project's purpose was unclear and suspected heavy LLM-generated content, linking the ROS AI-contribution guidelines. Any KAV reply must be short, specific and written or verified by the founder. A verbose AI-sounding reply here would hurt KAV's reputation.
- Gate: G2. Also decide whether to engage at all. RLSOK's project overlaps with KAV's charter (release identity, revocation, config binding); see the open questions in H4-community-map.md.

## The thread's actual question (paraphrased)
Original question: do ROS 2 users have an execution-authority layer separate from deployment, or is "allowed to run" implicit in the deployment or controller stack? The author's most recent explicit question (2026-09-20): **which identity elements are stable enough to bind, and which should be treated as runtime observations?** No one else has answered either question.

## Draft reply

> On your 20 Sept question (what to bind vs. observe), one way to split it is by whether the thing has a content hash fixed at release time:
>
> **Bindable at release (digest it, sign it):** package/container image digests, firmware image hashes, the parameter/config *files* (e.g. controller YAML), the robot description (URDF), declared ROS distro + RMW, the release ID, and the signer's key ID.
>
> **Runtime observations (must be re-read, can drift):** which nodes/processes are actually running, which controllers are loaded and active, *live* parameter values (they can change at runtime, so a hash of the YAML file doesn't tell you the current value), DDS participants and the certificates actually in use, and driver-reported hardware serials.
>
> **In between:** hardware identity. A serial number reported by a driver is a claim. It only becomes something you can bind if it's backed by a key held in a secure element/TPM that can sign a challenge.
>
> Two caveats that matter for the "separate authorization layer" framing:
> 1. If the check runs on the same host it protects and reads local state, it's a policy check on **self-reported** data. A compromised host can lie to it. That's still useful against mistakes and drift, but it isn't attestation in the RATS sense (RFC 9334: Attester / Verifier / Relying Party), where evidence is produced by something the attacker shouldn't control. It's worth saying which threat you're targeting: misconfiguration and stale releases, or a malicious host.
> 2. Per-command checks have a time-of-check/time-of-use gap and a cost. Caching a decision keyed on a digest of the bound state, plus a maximum age for revocation data, makes the freshness guarantee explicit ("revocations take effect within N seconds") rather than implied.

## Self-check
- Answers the actual question: yes, it answers the 2026-09-20 bind-vs-observe question directly.
- Promotion: none. No RobotTrust mention, because it is not directly needed here.
- Established source: RFC 9334 (RATS Architecture). Not re-fetched this session. The founder should open https://www.rfc-editor.org/rfc/rfc9334 before posting.
