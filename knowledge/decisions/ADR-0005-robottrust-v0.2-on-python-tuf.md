---
adr: 0005
title: RobotTrust v0.2 is a ROS 2 profile on top of python-tuf, not a rival format
status: proposed               # direction decided by the founder on 2026-12-03; the specifics below need his review
date: 2026-12-08
evidence: RT-E001, RT-E002, RT-E003, RT-E004 (python-tuf rejected all 25 pre-registered rollback/freeze/mix-and-match/modified/untrusted cases), RT-E005, EV-001…EV-007
---

## Context
RobotTrust v0.1.x is a single-role, single-key subset of TUF targets metadata (literature map L-010, L-011). Its open gaps are exactly the ones TUF was designed for: rollback without a caller-supplied floor, freeze (EV1-06, RT-E004), keys not bound to release lines (EV1-05), no key roles (EV5-02), no revocation or expiry (EV1-09). On 3 Dec the founder decided v0.2 is built on python-tuf. RT-E004 measured python-tuf on KAV's ROS 2-style fixture and found it rejects the replay and freeze cases v0.1.2 accepts.

## Decision (proposed)
1. **TUF does the release trust.** Root, targets, snapshot and timestamp roles from python-tuf (`tuf.api.metadata` for the publisher side, `tuf.ngclient` for the robot side). No KAV-invented metadata format for releases.
2. **One delegated targets role per ROS 2 package** (`kav_demo_base`, …), so each package team can hold its own key and a compromise of one package key cannot sign another package. Top-level targets only delegates.
3. **KAV's profile adds what TUF does not do** — this is where KAV's own work lives:
   - *Install-tree check.* TUF verifies files the client downloads; it says nothing about extra files already on the robot. v0.2 keeps v0.1.1's strict "no unlisted files" check over the installed tree after a TUF update (EV1-04 lesson).
   - *ROS 2 path conventions:* how colcon install spaces, `share/ament_index`, launch files and parameter files map to TUF target paths; which of them are safety-relevant (research line A: motion-limit configuration outside the signed release).
   - *Robot identity* (`identity.py`, `challenge.py`) stays KAV code: TUF answers "is this the current authentic release?", not "is this robot answering me now?". Identity keys live in a **separate identity trust root** with its own schema, fixing EV5-12 and EV5-02 by construction.
4. **v0.1.x stays** as the teaching implementation and the baseline arm for experiments. It is not extended with freshness for releases.

## Alternatives considered
- *Extend v0.1 with timestamps and a stored floor.* Re-implements TUF's timestamp/snapshot roles with less review behind it. Rejected (founder, 3 Dec).
- *Uptane instead of TUF.* Designed for vehicles with primary/secondary ECUs and a director repository; heavier than a first ROS 2 robot needs. Revisit if robot fleets need per-device update instructions.
- *Sigstore / in-toto.* Address build provenance and transparency, not client-side freshness; complementary (later: in-toto attestations as TUF target custom metadata).

## Consequences
- Novelty must be claimed only for the profile (install-tree check, ROS 2 mapping, identity), never for the release mechanism.
- New runtime dependencies: `tuf`, `securesystemslib`. Pin them; review their advisories.
- Open questions for the founder: threshold > 1 for root from day one? Where does the root key live for a one-person lab? Does a robot fetch updates over the network, or verify a USB/offline bundle (TUF supports both but they change the freshness story)?
