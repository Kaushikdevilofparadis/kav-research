"""Machine identity statements (Mission 001, week 1 of the Genesis Plan).

A robot holds its own Ed25519 key. It signs a short statement, "I am machine X and
this is my key", and a verifier that already trusts the robot's public key checks it.

What an OK proves: the statement bytes were signed by the holder of a private key whose
public key is in the verifier's trust root, the statement names that same key, and the
trust root binds that key to that machine: the key's `label` must equal `machine_id`
(EV-005 EV5-01). The label is the out-of-band binding, so whoever writes the trust root
decides which key speaks for which machine.

Use a separate trust root for machine identities and for release publishers. The trust
root has no key roles yet, so a key in a shared trust root could sign both kinds of
object (EV5-02, open; v0.2 on TUF brings roles). A label shared by two keys is refused
as ambiguous (EV5-12), but a publisher key whose label happens to be a machine name in a
shared trust root still speaks for that machine: the label is only as good as whoever
writes the trust root. A dedicated identity trust-root schema is the planned fix.

What an OK does NOT prove (see docs/threat-model.md):
- Freshness. A static statement can be replayed forever; the `issued` field is
  informational only. For a fresh proof use challenge-response (`challenge.py`, v0.1.3).
- That the key is still held only by the robot (key theft, no revocation yet).
- Anything about the software the robot runs (that is the release manifest's job),
  or that the robot is safe.

Built from the same parts as the release verifier: the same trust-root loader, the
same detached-signature file format, the same strict canonical JSON. A different
signing prefix keeps the two kinds of signature apart: assuming Ed25519 unforgeability,
a manifest signature cannot verify as an identity statement, and the other way round.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from . import crypto
from .canonical import canonical_bytes, strict_parse, valid_created
from .manifest import signature_file_bytes
from .verify import SIG_LEN, SIG_RE, Reject, load_trust_root, _read_capped

SCHEMA = "kav.robottrust.identity/1"
IDENTITY_PREFIX = b"KAV-ROBOTTRUST-IDENTITY-v1\n"   # 27 bytes; differs from the manifest prefix
STATEMENT_MAX = 4096
RE_MACHINE_ID = re.compile(r"[a-z0-9][a-z0-9._-]{0,127}")
KEYS = {"schema", "machine_id", "key_id", "issued"}

REASON_CODES = (
    "OK", "TRUST_ROOT_MISSING", "TRUST_ROOT_INVALID", "STATEMENT_MISSING",
    "STATEMENT_MALFORMED", "SIGNATURE_MISSING", "SIGNATURE_INVALID", "KEY_UNTRUSTED",
    "KEY_ID_MISMATCH", "MACHINE_MISMATCH", "IO_ERROR",
)


class StatementError(ValueError):
    """The signer refuses to build or sign this statement."""


@dataclass(frozen=True)
class IdentityResult:
    ok: bool
    reason: str
    message: str
    details: dict = field(default_factory=dict)


def _check_value(obj) -> None:
    if not isinstance(obj, dict) or set(obj) != KEYS:
        raise ValueError("members must be exactly schema, machine_id, key_id, issued")
    if obj["schema"] != SCHEMA:
        raise ValueError("unknown identity schema")
    if not (isinstance(obj["machine_id"], str) and RE_MACHINE_ID.fullmatch(obj["machine_id"])):
        raise ValueError("machine_id must match [a-z0-9][a-z0-9._-]{0,127}")
    if not (isinstance(obj["key_id"], str) and crypto.HEX64.fullmatch(obj["key_id"])):
        raise ValueError("key_id must be 64 lowercase hex characters")
    if not valid_created(obj["issued"]):
        raise ValueError("issued must be a UTC timestamp YYYY-MM-DDTHH:MM:SSZ")


def build_statement(machine_id: str, key: Ed25519PrivateKey, issued: str) -> bytes:
    """The canonical statement bytes for this machine and key."""
    obj = {"schema": SCHEMA, "machine_id": machine_id,
           "key_id": crypto.key_id(key.public_key()), "issued": issued}
    try:
        _check_value(obj)
    except ValueError as e:
        raise StatementError(str(e))
    return canonical_bytes(obj)


def sign_statement(statement: bytes, key: Ed25519PrivateKey) -> bytes:
    """Check the statement names this key, then return detached signature file bytes."""
    try:
        obj = strict_parse(statement)
        _check_value(obj)
    except ValueError as e:
        raise StatementError(f"refusing to sign: {e}")
    if canonical_bytes(obj) != statement:
        raise StatementError("refusing to sign: statement is not in canonical form")
    kid = crypto.key_id(key.public_key())
    if obj["key_id"] != kid:
        raise StatementError("refusing to sign: statement names a different key")
    return signature_file_bytes(kid, crypto.sign(key, IDENTITY_PREFIX + statement))


def verify_statement(trust_root_path, statement_path, signature_path, *,
                     expected_machine_id: str | None = None) -> IdentityResult:
    """Fail-closed check. The first failing step decides; anything unexpected rejects."""
    details: dict = {"machine_id": None, "key_id": None, "key_label": None}
    try:
        trusted = load_trust_root(trust_root_path)                          # I1
        try:                                                                # I2
            data, _ = _read_capped(statement_path, STATEMENT_MAX)
        except OSError:
            raise Reject("STATEMENT_MISSING", "statement absent or unreadable")
        if len(data) > STATEMENT_MAX:
            raise Reject("STATEMENT_MALFORMED", "statement larger than 4 KiB")
        try:                                                                # I3
            sig, _ = _read_capped(signature_path, SIG_LEN)
        except FileNotFoundError:
            raise Reject("SIGNATURE_MISSING", "signature file not found")
        m = SIG_RE.fullmatch(sig)
        if len(sig) != SIG_LEN or m is None:
            raise Reject("SIGNATURE_INVALID", "signature file does not match the 202-byte format")
        key = trusted.get(m.group(1).decode())                              # I4
        if key is None:
            raise Reject("KEY_UNTRUSTED", "signing key is not in the trust root")
        details["key_id"], details["key_label"] = key.key_id, key.label
        if not crypto.verify(key.public_key, bytes.fromhex(m.group(2).decode()),
                             IDENTITY_PREFIX + data):                       # I5: before parsing
            raise Reject("SIGNATURE_INVALID", "Ed25519 verification failed")
        try:                                                                # I6
            obj = strict_parse(data)
            _check_value(obj)
        except ValueError as e:
            raise Reject("STATEMENT_MALFORMED", str(e))
        if canonical_bytes(obj) != data:
            raise Reject("STATEMENT_MALFORMED", "statement is not in canonical form")
        details["machine_id"] = obj["machine_id"]
        if obj["key_id"] != key.key_id:                                     # I7
            raise Reject("KEY_ID_MISMATCH", "statement names a different key than the signer")
        if key.label != obj["machine_id"]:                                   # I8: EV5-01
            raise Reject("MACHINE_MISMATCH",
                         "trust root does not bind this key to that machine_id (label must equal it)")
        if sum(k.label == obj["machine_id"] for k in trusted.values()) != 1:  # EV5-12
            raise Reject("MACHINE_MISMATCH",
                         "more than one trusted key is labelled with this machine_id (ambiguous binding)")
        if expected_machine_id is not None and obj["machine_id"] != expected_machine_id:  # I9
            raise Reject("MACHINE_MISMATCH", "machine_id is not the expected one")
    except Reject as r:
        return IdentityResult(False, r.reason, r.message, details)
    except Exception as e:  # fail closed
        return IdentityResult(False, "IO_ERROR", f"{type(e).__name__}: {e}", details)
    return IdentityResult(True, "OK", "identity statement verified (not freshness)", details)
