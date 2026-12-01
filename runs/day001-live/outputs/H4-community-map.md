---
task: H4-community-map
agent: "19"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H4: Community and network map (Agent 19)

## Summary

Web research was done on 2026-12-01 with WebSearch/WebFetch. Nothing was posted, joined or messaged.

Deliverables:
- `commercial/network/communities.md`: covers robotics venues (ROS Discourse security and OTA threads, the ROS 2 Security WG, Autoware/Open AD Kit, ROSCons), supply-chain and update-security communities (OpenSSF Supply Chain Integrity WG, SLSA, Sigstore, TUF, Uptane, CNCF TAG Security, the ENISA Nov 2026 update advisory), IETF RATS, security conferences for 2026–27, and 13 potential-collaborator entries taken from public work.
- `publications/replies/reply-01.md` … `reply-04.md`: four draft replies.
  1. Open AD Kit #215: binding release evidence to image digests. Open, 2 weeks old, 0 comments. **Best fit.**
  2. ROS Discourse thread on fleet MCU firmware updates: key custody, anti-rollback vs. whole-robot rollback, verifying the Jetson/MCU pair. Open, last post about 3 months ago.
  3. ROS Discourse "Is OTA for ROS 2 solved?": verify by digest on the robot, rollback/freeze, self-update, recording running digests. Open, about 5 weeks old.
  4. ROS Discourse execution-authorization thread: what to bind vs. what to observe. Open, about 10 weeks old, author-dominated. **Engage with caution.**

I wrote four replies, not five. The remaining candidates (sros2 #403 post-quantum seam, Open AD Kit #179 key expiry, RoboShield v2) offered nothing substantive for KAV to add, so a fifth reply would have been filler.

Key findings:
- Robot-specific security communities are **thin**. The ROS 2 Security WG appears dormant (its last meeting threads date from 2020–21), and the ROS security tag gets a few topics a year, often with 0 replies. Two things are changing: the ROS PMC (July 2026) says CRA obligations make a security officer role "growing in importance", and the TGC is "standing up a security subcommittee".
- Practitioners ask the questions KAV cares about (signed releases, rollback, which version is actually running) in **OTA and fleet threads**, not under the security tag. In those threads the questions go unanswered.
- TUF and Uptane are active and already solve the update-metadata problems (rollback, freeze, mix-and-match). Robotics does not appear in TUF's community notes. KAV can add value by **translating** these frameworks to robots (Jetson + MCU looks like an Uptane primary/secondary), not by inventing alternatives.
- RATS is very active but covers hardware-rooted attestation. RobotTrust v0.1 is not attestation. RATS is a place to learn the vocabulary, not to present RobotTrust.
- Norm risk: on ROS Discourse, moderators hid a vendor post, and a maintainer publicly called out a project's LLM-style content. KAV replies must be short, specific, and checked by a human.
- RLSOK, an open-source "execution authorization" layer for ROS 2 (release identity, revocation, config binding), overlaps with KAV's charter. It could be a collaborator, a competitor, or a cautionary example.

## Claims and evidence

| # | Claim | Label | Evidence / source |
|---|---|---|---|
| 1 | ROS Discourse security tag: recent topics 2026-04 to 2026-10, low reply counts | observed | https://discourse.openrobotics.org/tag/security/104 (retrieved 2026-12-01) |
| 2 | The ROS 2 Security WG has no 2025–26 meeting threads under the security tag | observed | Same page. WG being *inactive* is **UNVERIFIED**; meetings could be announced elsewhere |
| 3 | The ROS PMC cites CRA obligations; the TGC is forming a security subcommittee | observed | https://discourse.openrobotics.org/t/ros-pmc-minutes-for-july-28-2026/57022 |
| 4 | Fleet firmware and OTA threads leave signing, anti-rollback and version verification unanswered | observed | Threads 57050 and 58933 (URLs in communities.md §1.3) |
| 5 | A moderator hid a vendor post and asked to stay on technical patterns | observed | Thread 57050 |
| 6 | Open AD Kit #215 is open with 0 comments and lists six release-gate gaps | observed | https://github.com/autowarefoundation/openadkit/issues/215 |
| 7 | IETF RATS is active (charter, chairs, about 15 list messages 2026-11-29..12-01) | observed | https://datatracker.ietf.org/wg/rats/about/ ; https://mailarchive.ietf.org/arch/browse/rats/ |
| 8 | TUF community meets monthly; latest notes 2026-11-04; no robotics mentions | observed | https://hackmd.io/jdAk9rmPSpOYUdstbIvbjw |
| 9 | The current Uptane meeting cadence | UNVERIFIED | The blog describes weekly and bi-weekly meetings only in 2024 posts. Confirm on the Uptane Discord or mailing list |
| 10 | The OpenSSF SCI WG meets bi-weekly; the SLSA spec meeting is weekly; Sigstore meets twice monthly | observed | Pages in communities.md §2.1–2.3 (no meeting dates visible) |
| 11 | The ENISA Secure Update Mechanisms advisory v1.0 (Nov 2026) recommends anti-rollback, metadata expiry, and multi-artefact binding | observed | ENISA PDF URL in communities.md §2.7 |
| 12 | NDSS 2027 SafeOSE paper deadline is 2026-12-10; S&P 2027 is May 17–20 in Montreal; USENIX Sec '27 is Aug 11–13 in Denver; ACSAC 2026 is Dec 7–11 in LA; ROSCon UK 2027 is Jul 5–7 in Bristol | observed | URLs in communities.md §1.6 and §4 |
| 13 | ROSCon Global 2027, VehicleSec '27, SafeThings 2027, the S&P 2027 workshop list, and a 2026/27 CyLab workshop | UNVERIFIED | Not found in retrieved pages |
| 14 | Collaborator works and authors as listed | established | arXiv abstract pages fetched (2208.02615, 2511.00140, 2609.08280, 2412.05138, 2509.16899) |
| 15 | TUF and Uptane are established update-security frameworks; RFC 9334 defines the RATS architecture | established | theupdateframework.io, uptane.org; RFC 9334 not re-fetched this session |
| 16 | Signed release manifests could serve as a reference-value source for a future RATS-style verifier | hypothesis | No experiment. Requires reading CoRIM |
| 17 | Translating TUF/Uptane to robot topologies is a gap that KAV can usefully fill | hypothesis | Based on the absence of robotics in TUF notes and the unanswered threads. Not validated with practitioners |
| 18 | MCUboot/MCUmgr and cosign details in replies 02 and 03 | assumption | From general knowledge; the docs were **not** retrieved this session. Must be checked before posting |
| 19 | RobotTrust exists as a public, working tool | **not established** | `projects/robottrust/README.md` says "not yet implemented in this repository". The replies therefore keep any RobotTrust mention optional |

## Open questions for the founder

1. **Which replies to approve (G2)?** I recommend reply-01 first: it is fresh, has zero comments, and fits our scope. Then reply-03, then reply-02. For reply-04, see question 2.
2. **RLSOK:** treat it as a collaborator, a competitor, or ignore it? Its scope (release identity, revocation, config binding) overlaps with Provenance. Reply-04 would put KAV publicly in its thread.
3. **Should we reference RobotTrust at all before it is public?** The project README says it is not yet implemented in this repo. My recommendation: no mention until a tagged, tested release exists.
4. **Authorship:** will you personally verify and post from your own account? Given the LLM-content criticism seen on ROS Discourse, the replies should read as yours and every technical detail should be checked by you. Replies 02 and 03 contain MCUboot and cosign specifics that I did not retrieve sources for this session.
5. **Venue target:** is ROSCon UK 2027 (Bristol, July) or a VehicleSec-style WIP paper worth planning toward? The NDSS SafeOSE deadline (2026-12-10) is too close for a credible submission.
6. **Standards participation:** should you join the TUF monthly meeting and the Uptane channels as a listener first? These are the communities whose work RobotTrust most directly builds on.
