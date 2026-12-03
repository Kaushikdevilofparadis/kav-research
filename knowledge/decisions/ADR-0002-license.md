---
adr: 0002
title: Apache-2.0 for code and research tooling
status: accepted               # 2026-12-03, gate G5 (founder delegated the choice; see founder/approvals.md)
date: 2026-12-01
---

## Context
Provenance aims for vendor-neutral adoption by robot makers. Corporate legal teams screen open-source licences; patent terms matter for security infrastructure.

## Decision (accepted 2026-12-03)
Apache-2.0 for all code. Research text (`research/`, `publications/`) under CC BY 4.0.

## Alternatives
- **MIT** — simpler, but no explicit patent grant.
- **AGPL / BSL** — protects a future cloud product, but deters exactly the manufacturers we want adopting Provenance Core.

## Consequences
Anyone, including competitors, may use the code. Defensibility must come from research credibility, adoption, integration depth and the commercial layer — not the licence.

## Founder action
Done 2026-12-03: the founder asked Claude to choose; the proposed option was kept. RobotTrust may now be described as open source under Apache-2.0.
