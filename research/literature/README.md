# Literature Map

Owned by Agent 02 (Literature Researcher). **Empty on Day 001 by design** — entries are added only after the source has been retrieved and read. No entry from memory.

File: `literature-map.yaml`, one entry per source:

```yaml
- id: L-001
  source: "<full citation>"
  url: "<primary source URL>"
  type: rfc | paper | spec | official-doc
  published: YYYY-MM-DD
  retrieved: YYYY-MM-DD
  read_by: <agent/run id or human>
  contribution: "<what it established>"
  mechanism: "<technical mechanism>"
  limitations: "<what it doesn't cover>"
  relevance: "<to which charter category C1–C8 and why>"
  open_questions: ["..."]
```

Topics queued (Genesis Protocol §8): hashing; digital signatures; PKI; secure & measured boot; TPM 2.0; remote attestation; IETF RATS (RFC 9334); software supply-chain security; SBOM (SPDX, CycloneDX); SLSA; in-toto; Sigstore; TUF (rollback/freeze attacks — directly relevant to RT-E001 test 10); ROS 2 / DDS Security; device identity (IEEE 802.1AR); existing machine-trust infrastructure.
