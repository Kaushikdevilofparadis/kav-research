---
adr: 0002
title: Apache-2.0 for code and research tooling
status: proposed               # needs founder approval (gate G5)
date: 2026-12-01
---

## Context
Provenance aims for vendor-neutral adoption by robot makers. Corporate legal teams screen open-source licences; patent terms matter for security infrastructure.

## Decision (proposed)
Apache-2.0 for all code. Research text (`research/`, `publications/`) under CC BY 4.0.

## Alternatives
- **MIT** — simpler, but no explicit patent grant.
- **AGPL / BSL** — protects a future cloud product, but deters exactly the manufacturers we want adopting Provenance Core.

## Consequences
Anyone, including competitors, may use the code. Defensibility must come from research credibility, adoption, integration depth and the commercial layer — not the licence.

## Founder action
Approve, or choose an alternative, before the first public release.
