---
task: H2-literature-plan
agent: "02"
run: day001-live
provider: claude-agent-tool
model: inherited
status: draft
claims_reviewed_by: null
---

# H2 — Literature plan: first literature map

## Summary

I built `research/literature/literature-map.yaml` with **22 entries** (L-001 to L-022). Each one comes from a primary source fetched with WebFetch on 2026-12-01. I also wrote `research/literature/gaps.md`, a synthesis of what is solved, what is open, and candidate hypotheses. The YAML parses with `yaml.safe_load`, and every entry has all 12 schema fields.

**Main finding:** RobotTrust v0.1 items 1–7 duplicate existing work. Those items are: a per-artifact SHA-256 digest and size in a manifest, an Ed25519 signature over canonical bytes, verification against configured trusted keys, then checking the files. That is functionally a single-role subset of **TUF targets metadata** (L-010, L-011). TUF, and **Uptane** for multi-ECU vehicles (L-012), already defend against the attack in RT-E001 test 10: rollback or replay of an older authentic release. They also defend against freeze, mix-and-match and key compromise. in-toto's own spec (L-014) states that it does not prevent replay of older unexpired layouts and recommends TUF. Sigstore (L-016) already handles signer identity and key revocation through short-lived certificates and a transparency log. KAV should present v0.1 as a testbed or replication, not as a contribution.

**Topic queue coverage:**

| Topic | Entries | Depth |
|---|---|---|
| Hashing (FIPS 180-4) | L-001 | landing page |
| Signatures (RFC 8032) | L-002 | full text (first 100k of 121k chars) |
| PKI (RFC 5280) | L-003 | partial (first 100k of 397k) |
| Secure & measured boot | L-005 (measured), L-006 (resiliency) | partial / abstract; **secure-boot enforcement spec not retrieved** |
| TPM 2.0 | L-004 | **TCG landing pages only; spec text not opened** |
| Remote attestation / RATS | L-007, L-008 | full |
| Supply chain: SBOM | L-018 SPDX, L-019 CycloneDX | overview pages |
| SLSA | L-017 | v1.2 page |
| in-toto | L-013 paper (abstract), L-014 spec (full) | |
| Sigstore | L-015 paper (abstract record), L-016 docs | |
| TUF | L-010 CCS 2010 paper, L-011 spec | full |
| Uptane | L-012 | standard page |
| ROS 2 / DDS Security | L-020 OMG (landing), L-021 SROS 2 design | |
| Device identity (802.1AR) | L-009 | WG page only |
| JSON canonicalization (RFC 8785) | L-022 | full |
| Existing machine-trust infrastructure | L-008 (RFC 9683) partly | **largely not searched** |

## Retrieval failures and partial reads

- **ACM DL page for the Sigstore paper** (`dl.acm.org/doi/10.1145/3548606.3560596`): fetch failed with a client error. I used the NSF PAR record instead (L-015). Authors, venue and DOI are **UNVERIFIED** and left out of the citation. The DOI in the URL I tried came from memory and is not confirmed.
- **in-toto spec on GitHub blob view**: server error. The raw.githubusercontent.com copy worked (L-014).
- **TPM 2.0 Library Specification text**: not opened. L-004 rests on TCG announcement pages only. The current library revision is UNVERIFIED.
- **IEEE 802.1AR, DDS-Security 1.2, NIST SP 800-193, FIPS 180-4**: I read only landing or abstract pages, not the standards' full text.
- **TCG PC Client PFP**: I read only the first ~20% of the PDF. The PCR allocation table and the PCR7/Secure Boot detail were not reached.
- **UEFI Secure Boot**: not retrieved.
- **Date oddities to note:** the TCG ISO announcement page is dated 2026-10-13 but describes availability in 2015. The TUF spec was last modified 2026-10-08.

## Claims and evidence

| # | Claim | Label | Evidence |
|---|---|---|---|
| 1 | The literature map contains 22 entries, all with URL, retrieved date 2026-12-01 and all schema fields; the YAML parses | observed | `research/literature/literature-map.yaml`; `python3 -c "import yaml; yaml.safe_load(open('research/literature/literature-map.yaml'))"` |
| 2 | TUF targets metadata signs a list of target hashes and lengths; clients verify signatures against keys from root metadata and check downloaded files against those hashes and lengths | established | L-011 |
| 3 | RobotTrust v0.1 items 1–7 are functionally a single-role subset of (2) | hypothesis (strong; based on comparing `projects/robottrust/README.md` with L-011; needs Agent 13 review) | L-011, projects/robottrust/README.md |
| 4 | TUF defends against rollback, indefinite freeze, mix-and-match and limits key compromise via version monotonicity, expiry, snapshot and thresholds | established | L-010, L-011 |
| 5 | in-toto does not inherently protect against replay of older unexpired layouts and recommends TUF | established | L-014 |
| 6 | Uptane adapts TUF for multi-ECU vehicles with Director/Image repositories and signed vehicle version manifests | established | L-012 |
| 7 | Sigstore binds signatures to OIDC identities via short-lived Fulcio certs and requires certs to appear in the Rekor log; its own root of trust uses TUF | established | L-016 |
| 8 | RATS distinguishes Evidence (from the Attester) from Reference Values and Endorsements; a signed release manifest is not attestation Evidence | established (roles), assumption (the mapping of a RobotTrust manifest onto RATS roles) | L-007 |
| 9 | RFC 9683 excludes continuous runtime attestation and multi-vendor embedded systems | established | L-008 |
| 10 | SROS 2 is off by default and its default permissive strategy runs without security if files are missing | established (as of the design doc, last modified 2020-07; current behaviour unverified) | L-021 |
| 11 | RFC 8785 sorts keys by UTF-16 code units; naive UTF-8 or code-point sorting can diverge for non-ASCII keys | established (first half); assumption (Python `sort_keys` behaviour, not tested here) | L-022 |
| 12 | Multi-vendor robot attestation, linking C1–C5 evidence to C7 authorisation, and cross-organisation relying parties are open | hypothesis (open only within this 22-source set) | `research/literature/gaps.md` §2 |
| 13 | The Sigstore paper's authors, venue and DOI | UNVERIFIED | ACM DL fetch failed |

## Open questions for the founder

1. **Positioning:** given claim 3, should RobotTrust adopt TUF metadata (e.g., python-tuf) for v0.2 rather than extend a bespoke manifest? KAV's research effort could then go to the open areas: multi-vendor machines, cross-organisation relying parties, and linking evidence to authorisation (C7).
2. **RT-E001 test 10:** should the hypothesis text (RT-H001) cite TUF (L-010/L-011) as the established fix for the replay limitation it documents?
3. **Canonicalization:** RFC 8785 JCS, TUF canonical JSON, or sign exact bytes in an envelope (DSSE, not yet retrieved)? This decision blocks `docs/manifest-spec.md`.
4. **Next retrieval round:** should I prioritise (a) TPM 2.0 Library and UEFI Secure Boot spec text, (b) RATS EAT and Attestation Results drafts, (c) robotics-specific security papers and standards (IEC 62443, ROS 2 supply-chain work), or (d) a search for existing commercial machine-trust infrastructure?
5. **Uptane as a template:** do you want a focused note (`research/literature/notes/L-012.md`) that maps each Uptane role to a robot OEM, integrator and operator setting? It is the closest existing system.
