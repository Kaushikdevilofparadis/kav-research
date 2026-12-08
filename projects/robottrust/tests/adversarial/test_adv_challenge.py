"""EV-007: adversarial review of RobotTrust v0.1.3 challenge-response (challenge.py, commit 25f1569).

Conventions as in EV-001 / EV-003 / EV-005: a test for an UNFIXED weakness asserts the
desired behaviour and is xfail(strict=True) with an EV7-NN id, so a fix turns it into
XPASS -> FAIL and forces EV-007 to be updated. Passing tests document behaviour that
holds, or a documented limit (name ends in `_documented_limit`). Everything runs in
pytest tmp_path; every private key is generated fresh at test time and never stored.
No library code is modified; private attributes (`_issued`) are only read.
"""

from __future__ import annotations

import json
import threading

import pytest

from robottrust import crypto
from robottrust.canonical import SIGNING_PREFIX, canonical_bytes
from robottrust.challenge import RESPONSE_PREFIX, RESPONSE_SCHEMA, Verifier, respond
from robottrust.identity import IDENTITY_PREFIX, verify_statement
from robottrust.manifest import signature_file_bytes
from robottrust.verify import verify_release

T0 = 1_800_000_000


class Clock:
    def __init__(self, t=T0):
        self.t = t

    def __call__(self):
        return self.t


@pytest.fixture
def lab(tmp_path):
    keys = {"robot-001": crypto.generate_private_key(), "robot-002": crypto.generate_private_key()}
    tr = tmp_path / "trust-root.json"
    tr.write_text(json.dumps({"schema": "kav.robottrust.trustroot/1", "keys": [
        {"key_id": crypto.key_id(k.public_key()), "label": n,
         "public_key": crypto.public_key_raw(k.public_key()).hex()} for n, k in keys.items()]}))
    clock = Clock()
    return keys, tr, clock, Verifier("verifier-a", tr, ttl=60, clock=clock)


def _sig(key, msg: bytes) -> bytes:
    return signature_file_bytes(crypto.key_id(key.public_key()), crypto.sign(key, msg))


def _nonce(ch: bytes) -> str:
    return json.loads(ch)["nonce"]


# ---------------------------------------------------------------------------
# Task 4: order of checks, state changes before the signature, poisoning
# ---------------------------------------------------------------------------

def test_unauthenticated_garbage_never_changes_verifier_state(lab):
    """Nothing an attacker without a trusted robot key can send marks a challenge used."""
    keys, _, _, v = lab
    ch = v.issue("robot-001")
    r, s = respond(ch, keys["robot-001"])
    mallory = crypto.generate_private_key()
    r_m, s_m = respond(ch, mallory)                                   # untrusted key
    attempts = [
        (ch, r, s[:-3] + b"00\n"),                                    # corrupted signature
        (ch, r, s_m),                                                 # Mallory's signature on the real response
        (ch, r_m, s_m),                                               # Mallory's own response
        (ch, r.replace(b"robot-001", b"robot-002"), s),               # altered response
        (ch, b"{}", s), (ch, b"x" * 5000, s), (ch, r, b""), (ch, r, None),
    ]
    for a in attempts:
        assert not v.verify(*a).ok
    assert v._issued[_nonce(ch)]["used"] is False
    assert v.verify(ch, r, s).reason == "OK"                          # genuine answer still works


def test_failed_checks_after_the_signature_do_not_consume(lab):
    """A genuinely signed response that fails a later check leaves the challenge usable.
    Consuming only on success is correct: consuming earlier would let anyone holding an
    old robot signature burn a live challenge (denial of service)."""
    keys, tr, clock, v = lab
    ch = v.issue("robot-001")
    old_r, old_s = respond(v.issue("robot-001"), keys["robot-001"])  # signed, but other nonce
    assert v.verify(ch, old_r, old_s).reason == "NONCE_MISMATCH"
    vb = Verifier("verifier-b", tr, clock=clock)
    r_b, s_b = respond(vb.issue("robot-001"), keys["robot-001"])
    assert v.verify(ch, r_b, s_b).reason == "VERIFIER_MISMATCH"
    r2, s2 = respond(ch, keys["robot-002"], claim="robot-002")
    assert v.verify(ch, r2, s2).reason == "MACHINE_MISMATCH"
    assert v._issued[_nonce(ch)]["used"] is False
    r, s = respond(ch, keys["robot-001"])
    assert v.verify(ch, r, s).reason == "OK"


def test_key_membership_oracle_before_signature_documented_limit(lab):
    """Before any signature check, an unauthenticated caller learns whether a key_id is in
    the trust root (KEY_UNTRUSTED vs SIGNATURE_INVALID) and the key_id echoes in details.
    Key ids are hashes of public keys, so this leaks only trust-root membership of a
    public key the attacker already has. Informational."""
    keys, _, _, v = lab
    ch = v.issue("robot-001")
    r, _ = respond(ch, keys["robot-001"])
    fake_sig_trusted = signature_file_bytes(crypto.key_id(keys["robot-001"].public_key()), b"\x00" * 64)
    fake_sig_untrusted = signature_file_bytes(crypto.key_id(crypto.generate_private_key().public_key()),
                                              b"\x00" * 64)
    assert v.verify(ch, r, fake_sig_trusted).reason == "SIGNATURE_INVALID"
    assert v.verify(ch, r, fake_sig_untrusted).reason == "KEY_UNTRUSTED"


@pytest.mark.xfail(strict=True, reason="EV7-01: issue() keeps every nonce forever; expired and used "
                                       "entries are never evicted, so memory grows without bound")
def test_ev7_01_issued_store_is_bounded(lab):
    _, _, clock, v = lab
    for _ in range(5000):
        v.issue("robot-001")
    clock.t += 3600 * 24                         # every one of them is long expired
    v.issue("robot-001")
    v.verify(b"", b"", b"")                       # give any lazy sweep a chance to run
    assert len(v._issued) <= 100


# ---------------------------------------------------------------------------
# Task 5: expiry boundary, clocks, JSON types, claim, names, concurrency
# ---------------------------------------------------------------------------

def test_expiry_window_is_inclusive_and_up_to_ttl_plus_one_second_documented_limit(tmp_path, lab):
    """`>` makes the expiry second inclusive, and int() truncation of a float clock floors
    both `issued` and `now`: a challenge issued at x.0 stays answerable until (x+ttl+1)-epsilon,
    i.e. just under ttl+1 seconds. Harmless at ttl=60 but the docs say `ttl` seconds."""
    keys, tr, _, _ = lab
    clock = Clock(T0 + 0.0)
    v = Verifier("verifier-a", tr, ttl=60, clock=clock)
    ch = v.issue("robot-001")
    r, s = respond(ch, keys["robot-001"])
    clock.t = T0 + 60.999
    assert v.verify(ch, r, s).reason == "OK"
    ch = v.issue("robot-001")                    # issued at T0+60.999 -> recorded as T0+60
    r, s = respond(ch, keys["robot-001"])
    clock.t = T0 + 61.0                          # 0.001 s later: still inside
    assert v.verify(ch, r, s).reason == "OK"


def test_clock_running_backwards_still_accepts_documented_limit(lab):
    """No `now >= issued` check. Verifier clock attacks are declared out of scope (RT-H003)."""
    keys, _, clock, v = lab
    ch = v.issue("robot-001")
    r, s = respond(ch, keys["robot-001"])
    clock.t -= 10**6
    assert v.verify(ch, r, s).reason == "OK"


@pytest.mark.parametrize("bad_now", [-1, 2**53, float("nan")])
def test_out_of_range_clock_fails_closed_at_issue(lab, bad_now):
    """Negative, > 2**53-1 or NaN times cannot be put in a canonical challenge; issue() raises."""
    _, _, clock, v = lab
    clock.t = bad_now
    with pytest.raises(ValueError):
        v.issue("robot-001")


@pytest.mark.parametrize("bad_now", [float("nan"), "soon", None])
def test_broken_clock_fails_closed_at_verify(lab, bad_now):
    keys, _, clock, v = lab
    ch = v.issue("robot-001")
    r, s = respond(ch, keys["robot-001"])
    clock.t = bad_now
    res = v.verify(ch, r, s)
    assert not res.ok and res.reason == "IO_ERROR"
    clock.t = T0
    assert v.verify(ch, r, s).reason == "OK"     # failure did not consume


def test_huge_clock_rejects_as_expired(lab):
    keys, _, clock, v = lab
    ch = v.issue("robot-001")
    r, s = respond(ch, keys["robot-001"])
    clock.t = 10**30
    assert v.verify(ch, r, s).reason == "CHALLENGE_EXPIRED"


@pytest.mark.parametrize("field,value", [
    ("nonce", True), ("nonce", 1), ("nonce", None), ("nonce", ["x"]), ("nonce", "A" * 64),
    ("machine_id", True), ("verifier_id", 0), ("key_id", False),
])
def test_signed_response_with_wrong_json_types_rejected(lab, field, value):
    """Even a trusted robot key signing a response with booleans/ints/uppercase hex in
    place of strings is refused (models a buggy or hostile robot firmware)."""
    keys, _, _, v = lab
    ch = v.issue("robot-001")
    k = keys["robot-001"]
    obj = {"schema": RESPONSE_SCHEMA, "machine_id": "robot-001", "key_id": crypto.key_id(k.public_key()),
           "verifier_id": "verifier-a", "nonce": _nonce(ch)}
    obj[field] = value
    data = json.dumps(obj, separators=(",", ":"), sort_keys=True).encode()
    res = v.verify(ch, data, _sig(k, RESPONSE_PREFIX + data))
    assert not res.ok and res.reason in {"RESPONSE_MALFORMED", "KEY_ID_MISMATCH"}


def test_non_canonical_signed_response_rejected(lab):
    keys, _, _, v = lab
    ch = v.issue("robot-001")
    r, _ = respond(ch, keys["robot-001"])
    spaced = json.dumps(json.loads(r), indent=1).encode()
    assert v.verify(ch, spaced, _sig(keys["robot-001"], RESPONSE_PREFIX + spaced)).reason == "RESPONSE_MALFORMED"


def test_claim_parameter_is_robot_side_only(lab):
    """`claim` changes only what the robot asserts; the verifier binds it via the trust-root
    label (C7) and the challenge (C12). Empty string falls back to the challenge's id."""
    keys, _, _, v = lab
    ch = v.issue("robot-001")
    r, s = respond(ch, keys["robot-001"], claim="")
    assert json.loads(r)["machine_id"] == "robot-001" and v.verify(ch, r, s).reason == "OK"
    ch = v.issue("robot-001")
    r, s = respond(ch, keys["robot-001"], claim="Robot 001!")
    assert v.verify(ch, r, s).reason == "RESPONSE_MALFORMED"


def test_respond_signs_any_well_formed_challenge_documented_limit(lab):
    """The robot checks nothing in the challenge beyond its shape: not the nonce format, not
    expiry, not who the verifier is. So it is a signing oracle for any (verifier_id, nonce)
    under RESPONSE_PREFIX. That is inherent to unauthenticated challenge-response and is
    what makes relay work (see the relay test). Outputs stay inside the response domain."""
    keys, _, _, _ = lab
    odd = canonical_bytes({"schema": "kav.robottrust.challenge/1", "verifier_id": "anything-at-all",
                           "machine_id": "robot-001", "nonce": "not-a-nonce", "issued": 0, "expires": 0})
    r, _ = respond(odd, keys["robot-001"])
    assert json.loads(r)["nonce"] == "not-a-nonce"


def test_same_name_verifiers_do_not_share_or_leak_nonces(lab):
    """Two Verifier objects named 'verifier-a' (e.g. two replicas, or two organisations that
    picked the same name): the nonce store, not the name, separates them."""
    keys, tr, clock, va = lab
    va2 = Verifier("verifier-a", tr, clock=clock)
    ch2 = va2.issue("robot-001")
    r, s = respond(ch2, keys["robot-001"])
    assert va.verify(ch2, r, s).reason == "CHALLENGE_UNKNOWN"
    assert va2.verify(ch2, r, s).reason == "OK"


class _RendezvousClock:
    """A clock that, once armed, makes the first two callers meet before returning.
    verify() reads the clock between the single-use check (C13) and setting used=True,
    so this deterministically widens a window that real schedulers also hit (EV-007
    observed 3/5000 double accepts with time.time and sys.setswitchinterval(1e-6))."""

    def __init__(self):
        self.armed = False
        self.barrier = threading.Barrier(2, timeout=2)

    def __call__(self):
        if self.armed:
            try:
                self.barrier.wait()
            except threading.BrokenBarrierError:   # a locked implementation never pairs up
                pass
        return T0


@pytest.mark.xfail(strict=True, reason="EV7-02: check-then-set on `used` is not atomic; two "
                                       "concurrent verify() calls on one response can both return OK")
def test_ev7_02_concurrent_verify_accepts_at_most_once(lab):
    keys, tr, _, _ = lab
    clock = _RendezvousClock()
    v = Verifier("verifier-a", tr, clock=clock)
    ch = v.issue("robot-001")
    r, s = respond(ch, keys["robot-001"])
    clock.armed = True
    out = []
    threads = [threading.Thread(target=lambda: out.append(v.verify(ch, r, s).ok)) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert out.count(True) <= 1


# ---------------------------------------------------------------------------
# Task 6: relay (out of scope by RT-H003; documented, not fixed)
# ---------------------------------------------------------------------------

def test_live_relay_is_accepted_documented_limit(lab):
    """Mallory talks to verifier-a pretending to be robot-001, and separately talks to the
    real robot-001 pretending to be a verifier. She forwards verifier-a's challenge
    unchanged; the robot answers; she hands the answer back. verifier-a says OK and
    believes it is talking to robot-001. The verifier_id field does not help: the robot
    does not authenticate who sent the challenge, so it signs 'verifier-a' happily."""
    keys, _, _, va = lab
    ch = va.issue("robot-001")                        # to Mallory, who claims to be robot-001
    r, s = respond(ch, keys["robot-001"])             # real robot answers Mallory
    res = va.verify(ch, r, s)                         # Mallory submits it
    assert res.ok and res.message.endswith("(not relay-proof)")


def test_first_presenter_wins_no_channel_binding_documented_limit(lab):
    """An OK is not bound to the transport session that carried it. A party that sees the
    robot's answer in transit and presents it first gets the OK; the genuine session then
    gets CHALLENGE_REUSED. Integrators must bind the OK to their own channel."""
    keys, _, _, va = lab
    ch = va.issue("robot-001")
    r, s = respond(ch, keys["robot-001"])
    assert va.verify(ch, r, s).reason == "OK"         # eavesdropper's session
    assert va.verify(ch, r, s).reason == "CHALLENGE_REUSED"  # the robot's own session


# ---------------------------------------------------------------------------
# Task 7: cross-protocol, both directions
# ---------------------------------------------------------------------------

def test_response_is_not_an_identity_statement(lab, tmp_path):
    keys, tr, _, v = lab
    ch = v.issue("robot-001")
    r, s = respond(ch, keys["robot-001"])
    (tmp_path / "st.json").write_bytes(r)
    (tmp_path / "st.sig").write_bytes(s)
    res = verify_statement(tr, tmp_path / "st.json", tmp_path / "st.sig")
    assert not res.ok and res.reason == "SIGNATURE_INVALID"


def test_response_is_not_a_release_manifest(lab, tmp_path):
    keys, tr, _, v = lab
    ch = v.issue("robot-001")
    r, s = respond(ch, keys["robot-001"])
    rel = tmp_path / "rel"
    rel.mkdir()
    (tmp_path / "MANIFEST.json").write_bytes(r)
    (tmp_path / "MANIFEST.json.sig").write_bytes(s)
    res = verify_release(tr, tmp_path / "MANIFEST.json", tmp_path / "MANIFEST.json.sig", rel)
    assert not res.ok and res.reason == "SIGNATURE_INVALID"


def test_no_prefix_is_a_prefix_of_another_and_tuf_json_cannot_collide():
    """Every RobotTrust signed message starts with 'KAV-ROBOTTRUST-'; the three prefixes
    diverge before their newline, so no message of one kind equals a message of another.
    TUF metadata in RT-E004 signs canonical JSON, which starts with '{', so it can never
    equal RESPONSE_PREFIX + x either (only relevant if a key were shared)."""
    ps = [RESPONSE_PREFIX, IDENTITY_PREFIX, SIGNING_PREFIX]
    assert all(p.endswith(b"\n") and p.count(b"\n") == 1 for p in ps)
    assert not any(a != b and b.startswith(a) for a in ps for b in ps)
    assert not RESPONSE_PREFIX.startswith(b"{")
