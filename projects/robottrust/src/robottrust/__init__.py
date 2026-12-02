"""RobotTrust v0.1 -- signed release manifests for robot software artifacts.

Normative spec: projects/robottrust/docs/manifest-spec.md (KAV-C14N-1, V1-V19).
Scope is C2 (artifact integrity) and C3 (release authenticity) only. An OK
verdict is NOT remote attestation, runtime integrity or a safety guarantee.

Module map (dependency rule, architecture.md section 1):
  crypto.py     SHA-256 fingerprint, Ed25519 keys, key_id   (pyca/cryptography)
  canonical.py  path rules, strict JSON parser, schema checks, serializer
  manifest.py   builder + signer (publisher side)           -> canonical, crypto
  verify.py     trust root + verification algorithm         -> canonical, crypto
verify.py never imports manifest.py, so the verifier carries no builder/signer.
"""

__version__ = "0.1.1"
