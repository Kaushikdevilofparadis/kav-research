---
task: H4-community-map
agent: "19"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# Draft reply 02: "How are you handling firmware updates on fleet robots without bricking one?"

- Thread: https://discourse.openrobotics.org/t/how-are-you-handling-firmware-updates-on-fleet-robots-without-bricking-one/57050
- Status when retrieved (2026-12-01): open (no closed notice). Opened 2026-07-29 by `hadiaali`. Last activity was a moderator summary on 2026-09-07, so the thread is about 3 months old. Moderately recent, and replying could revive it.
- **House rule observed:** the moderator hid a vendor post after flags and asked the thread to "stay focused on technical patterns and not on people or vendors." Do not include RobotTrust here.
- Gate: G2. The founder must check the MCUboot details against current MCUboot docs before posting.

## The thread's actual question (paraphrased)
An AMR fleet runs ROS 2 Humble on Jetson Orin with STM32 motor/safety MCUs. The Jetson gets OTA updates with rollback, but MCU firmware needs a cable. The author asks: how to hand off between Linux and the MCU during an update, whether MCUboot has usable robotics examples, and whether firmware belongs in the ROS repo. The moderator's consensus: treat MCU firmware as part of the robot release, take the robot out of service, flash from the onboard computer, verify, then mark the image bootable. The thread did **not** cover signing-key handling, anti-rollback, or checking that the MCU firmware matches the Jetson release.

## Draft reply

> Building on the moderator's summary, here are three things the thread hasn't covered yet that tend to bite later:
>
> **1. Where the signing key lives.** With MCUboot, the bootloader holds the public key (compiled in) and verifies each image's signature before boot (imgtool supports ECDSA P-256, Ed25519 and RSA). The fragile part is the private key. If it sits on the CI runner, anyone who compromises CI can produce firmware every robot will accept. A common pattern: CI builds unsigned images and records their hashes, and a separate, restricted signing step (HSM, or an offline machine plus a human approval) signs only hashes that passed tests. Plan key rotation before you need it. Rotating the key means updating the bootloader, which you said you rarely reflash.
>
> **2. Anti-rollback vs. "roll back the whole robot".** These pull in opposite directions. MCUboot can refuse older images: a hardware-backed security counter in the image TLVs, or a simple version-based downgrade check in some upgrade modes (check the docs for which modes support which). Now picture this: the Jetson A/B rolls back after a failed health check, but the MCU already confirmed new firmware with a changed UART/CAN protocol. If the counter was bumped, you *cannot* flash the old MCU image to match. Two rules that help: (a) bump the security counter only for security fixes, and only after the release is confirmed fleet-wide, not on every release; (b) keep the MCU protocol backward-compatible for at least one release, so a rolled-back Jetson can still talk to newer firmware.
>
> **3. Proving the pair that is actually running.** "Same release" is only true if something checks it. Put the MCU image's SHA-256 (not only its version string) into the release manifest that ships with the Jetson image. After flashing, read back what the MCU reports. MCUmgr's image-state query returns per-slot image hashes and which slot is active/confirmed. Compare it with the manifest and refuse to return the robot to service on a mismatch. Publishing the running (Jetson release, MCU hash) pair on a diagnostics topic also makes mixed-version fleets visible instead of discovered.
>
> On the handoff: the test-then-confirm flow from earlier replies (boot new image as "test", confirm only after a self-check, else MCUboot reverts on next reset) fits well with quiescing ROS first. Just make sure the confirm step is triggered by the *Jetson-side* health check passing, not only the MCU's own self-test. Otherwise a firmware that boots fine but speaks the wrong protocol gets confirmed.

## Self-check
- Answers the actual question: yes. It addresses the gaps the thread left open (keys, anti-rollback, version binding) and adds to the handoff consensus.
- Promotion: none.
- Facts to verify before posting: imgtool algorithm list; MCUboot downgrade-prevention mode restrictions; that MCUmgr image state returns hash, active and confirmed flags. These come from general knowledge of the MCUboot/MCUmgr docs. **Not retrieved this session.**
