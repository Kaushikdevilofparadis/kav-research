"""Challenge-response identity proofs (Genesis Plan week 2: nonces, freshness, replay).

Day 3's identity statements ("I am robot-001, and this is my key") never expire, so
anyone who records one can replay it forever. Here the VERIFIER speaks first:

    verifier                                   robot-001
    -------- challenge -------------------->   {verifier_id, machine_id, nonce, issued, expires}
    <------- response + signature ----------   {machine_id, key_id, verifier_id, nonce}
                                               signed with the robot's key under its own prefix

The nonce is 32 fresh random bytes chosen by the verifier, so no recorded answer can
match a new question. The verifier remembers every nonce it issued and accepts each
one at most once, and only before it expires.

This is a textbook mechanism (nonce-based signature challenge-response; RFC 9334 lists
verifier nonces as one way to get freshness). Not covered: an attacker who relays a
LIVE challenge to the real robot and its answer back (distance bounding), key theft,
an attacker controlling the verifier's clock, or the verifier losing its nonce memory
(it is in memory only; a restart forgets which nonces were used, though they also
expire after `ttl` seconds). Since v0.1.4 expired challenges are forgotten, and the
single-use check is atomic under a lock (EV-007 EV7-01, EV7-02).
"""

from __future__ import annotations

import secrets
import threading
import time
from dataclasses import dataclass, field

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from . import crypto
from .canonical import canonical_bytes, strict_parse
from .identity import RE_MACHINE_ID, IdentityResult
from .manifest import signature_file_bytes
from .verify import SIG_LEN, SIG_RE, Reject, load_trust_root

CHALLENGE_SCHEMA = "kav.robottrust.challenge/1"
RESPONSE_SCHEMA = "kav.robottrust.identity-response/1"
# Its own prefix, different from the manifest and identity-statement prefixes, so a
# signature made for one kind of object can never verify as another (domain separation).
RESPONSE_PREFIX = b"KAV-ROBOTTRUST-IDRESP-v1\n"
MAX_BYTES = 4096
RE_NONCE = crypto.HEX64          # 32 bytes as 64 lowercase hex characters

REASON_CODES = (
    "OK", "TRUST_ROOT_MISSING", "TRUST_ROOT_INVALID", "RESPONSE_MALFORMED", "SIGNATURE_INVALID",
    "KEY_UNTRUSTED", "KEY_ID_MISMATCH", "MACHINE_MISMATCH", "VERIFIER_MISMATCH", "NONCE_MISMATCH",
    "CHALLENGE_UNKNOWN", "CHALLENGE_REUSED", "CHALLENGE_EXPIRED", "IO_ERROR",
)


def _parse_exact(data: bytes, schema: str, keys: set) -> dict:
    """Strict JSON, exactly these members, canonical bytes. Raises ValueError otherwise."""
    if not isinstance(data, (bytes, bytearray)) or len(data) > MAX_BYTES:
        raise ValueError("not bytes, or larger than 4 KiB")
    obj = strict_parse(bytes(data))
    if not isinstance(obj, dict) or set(obj) != keys or obj.get("schema") != schema:
        raise ValueError(f"members must be exactly {sorted(keys)} with schema {schema}")
    if canonical_bytes(obj) != bytes(data):
        raise ValueError("not in canonical form")
    return obj


_CH_KEYS = {"schema", "verifier_id", "machine_id", "nonce", "issued", "expires"}
_RESP_KEYS = {"schema", "machine_id", "key_id", "verifier_id", "nonce"}


def _check_name(value) -> bool:
    return isinstance(value, str) and RE_MACHINE_ID.fullmatch(value) is not None


def respond(challenge: bytes, key: Ed25519PrivateKey, claim: str | None = None) -> tuple[bytes, bytes]:
    """The robot's side: answer a challenge. Returns (response bytes, signature file bytes).

    `claim` is the machine_id the robot asserts; by default it echoes the one the
    challenge asked for. (The harness uses `claim` to model a robot that lies.)
    """
    ch = _parse_exact(challenge, CHALLENGE_SCHEMA, _CH_KEYS)
    resp = {"schema": RESPONSE_SCHEMA, "machine_id": claim or ch["machine_id"],
            "key_id": crypto.key_id(key.public_key()), "verifier_id": ch["verifier_id"],
            "nonce": ch["nonce"]}
    data = canonical_bytes(resp)
    return data, signature_file_bytes(resp["key_id"], crypto.sign(key, RESPONSE_PREFIX + data))


@dataclass
class Verifier:
    """The verifier's side. Holds the trust root path and its memory of issued nonces."""

    verifier_id: str
    trust_root_path: object
    ttl: int = 60                                  # seconds a challenge stays answerable
    clock: object = time.time                      # injectable so tests never sleep
    _issued: dict = field(default_factory=dict)    # nonce -> {"challenge", "expires", "used"}
    _lock: object = field(default_factory=threading.Lock, repr=False)

    def __post_init__(self):
        if not _check_name(self.verifier_id):
            raise ValueError("verifier_id must match [a-z0-9][a-z0-9._-]{0,127}")
        if not (isinstance(self.ttl, int) and 1 <= self.ttl <= 3600):
            raise ValueError("ttl must be an integer number of seconds between 1 and 3600")

    def issue(self, machine_id: str) -> bytes:
        """Create, remember and return a new challenge for `machine_id`."""
        if not _check_name(machine_id):
            raise ValueError("machine_id must match [a-z0-9][a-z0-9._-]{0,127}")
        now = int(self.clock())
        nonce = secrets.token_hex(32)              # 256 bits from the OS CSPRNG
        ch = canonical_bytes({"schema": CHALLENGE_SCHEMA, "verifier_id": self.verifier_id,
                              "machine_id": machine_id, "nonce": nonce,
                              "issued": now, "expires": now + self.ttl})
        with self._lock:
            self._prune(now)
            self._issued[nonce] = {"challenge": ch, "expires": now + self.ttl, "used": False}
        return ch

    def _prune(self, now: int) -> None:
        """Forget challenges that have expired (EV-007 EV7-01). Call with the lock held.
        Safe because an expired challenge is rejected by its own `expires` before the
        store is consulted, so forgetting it can never turn a reject into an accept."""
        for n in [n for n, e in self._issued.items() if e["expires"] < now]:
            del self._issued[n]

    def verify(self, challenge: bytes, response: bytes, signature: bytes) -> IdentityResult:
        """Fail-closed check of `response` against the challenge this verifier issued for
        this session. The first failing step decides; anything unexpected rejects."""
        details = {"machine_id": None, "key_id": None, "verifier_id": self.verifier_id}
        try:
            trusted = load_trust_root(self.trust_root_path)                     # C1
            if not isinstance(signature, (bytes, bytearray)):                   # C2
                raise Reject("SIGNATURE_INVALID", "signature is not bytes")
            m = SIG_RE.fullmatch(bytes(signature))
            if len(signature) != SIG_LEN or m is None:
                raise Reject("SIGNATURE_INVALID", "signature does not match the 202-byte format")
            key = trusted.get(m.group(1).decode())                              # C3
            if key is None:
                raise Reject("KEY_UNTRUSTED", "signing key is not in the trust root")
            details["key_id"] = key.key_id
            if not isinstance(response, (bytes, bytearray)) or len(response) > MAX_BYTES:
                raise Reject("RESPONSE_MALFORMED", "response is not bytes, or larger than 4 KiB")
            if not crypto.verify(key.public_key, bytes.fromhex(m.group(2).decode()),
                                 RESPONSE_PREFIX + bytes(response)):            # C4: before parsing
                raise Reject("SIGNATURE_INVALID", "Ed25519 verification failed")
            try:                                                                # C5
                resp = _parse_exact(response, RESPONSE_SCHEMA, _RESP_KEYS)
                if not (_check_name(resp["machine_id"]) and _check_name(resp["verifier_id"])
                        and isinstance(resp["nonce"], str) and RE_NONCE.fullmatch(resp["nonce"])):
                    raise ValueError("bad machine_id, verifier_id or nonce")
            except ValueError as e:
                raise Reject("RESPONSE_MALFORMED", str(e))
            details["machine_id"] = resp["machine_id"]
            if resp["key_id"] != key.key_id:                                    # C6
                raise Reject("KEY_ID_MISMATCH", "response names a different key than the signer")
            if key.label != resp["machine_id"]:                                 # C7: same binding as identity.py
                raise Reject("MACHINE_MISMATCH", "trust root does not bind this key to that machine_id")
            if sum(k.label == resp["machine_id"] for k in trusted.values()) != 1:
                raise Reject("MACHINE_MISMATCH", "more than one trusted key carries this machine_id")
            if resp["verifier_id"] != self.verifier_id:                          # C8: answer meant for someone else
                raise Reject("VERIFIER_MISMATCH", "response answers a different verifier")
            try:                                                                # C9: this session's challenge
                ch = _parse_exact(challenge, CHALLENGE_SCHEMA, _CH_KEYS)
            except ValueError as e:
                raise Reject("CHALLENGE_UNKNOWN", f"session challenge unreadable: {e}")
            if resp["nonce"] != ch["nonce"]:                                    # C10: an old answer to a new question
                raise Reject("NONCE_MISMATCH", "response answers a different challenge")
            now = int(self.clock())
            if now > ch["expires"]:                                             # C11: too late
                raise Reject("CHALLENGE_EXPIRED", "challenge expired before the response arrived")
            # C12-C14 read and change shared state: one thread at a time (EV-007 EV7-02),
            # so two concurrent checks of one response cannot both pass.
            with self._lock:
                self._prune(now)
                entry = self._issued.get(ch["nonce"])                           # C12: did WE issue it, unchanged?
                if entry is None or entry["challenge"] != bytes(challenge):
                    raise Reject("CHALLENGE_UNKNOWN", "this verifier did not issue that challenge")
                if resp["machine_id"] != ch["machine_id"]:                      # C13
                    raise Reject("MACHINE_MISMATCH", "challenge was for a different machine")
                if entry["used"]:                                               # C14: single use
                    raise Reject("CHALLENGE_REUSED", "this challenge was already answered")
                entry["used"] = True                                            # consume only on success
        except Reject as r:
            return IdentityResult(False, r.reason, r.message, details)
        except Exception as e:  # fail closed
            return IdentityResult(False, "IO_ERROR", f"{type(e).__name__}: {e}", details)
        return IdentityResult(True, "OK", "fresh identity proof verified (not relay-proof)", details)
