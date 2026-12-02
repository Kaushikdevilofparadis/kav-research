"""Tests for robottrust.cli. Every key is generated inside pytest's tmp_path."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from robottrust import cli, crypto

SRC = Path(__file__).resolve().parents[1] / "src"
CREATED = "2026-12-01T00:00:00Z"


def run(capsys, *argv):
    """Call cli.main in-process; return (exit code, stdout, stderr)."""
    try:
        code = cli.main([str(a) for a in argv])
    except SystemExit as e:   # argparse usage errors
        code = e.code
    out, err = capsys.readouterr()
    return code, out, err


@pytest.fixture
def keys(tmp_path, capsys):
    """keygen into tmp_path/keys; returns (private path, public path, key_id)."""
    code, out, _ = run(capsys, "keygen", "--out-dir", tmp_path / "keys", "--name", "pub1")
    assert code == 0
    kid = next(l.split()[1] for l in out.splitlines() if l.startswith("key_id:"))
    return tmp_path / "keys" / "pub1.key", tmp_path / "keys" / "pub1.pub", kid


@pytest.fixture
def release_dir(tmp_path):
    root = tmp_path / "release"
    (root / "config").mkdir(parents=True)
    (root / "share" / "nav").mkdir(parents=True)
    (root / "config" / "params.yaml").write_bytes(b"rate: 10\n")
    (root / "share" / "nav" / ".keep").write_bytes(b"")
    return root


@pytest.fixture
def signed(tmp_path, capsys, keys, release_dir):
    """A full publisher flow through the CLI: trust root, manifest, signature."""
    priv, pub, kid = keys
    tr, man = tmp_path / "trust-root.json", tmp_path / "robottrust-manifest.json"
    assert run(capsys, "trust-root", pub, "--label", "Example publisher", "-o", tr)[0] == 0
    assert run(capsys, "manifest", "create", release_dir, "--release-id", "example-nav-stack",
               "--sequence", "3", "--version", "0.3.0", "--publisher-key", pub,
               "--created", CREATED, "-o", man)[0] == 0
    assert run(capsys, "manifest", "sign", man, "--key", priv)[0] == 0
    return {"root": release_dir, "tr": tr, "man": man, "sig": Path(str(man) + ".sig"),
            "priv": priv, "pub": pub, "kid": kid}


def verify(capsys, s, *extra):
    code, out, err = run(capsys, "verify", s["root"], "--manifest", s["man"],
                         "--signature", s["sig"], "--trust-root", s["tr"], *extra)
    return code, (json.loads(out) if out.strip() else None), err


# ---------------------------------------------------------------- keygen

def test_keygen_writes_0600_private_and_public_key(tmp_path, capsys):
    code, out, err = run(capsys, "keygen", "--out-dir", tmp_path / "k", "--name", "lab")
    assert code == 0
    priv, pub = tmp_path / "k" / "lab.key", tmp_path / "k" / "lab.pub"
    assert stat.S_IMODE(priv.stat().st_mode) == 0o600
    pub_hex = pub.read_text().strip()
    kid = crypto.key_id(bytes.fromhex(pub_hex))
    assert f"key_id: {kid}" in out
    # The printed key_id belongs to the private key on disk.
    assert crypto.key_id(crypto.load_private_key(priv).public_key()) == kid


def test_keygen_never_prints_private_key_material(tmp_path, capsys):
    code, out, err = run(capsys, "keygen", "--out-dir", tmp_path / "k")
    assert code == 0
    pem = (tmp_path / "k" / "robottrust-signing.key").read_text()
    body = "".join(l for l in pem.splitlines() if not l.startswith("-----"))
    seed_hex = crypto.load_private_key(tmp_path / "k" / "robottrust-signing.key").private_bytes_raw().hex()
    for secret in (body, seed_hex, "PRIVATE KEY"):
        assert secret not in out and secret not in err


def test_keygen_default_dir_is_home_kav_keys(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    assert run(capsys, "keygen")[0] == 0
    keydir = tmp_path / "home" / ".kav" / "keys"
    assert (keydir / "robottrust-signing.key").exists()
    assert stat.S_IMODE(keydir.stat().st_mode) == 0o700


def test_keygen_refuses_to_overwrite(tmp_path, capsys):
    args = ("keygen", "--out-dir", tmp_path / "k", "--name", "x")
    assert run(capsys, *args)[0] == 0
    before = (tmp_path / "k" / "x.key").read_bytes()
    code, _, err = run(capsys, *args)
    assert code == 1 and "refusing to overwrite" in err
    assert (tmp_path / "k" / "x.key").read_bytes() == before


def test_keygen_refuses_if_only_public_file_exists(tmp_path, capsys):
    (tmp_path / "k").mkdir()
    (tmp_path / "k" / "x.pub").write_text("old\n")
    code, _, err = run(capsys, "keygen", "--out-dir", tmp_path / "k", "--name", "x")
    assert code == 1 and "refusing to overwrite" in err
    assert not (tmp_path / "k" / "x.key").exists()   # nothing half-written


def test_keygen_refuses_inside_git_work_tree(tmp_path, capsys):
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    code, _, err = run(capsys, "keygen", "--out-dir", repo / "sub" / "keys")
    assert code == 1 and "git working tree" in err
    assert not (repo / "sub").exists()


def test_keygen_refuses_inside_git_worktree_file(tmp_path, capsys):
    repo = tmp_path / "wt"
    repo.mkdir()
    (repo / ".git").write_text("gitdir: /elsewhere\n")  # git worktree / submodule form
    assert run(capsys, "keygen", "--out-dir", repo)[0] == 1


def test_keygen_allow_in_repo_overrides(tmp_path, capsys):
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    code, _, _ = run(capsys, "keygen", "--out-dir", repo / "keys", "--allow-in-repo")
    assert code == 0 and (repo / "keys" / "robottrust-signing.key").exists()


@pytest.mark.parametrize("name", ["../evil", "a/b", ".hidden", "", "x" * 65, "sp ace"])
def test_keygen_rejects_unsafe_names(tmp_path, capsys, name):
    assert run(capsys, "keygen", "--out-dir", tmp_path / "k", "--name", name)[0] == 1


# ---------------------------------------------------------------- trust-root

def test_trust_root_round_trips_through_verifier_loader(tmp_path, capsys, keys):
    from robottrust.verify import load_trust_root
    _, pub, kid = keys
    code, out, _ = run(capsys, "trust-root", pub, "-o", tmp_path / "tr.json")
    assert code == 0 and kid in out
    loaded = load_trust_root(tmp_path / "tr.json")
    assert list(loaded) == [kid] and loaded[kid].label == "pub1"


def test_trust_root_rejects_low_order_public_key(tmp_path, capsys):
    bad = tmp_path / "identity.pub"
    bad.write_text("01" + "00" * 31 + "\n")   # the identity point (Agent 04 F1)
    code, _, err = run(capsys, "trust-root", bad, "-o", tmp_path / "tr.json")
    assert code == 1 and "low-order" in err
    assert not (tmp_path / "tr.json").exists()


def test_trust_root_label_count_and_overwrite(tmp_path, capsys, keys):
    _, pub, _ = keys
    out = tmp_path / "tr.json"
    assert run(capsys, "trust-root", pub, "--label", "a", "--label", "b", "-o", out)[0] == 1
    assert run(capsys, "trust-root", pub, "--label", 'bad"label', "-o", out)[0] == 1
    assert run(capsys, "trust-root", pub, "-o", out)[0] == 0
    assert run(capsys, "trust-root", pub, "-o", out)[0] == 1
    assert run(capsys, "trust-root", pub, "-o", out, "--force")[0] == 0


# ---------------------------------------------------------------- manifest create

def test_manifest_create_matches_library_builder(tmp_path, capsys, keys, release_dir):
    from robottrust.manifest import build_manifest
    _, pub, kid = keys
    out = tmp_path / "m.json"
    code, stdout, _ = run(capsys, "manifest", "create", release_dir, "--release-id", "nav",
                          "--sequence", "7", "--version", "1.0.0", "--publisher-key", pub,
                          "--created", CREATED, "-o", out)
    assert code == 0 and "2 artifacts" in stdout
    assert out.read_bytes() == build_manifest(release_dir, release_id="nav", release_seq=7,
                                              release_version="1.0.0", publisher_key_id=kid,
                                              created=CREATED)


@pytest.mark.parametrize("seq", ["0", "-1", "+3", "1.5", "1_0", " 3", "abc"])
def test_manifest_create_sequence_must_be_plain_positive_int(tmp_path, capsys, keys, release_dir, seq):
    code, _, _ = run(capsys, "manifest", "create", release_dir, "--release-id", "nav",
                     "--sequence", seq, "--version", "1", "--publisher-key", keys[1],
                     "-o", tmp_path / "m.json")
    assert code == 2


@pytest.mark.parametrize("bad", [("--release-id", "UPPER"), ("--version", "_bad"),
                                 ("--created", "2026-02-30T00:00:00Z")])
def test_manifest_create_invalid_fields_refused(tmp_path, capsys, keys, release_dir, bad):
    args = {"--release-id": "nav", "--version": "1.0", "--created": CREATED}
    args[bad[0]] = bad[1]
    flat = [x for kv in args.items() for x in kv]
    code, _, err = run(capsys, "manifest", "create", release_dir, "--sequence", "1",
                       "--publisher-key", keys[1], "-o", tmp_path / "m.json", *flat)
    assert code == 1 and "cannot build manifest" in err
    assert not (tmp_path / "m.json").exists()


def test_manifest_create_refuses_symlink_in_release(tmp_path, capsys, keys, release_dir):
    (release_dir / "link").symlink_to(release_dir / "config" / "params.yaml")
    code, _, err = run(capsys, "manifest", "create", release_dir, "--release-id", "nav",
                       "--sequence", "1", "--version", "1", "--publisher-key", keys[1],
                       "-o", tmp_path / "m.json")
    assert code == 1 and "symlink" in err


def test_manifest_create_missing_dir_and_bad_pub(tmp_path, capsys, keys):
    base = ["manifest", "create", tmp_path / "nope", "--release-id", "nav", "--sequence", "1",
            "--version", "1", "-o", tmp_path / "m.json"]
    assert run(capsys, *base, "--publisher-key", keys[1])[0] == 1
    junk = tmp_path / "junk.pub"
    junk.write_text("not a key\n")
    assert run(capsys, *base, "--publisher-key", junk)[0] == 1
    assert run(capsys, *base, "--publisher-key", keys[0])[0] == 1  # a PEM private key is not a .pub


def test_manifest_create_refuses_overwrite_unless_force(tmp_path, capsys, keys, release_dir):
    out = tmp_path / "m.json"
    out.write_text("keep me")
    base = ["manifest", "create", release_dir, "--release-id", "nav", "--sequence", "1",
            "--version", "1", "--publisher-key", keys[1], "-o", out]
    assert run(capsys, *base)[0] == 1 and out.read_text() == "keep me"
    assert run(capsys, *base, "--force")[0] == 0 and out.read_bytes().startswith(b'{"artifacts"')


def test_manifest_create_warns_when_output_inside_release(tmp_path, capsys, keys, release_dir):
    code, _, err = run(capsys, "manifest", "create", release_dir, "--release-id", "nav",
                       "--sequence", "1", "--version", "1", "--publisher-key", keys[1],
                       "-o", release_dir / "m.json")
    assert code == 0 and "warning" in err


# ---------------------------------------------------------------- manifest sign

def test_manifest_sign_writes_202_byte_signature(signed):
    data = signed["sig"].read_bytes()
    assert len(data) == 202 and data.startswith(f"ed25519 {signed['kid']} ".encode())


def test_manifest_sign_refuses_wrong_key(tmp_path, capsys, signed):
    assert run(capsys, "keygen", "--out-dir", tmp_path / "k2", "--name", "other")[0] == 0
    code, _, err = run(capsys, "manifest", "sign", signed["man"], "--key",
                       tmp_path / "k2" / "other.key", "-o", tmp_path / "x.sig")
    assert code == 1 and "publisher_key_id" in err
    assert not (tmp_path / "x.sig").exists()


def test_manifest_sign_refuses_non_canonical_manifest(tmp_path, capsys, signed):
    pretty = tmp_path / "pretty.json"
    pretty.write_text(json.dumps(json.loads(signed["man"].read_bytes()), indent=2))
    code, _, err = run(capsys, "manifest", "sign", pretty, "--key", signed["priv"])
    assert code == 1 and "MANIFEST_MALFORMED" in err


def test_manifest_sign_bad_key_file_does_not_echo_contents(tmp_path, capsys, signed):
    bad = tmp_path / "bad.key"
    pem_word = "PRIVATE " + "KEY"  # split so the repo secret scanner does not flag this dummy
    bad.write_text(f"-----BEGIN {pem_word}-----\nU0VDUkVUU0VDUkVU\n-----END {pem_word}-----\n")
    os.chmod(bad, 0o600)
    code, out, err = run(capsys, "manifest", "sign", signed["man"], "--key", bad,
                         "-o", tmp_path / "x.sig")
    assert code == 1 and "U0VDUkVU" not in out + err
    assert run(capsys, "manifest", "sign", signed["man"], "--key", tmp_path / "missing.key")[0] == 1


def test_manifest_sign_warns_on_loose_key_permissions(tmp_path, capsys, signed):
    os.chmod(signed["priv"], 0o644)
    code, _, err = run(capsys, "manifest", "sign", signed["man"], "--key", signed["priv"],
                       "-o", tmp_path / "x.sig")
    assert code == 0 and "0644" in err


def test_manifest_sign_refuses_overwrite_unless_force(capsys, signed):
    before = signed["sig"].read_bytes()
    assert run(capsys, "manifest", "sign", signed["man"], "--key", signed["priv"])[0] == 1
    assert run(capsys, "manifest", "sign", signed["man"], "--key", signed["priv"], "--force")[0] == 0
    assert signed["sig"].read_bytes() == before   # Ed25519 is deterministic


# ---------------------------------------------------------------- verify

def test_end_to_end_accept_then_tamper_reject(capsys, signed):
    code, res, _ = verify(capsys, signed, "--strict")
    assert code == 0
    assert res == {"verdict": "ACCEPT", "reason": "OK", "detail": "all checks passed",
                   "path": None, "key_id": signed["kid"], "key_label": "Example publisher",
                   "release_id": "example-nav-stack", "release_seq": 3,
                   "manifest_sha256": res["manifest_sha256"]}
    (signed["root"] / "config" / "params.yaml").write_bytes(b"rate: 99\n")   # same length
    code, res, _ = verify(capsys, signed)
    assert code == 1
    assert (res["verdict"], res["reason"], res["path"]) == \
        ("REJECT", "ARTIFACT_DIGEST_MISMATCH", "config/params.yaml")


def test_verify_tampered_manifest_is_signature_invalid(capsys, signed):
    data = signed["man"].read_bytes().replace(b'"release_seq":3', b'"release_seq":9')
    signed["man"].write_bytes(data)
    code, res, _ = verify(capsys, signed)
    assert (code, res["reason"]) == (1, "SIGNATURE_INVALID")


@pytest.mark.parametrize("mutate,reason", [
    (lambda s: s["sig"].unlink(), "SIGNATURE_MISSING"),
    (lambda s: s["man"].unlink(), "MANIFEST_MISSING"),
    (lambda s: s["tr"].unlink(), "TRUST_ROOT_MISSING"),
    (lambda s: (s["root"] / "share" / "nav" / ".keep").unlink(), "ARTIFACT_MISSING"),
    (lambda s: (s["root"] / "config" / "params.yaml").write_bytes(b"rate: 100\n"),
     "ARTIFACT_SIZE_MISMATCH"),
])
def test_verify_rejections_exit_1(capsys, signed, mutate, reason):
    mutate(signed)
    code, res, _ = verify(capsys, signed)
    assert (code, res["verdict"], res["reason"]) == (1, "REJECT", reason)


def test_verify_untrusted_key(tmp_path, capsys, signed):
    assert run(capsys, "keygen", "--out-dir", tmp_path / "k2", "--name", "other")[0] == 0
    assert run(capsys, "trust-root", tmp_path / "k2" / "other.pub", "-o", signed["tr"], "--force")[0] == 0
    code, res, _ = verify(capsys, signed)
    assert (code, res["reason"]) == (1, "KEY_UNTRUSTED")


def test_verify_strict_unlisted_file(capsys, signed):
    (signed["root"] / "extra.bin").write_bytes(b"x")
    code, res, _ = verify(capsys, signed)                 # strict by default (v0.1.1)
    assert (code, res["reason"], res["path"]) == (1, "UNLISTED_FILE", "extra.bin")
    code, res, _ = verify(capsys, signed, "--strict")     # still accepted, now a no-op
    assert (code, res["reason"]) == (1, "UNLISTED_FILE")
    assert verify(capsys, signed, "--allow-unlisted")[0] == 0   # explicit opt-out


def test_verify_release_id_and_rollback_floor(capsys, signed):
    assert verify(capsys, signed, "--release-id", "example-nav-stack", "--min-sequence", "3")[0] == 0
    code, res, _ = verify(capsys, signed, "--release-id", "example-nav-stack", "--min-sequence", "4")
    assert (code, res["reason"]) == (1, "ROLLBACK_DETECTED")
    code, res, _ = verify(capsys, signed, "--release-id", "other-line")
    assert (code, res["reason"]) == (1, "RELEASE_MISMATCH")


def test_verify_min_sequence_without_release_id_is_usage_error(capsys, signed):
    code, res, err = verify(capsys, signed, "--min-sequence", "1")
    assert code == 2 and res is None and "requires expected_release_id" in err


def test_verify_missing_root_is_io_error_reject(tmp_path, capsys, signed):
    signed["root"] = tmp_path / "no-such-dir"
    code, res, _ = verify(capsys, signed)
    assert (code, res["reason"]) == (1, "IO_ERROR")


@pytest.mark.parametrize("argv", [
    ["verify"],
    ["verify", "x", "--manifest", "m", "--signature", "s"],            # no --trust-root
    ["verify", "x", "--manifest", "m", "--signature", "s", "--trust-root", "t",
     "--release-id", "a", "--min-sequence", "zero"],
    ["manifest"], ["frobnicate"], [],
])
def test_usage_errors_exit_2(capsys, argv):
    assert run(capsys, *argv)[0] == 2


def test_internal_cli_bug_exits_2(capsys, monkeypatch, signed):
    def boom(*a, **k):
        raise RuntimeError("simulated bug outside the verifier")
    monkeypatch.setattr(cli, "verify_release", boom)
    code, res, err = verify(capsys, signed)
    assert code == 2 and res is None and "internal error" in err


# ---------------------------------------------------------------- the installed entry point

def test_module_entry_point_end_to_end_on_rt_e001_fixture(tmp_path, fixture_tree):
    """Run the real process (python -m robottrust.cli) on the 25-file simulated ROS 2 fixture."""
    env = {**os.environ, "PYTHONPATH": str(SRC), "HOME": str(tmp_path / "home")}

    def rt(*argv):
        return subprocess.run([sys.executable, "-m", "robottrust.cli", *map(str, argv)],
                              capture_output=True, text=True, env=env, cwd=tmp_path)

    root = fixture_tree()
    keydir = tmp_path / "home" / ".kav" / "keys"
    assert rt("keygen").returncode == 0
    assert rt("trust-root", keydir / "robottrust-signing.pub").returncode == 0
    r = rt("manifest", "create", root, "--release-id", "kav-demo", "--sequence", "1",
           "--version", "0.1.0", "--publisher-key", keydir / "robottrust-signing.pub")
    assert r.returncode == 0, r.stderr
    assert rt("manifest", "sign", "robottrust-manifest.json",
              "--key", keydir / "robottrust-signing.key").returncode == 0
    v = ["verify", root, "--manifest", "robottrust-manifest.json", "--signature",
         "robottrust-manifest.json.sig", "--trust-root", "trust-root.json", "--strict"]
    r = rt(*v)
    assert r.returncode == 0 and json.loads(r.stdout)["verdict"] == "ACCEPT"
    target = next(p for p in sorted(root.rglob("*.yaml")))
    data = bytearray(target.read_bytes())
    data[0] ^= 0x01                                  # one bit flip
    target.write_bytes(bytes(data))
    r = rt(*v)
    assert r.returncode == 1
    assert json.loads(r.stdout)["reason"] == "ARTIFACT_DIGEST_MISMATCH"
