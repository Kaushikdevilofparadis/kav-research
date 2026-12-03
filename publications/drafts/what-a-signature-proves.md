---
draft: technical post (Mission 001 deliverable)
status: DRAFT — not published. Needs the founder's read and G1 approval before it goes on the KAV Research website.
channel: KAV Research website (engineering log); an X thread can be cut from it
date: 2026-12-03
evidence: projects/robottrust/docs/threat-model.md; experiments RT-E001, RT-E002, RT-E003; knowledge/failures/F-001
---

# What a signature proves about a robot, and what it doesn't

When a robot company ships a software update, it can sign it. A signature is a short piece of data that only the holder of a private key can produce, and that anyone with the matching public key can check. It sounds like it settles everything. It settles one thing.

**A valid signature proves who wrote the bytes.** If the update's file list carries a valid signature from a key you already trust, then those exact bytes came from whoever holds that key, unchanged. In our tests, RobotTrust rejected every change we tried: a modified file, a removed file, an added file, a forged signature, a key it didn't trust.

**It does not prove the key is the right one.** The check is only as good as your list of trusted keys. On Day 2 our own reviewer found that two example keys printed in the Ed25519 standard (RFC 8032) were still accepted as trusted. Their private halves are public, so anyone could sign with them. We added them to a refusal list, but no such list can be complete. The real protection is how keys get onto the list in the first place.

**It does not prove the update is the latest.** An old update was genuinely signed and stays genuinely signed. Without extra machinery, such as a counter the verifier remembers or a short-lived timestamp from the publisher, an attacker can hand a robot last year's update. We haven't built that yet; it is next week's work.

**It does not prove the robot is running it.** A signature describes files on disk. What a machine is actually executing needs a different kind of evidence, collected from the machine itself.

**It does not prove the software is safe.** A perfectly signed release can still have a bug.

We now apply the same idea to a robot's identity: the robot signs "I am robot-001, and this is my key". The same limits apply. It proves the statement came from a trusted key, and nothing about when.

None of this is new. Mature systems like TUF already handle much more, and we will build our next version on it. What we publish is a small, tested piece, with its limits written down next to it.
