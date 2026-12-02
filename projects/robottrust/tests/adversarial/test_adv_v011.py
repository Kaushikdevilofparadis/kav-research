"""EV-003: adversarial review of RobotTrust v0.1.1 (commit e961400).

Scope: strict-by-default (EV1-04) and the published-test-key denylist (EV1-08),
plus what the EV1-07 test conversion does and does not show.

Conventions as in EV-001: a test for an UNFIXED weakness asserts the desired
behaviour and is xfail(strict=True) with an EV3-NN id, so a fix turns it into
XPASS -> FAIL and forces EV-003 to be updated. Passing tests document behaviour
that is either closed or deliberately in scope. Everything runs in pytest
tmp_path (KAV-owned). Every key is generated fresh at test time; no private key
or seed is stored in this file (only RFC 8032 PUBLIC keys, which are public).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import CREATED, REPO, Release, trust_root_json
from robottrust import crypto
from robottrust import verify as verify_mod
from robottrust.canonical import SIGNING_PREFIX
from robottrust.cli import main as cli_main
from robottrust.manifest import build_manifest, sign_manifest, signature_file_bytes
from robottrust.verify import Reject, load_trust_root

import _ed25519_ref as ref

PARAMS = "config/params.yaml"
GOOD = b"rate: 10\n"
EVIL = b"rate: 99\n"           # same length as GOOD: size check cannot help

# RFC 8032 section 7.2 (Ed25519ctx) public keys. The matching secret keys are
# printed in the RFC next to them. Checked 2026-12-02: the RFC text (rfc-editor.org)
# lists these values, and pyca derives exactly these PURE Ed25519 public keys from
# the printed secrets, so anyone can make pure Ed25519 signatures under them.
RFC8032_S72_KEYS = (
    "dfc9425e4f968f7f0c29f0259cf5f9aed6851c2bb4ad8bfb860cfee0ab248292",  # 7.2 foo/bar/foo2
    "0f1d1274943b91415889152e893d80e93275a1fc0b65fd71b4b0dda10ad7d772",  # 7.2 foo3
)
RFC8032_TEST1 = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"


def _trust_root_with_hex(path: Path, *hexkeys: str) -> Path:
    path.write_text(json.dumps({"schema": "kav.robottrust.trustroot/1", "keys": [
        {"key_id": crypto.key_id(bytes.fromhex(h)), "label": f"k{i}", "public_key": h}
        for i, h in enumerate(hexkeys)]}))
    return path


def _negate(pub_hex: str) -> str:
    """-A: same y, x sign bit flipped (A is never x = 0 for these keys)."""
    raw = bytearray(bytes.fromhex(pub_hex))
    raw[31] ^= 0x80
    return raw.hex()


# =====================================================================================
# Q1  Is EV1-04 closed on every entry point?
# =====================================================================================

def test_ev3_q1_default_library_and_cli_reject_added_file(release, capsys):
    """Closed: both the library default and the CLI default reject an added file."""
    (release.root / "config/backdoor").write_bytes(b"#!/bin/sh\n")
    assert release.verify().reason == "UNLISTED_FILE"
    code = cli_main(["verify", str(release.root), "--manifest", str(release.manifest),
                     "--signature", str(release.sig), "--trust-root", str(release.trust_root)])
    assert code == 1 and json.loads(capsys.readouterr().out)["reason"] == "UNLISTED_FILE"


def test_ev3_q1_strict_is_keyword_only(release):
    """Closed: strict cannot be switched off by a positional argument."""
    with pytest.raises(TypeError):
        verify_mod.verify_release(release.trust_root, release.manifest, release.sig,
                                  release.root, False)


@pytest.mark.parametrize("falsy", [None, 0, "", []], ids=["None", "0", "empty-str", "empty-list"])
@pytest.mark.xfail(strict=True, reason="EV3-01: strict is tested for truthiness; any falsy "
                   "non-bool (e.g. strict=cfg.get('strict') -> None) silently opts out")
def test_ev3_01_non_bool_strict_does_not_silently_disable_the_walk(release, falsy):
    (release.root / "config/backdoor").write_bytes(b"#!/bin/sh\n")
    try:
        r = release.verify(strict=falsy)
    except verify_mod.UsageError:
        return                                   # acceptable: refuse ambiguous input
    assert r.reason == "UNLISTED_FILE"


@pytest.mark.xfail(strict=True, reason="EV3-02: an ACCEPT under --allow-unlisted / strict=False "
                   "is byte-identical to a strict ACCEPT; the opt-out is not recorded or warned")
def test_ev3_02_opt_out_is_visible_in_the_cli_output(release, capsys):
    (release.root / "config/backdoor").write_bytes(b"#!/bin/sh\n")
    code = cli_main(["verify", str(release.root), "--manifest", str(release.manifest),
                     "--signature", str(release.sig), "--trust-root", str(release.trust_root),
                     "--allow-unlisted"])
    out, err = capsys.readouterr()
    assert code == 0                                       # the opt-out itself is legitimate
    res = json.loads(out)
    # Desired (EV1-04 required change): the output names the risk / the mode.
    assert ("unlisted" in (res.get("detail") or "").lower()) or ("unlisted" in err.lower()) \
        or ("strict" in res)


@pytest.mark.xfail(strict=True, reason="EV3-02: contradictory --strict --allow-unlisted is "
                   "accepted silently and resolves to the NON-strict mode")
def test_ev3_02_contradictory_flags_are_a_usage_error(release, capsys):
    (release.root / "config/backdoor").write_bytes(b"#!/bin/sh\n")
    code = cli_main(["verify", str(release.root), "--manifest", str(release.manifest),
                     "--signature", str(release.sig), "--trust-root", str(release.trust_root),
                     "--strict", "--allow-unlisted"])
    capsys.readouterr()
    assert code in (1, 2)


def _load_rt_e001_harness():
    path = REPO / "experiments" / "RT-E001" / "run_experiment.py"
    if not path.exists():
        pytest.skip("RT-E001 harness not present")
    spec = importlib.util.spec_from_file_location("rt_e001_harness_ev3", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.xfail(strict=True, reason="EV3-03: the RT-E001 harness records 'strict=False' in "
                   "every result's operation string, but since v0.1.1 it actually runs strict")
def test_ev3_03_rt_e001_harness_records_the_mode_it_actually_ran():
    import inspect
    mod = _load_rt_e001_harness()
    actual_default = inspect.signature(verify_mod.verify_release).parameters["strict"].default
    op = mod.operation_string({})          # what results.json says was called for test 1
    assert f"strict={actual_default!r}" in op, op


# =====================================================================================
# Q2  New problems introduced by strict-by-default (fixture generator, real layout)
# =====================================================================================

@pytest.fixture
def ros2(fixture_tree, tmp_path):
    """The 25-file simulated ROS 2 release from experiments/fixtures, signed."""
    root = fixture_tree("ros2")
    rel = Release(tmp_path, root=root)
    return rel


def test_ev3_q2_authentic_fixture_accepts(ros2):
    assert ros2.verify().reason == "OK"


def test_ev3_q2_manifest_and_signature_inside_root_accept(ros2):
    """Not a false reject: the own-inode exemption covers in-root manifest/signature,
    also after the whole release is copied (new inodes, same paths)."""
    os.replace(ros2.manifest, ros2.root / "robottrust-manifest.json")
    os.replace(ros2.sig, ros2.root / "robottrust-manifest.json.sig")
    ros2.manifest, ros2.sig = ros2.root / "robottrust-manifest.json", ros2.root / "robottrust-manifest.json.sig"
    assert ros2.verify().reason == "OK"


def test_ev3_q2_in_root_manifest_but_verifier_given_another_copy_rejects(ros2, tmp_path):
    """Operational false reject (documented, not a weakness): the manifest ships inside
    the release, but CI verifies a separately downloaded copy of the same bytes."""
    inroot = ros2.root / "robottrust-manifest.json"
    inroot.write_bytes(ros2.manifest.read_bytes())          # different inode, same bytes
    r = ros2.verify()
    assert (r.reason, r.details["path"]) == ("UNLISTED_FILE", "robottrust-manifest.json")


def test_ev3_q2_python_bytecode_written_at_run_time_rejects(ros2):
    """Operational false reject: running the Python node once from the install space
    writes __pycache__/*.pyc into the release tree; re-verification then fails, and the
    only remedy offered is the all-or-nothing --allow-unlisted (see EV3-04)."""
    sp = ros2.root / "install/kav_demo_perception/lib/python3.12/site-packages"
    subprocess.run([sys.executable, "-c", "import kav_demo_perception.detector"],
                   env={"PYTHONPATH": str(sp), "PATH": os.environ.get("PATH", "/usr/bin:/bin")},
                   check=True)
    assert list(sp.rglob("*.pyc"))
    r = ros2.verify()
    assert r.reason == "UNLISTED_FILE" and "__pycache__" in r.details["path"]
    assert ros2.verify(strict=False).ok


def test_ev3_q2_symlink_install_tree_cannot_even_be_signed(fixture_tree, tmp_path):
    """Pre-existing, unchanged by v0.1.1: colcon --symlink-install trees are refused by
    the BUILDER, so strict-default adds no new false reject for them."""
    from robottrust.manifest import BuildError
    root = fixture_tree("symlinked")
    p = root / "install/kav_demo_perception/lib/python3.12/site-packages/kav_demo_perception/detector.py"
    src = tmp_path / "src_detector.py"
    src.write_bytes(p.read_bytes())
    p.unlink()
    os.symlink(src, p)
    with pytest.raises(BuildError, match="symlink"):
        build_manifest(root, release_id="r", release_seq=1, release_version="1",
                       publisher_key_id="0" * 64, created=CREATED)


def test_ev3_05_unlisted_empty_directories_are_accepted(ros2):
    """Behaviour per spec 7.2 ('empty directories are permitted'), but RT-H001 v1.1
    Statement (c) says the release directory contains no '... directory entry ...
    absent from the manifest'. The manifest has no directory entries, so any added
    empty directory is such an entry. Here: a PEP 420 namespace-package directory
    in site-packages and an ament-index-shaped directory. Both ACCEPT."""
    sp = ros2.root / "install/kav_demo_perception/lib/python3.12/site-packages"
    (sp / "evil_ns").mkdir()
    (ros2.root / "install/evil_pkg/share/ament_index/resource_index/packages/evil_pkg").mkdir(parents=True)
    assert ros2.verify().reason == "OK"
    # ...and the empty directory is importable (PEP 420): its presence changes behaviour
    # of code that probes `import evil_ns`.
    proc = subprocess.run([sys.executable, "-c", "import evil_ns"], env={"PYTHONPATH": str(sp)},
                          capture_output=True)
    assert proc.returncode == 0


def test_ev3_q2_many_empty_dirs_cost_linear_time_then_accept(release):
    """DoS bound (info): 20 000 unlisted empty directories are walked and ACCEPTED.
    The cost is linear (about 18 us per directory observed); an attacker with write
    access can already force a reject by deleting a file, so no new capability."""
    for i in range(20_000):
        os.mkdir(release.root / f"d{i:06d}")
    assert release.verify().reason == "OK"


def test_ev3_q2_deep_tree_fails_closed(release):
    """A >1000-deep directory chain ends in RecursionError -> IO_ERROR (reject)."""
    fd = os.open(release.root, os.O_RDONLY)
    try:
        for _ in range(1200):
            os.mkdir("a", dir_fd=fd)
            nfd = os.open("a", os.O_RDONLY, dir_fd=fd)
            os.close(fd)
            fd = nfd
    finally:
        os.close(fd)
    r = release.verify()
    assert not r.ok and r.reason == "IO_ERROR"


# =====================================================================================
# Q3  EV1-08 denylist: placement and bypasses
# =====================================================================================

def test_ev3_q3_uppercase_whitespace_and_escaped_forms_still_refused(tmp_path):
    """Closed: upper-case hex and padded strings fail the lowercase-hex rule; a JSON
    \\u-escaped spelling is decoded before the denylist lookup."""
    for variant in (RFC8032_TEST1.upper(), " " + RFC8032_TEST1, RFC8032_TEST1 + "\n"):
        p = tmp_path / "tr.json"
        p.write_text(json.dumps({"schema": "kav.robottrust.trustroot/1", "keys": [
            {"key_id": crypto.key_id(bytes.fromhex(RFC8032_TEST1)), "label": "x",
             "public_key": variant}]}))
        with pytest.raises(Reject) as e:
            load_trust_root(p)
        assert e.value.reason == "TRUST_ROOT_INVALID"
    p = tmp_path / "tr-escaped.json"
    escaped = "\\u0064" + RFC8032_TEST1[1:]          # 'd' written as d
    p.write_text('{"schema":"kav.robottrust.trustroot/1","keys":[{"key_id":"%s",'
                 '"label":"x","public_key":"%s"}]}' % (crypto.key_id(bytes.fromhex(RFC8032_TEST1)), escaped))
    with pytest.raises(Reject) as e:
        load_trust_root(p)
    assert e.value.reason == "TRUST_ROOT_INVALID" and "published" in e.value.message


@pytest.mark.parametrize("pk", RFC8032_S72_KEYS, ids=["s7.2-foo", "s7.2-foo3"])
@pytest.mark.xfail(strict=True, reason="EV3-06: RFC 8032 section 7.2 (Ed25519ctx) test keys are "
                   "published key pairs too, and are not on the denylist")
def test_ev3_06_rfc8032_section_7_2_keys_refused(tmp_path, pk):
    with pytest.raises(Reject):
        load_trust_root(_trust_root_with_hex(tmp_path / "tr.json", pk))


@pytest.mark.xfail(strict=True, reason="EV3-06: the negation -A of a published key is not on "
                   "the denylist; its private scalar is -a, derivable from the published seed")
def test_ev3_06_negated_published_key_refused(tmp_path):
    with pytest.raises(Reject):
        load_trust_root(_trust_root_with_hex(tmp_path / "tr.json", _negate(RFC8032_TEST1)))


def test_ev3_06_knowing_a_gives_accept_under_minus_a(tmp_path):
    """Why the negation matters, shown with a FRESH throwaway key (no published seed is
    used or stored): whoever knows the private half of A can produce an ACCEPT under -A.
    So an exact-encoding denylist is evaded by flipping one bit."""
    key = crypto.generate_private_key()
    seed = key.private_bytes_raw()
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    neg_pub = _negate(crypto.public_key_raw(key.public_key()).hex())
    neg_kid = crypto.key_id(bytes.fromhex(neg_pub))
    root = tmp_path / "root"
    (root / "config").mkdir(parents=True)
    (root / PARAMS).write_bytes(EVIL)
    m = build_manifest(root, release_id="example-nav-stack", release_seq=3,
                       release_version="0.3.0", publisher_key_id=neg_kid, created=CREATED)
    sig = ref.sign_with_scalar((-a) % ref.L, bytes.fromhex(neg_pub), SIGNING_PREFIX + m)
    (tmp_path / "m").write_bytes(m)
    (tmp_path / "s").write_bytes(signature_file_bytes(neg_kid, sig))
    tr = _trust_root_with_hex(tmp_path / "tr.json", neg_pub)
    r = verify_mod.verify_release(tr, tmp_path / "m", tmp_path / "s", root)
    assert r.reason == "OK"


# =====================================================================================
# Q4  EV1-07: the converted test passes because of WHERE its race fires
# =====================================================================================

@pytest.fixture
def outside(tmp_path):
    d = tmp_path / "attacker"
    d.mkdir()
    (d / "params.yaml").write_bytes(EVIL)
    return d


@pytest.mark.xfail(strict=True, reason="EV3-07 (EV1-07 still open): a listed file replaced by "
                   "rename AFTER it was hashed and BEFORE the strict walk -> OK, path names attacker bytes")
def test_ev3_07_rename_over_listed_file_between_v17_and_v18(release, tmp_path, monkeypatch):
    staged = release.root / "config" / ".staged"          # attacker writes beside the target...
    real_listdir, fired = os.listdir, []

    def racing_listdir(fd):
        if not fired:                                      # first listdir == start of V18
            fired.append(1)
            staged.write_bytes(EVIL)
            os.replace(staged, release.root / PARAMS)      # ...and atomically renames it over
        return real_listdir(fd)

    monkeypatch.setattr(verify_mod.os, "listdir", racing_listdir)
    r = release.verify()
    assert fired
    assert (not r.ok) or (release.root / PARAMS).read_bytes() == GOOD


@pytest.mark.xfail(strict=True, reason="EV3-07 (EV1-07 still open): the converted EV1-07 swap, "
                   "fired after the strict walk has passed config/ -> OK, path names attacker bytes")
def test_ev3_07_directory_swap_after_walk_passed_it(release, outside, monkeypatch):
    real_listdir, calls = os.listdir, []

    def racing_listdir(fd):
        calls.append(1)
        if len(calls) == 3:          # 1: root, 2: config/, 3: share/  (byte-sorted walk)
            os.rename(release.root / "config", release.root / "config.orig")
            os.symlink(outside, release.root / "config")
        return real_listdir(fd)

    monkeypatch.setattr(verify_mod.os, "listdir", racing_listdir)
    r = release.verify()
    assert len(calls) >= 3
    assert (not r.ok) or (release.root / PARAMS).read_bytes() == GOOD


def test_ev3_07_the_converted_test_only_passes_because_its_race_precedes_v18(release, outside, monkeypatch):
    """Control: the SAME swap as test_ev1_07_directory_swap_during_verification, with the
    opt-out. Without the walk it is OK again. The v0.1.1 'fix' is the walk running later
    than the race, not any binding between the verdict and the bytes on disk."""
    real_open, fired = os.open, []

    def racing_open(path, flags, *a, **kw):
        if path == "params.yaml" and not fired:
            fired.append(1)
            os.rename(release.root / "config", release.root / "config.orig")
            os.symlink(outside, release.root / "config")
        return real_open(path, flags, *a, **kw)

    monkeypatch.setattr(verify_mod.os, "open", racing_open)
    r = release.verify(strict=False)
    assert fired and r.ok and (release.root / PARAMS).read_bytes() == EVIL
