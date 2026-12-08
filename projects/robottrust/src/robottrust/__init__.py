"""RobotTrust v0.1 -- signed release manifests for robot software artifacts.

Normative spec: projects/robottrust/docs/manifest-spec.md (KAV-C14N-1, V1-V19).
Scope is C2 (artifact integrity) and C3 (release authenticity), plus a first
step on C1 (signed machine identity statements, identity.py). An OK
verdict is NOT remote attestation, runtime integrity or a safety guarantee.

Module map (dependency rule, architecture.md section 1):
  crypto.py     SHA-256 fingerprint, Ed25519 keys, key_id   (pyca/cryptography)
  canonical.py  path rules, strict JSON parser, schema checks, serializer
  manifest.py   builder + signer (publisher side)           -> canonical, crypto
  verify.py     trust root + verification algorithm         -> canonical, crypto
  identity.py   machine identity statements (sign + verify)  -> canonical, crypto, manifest, verify
verify.py never imports manifest.py, so the release verifier carries no builder/signer.
identity.py holds both sides of the identity statement (EV5-06 noted).
"""

__version__ = "0.1.3"
