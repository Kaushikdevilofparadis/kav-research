"""Agent 13 probes of RobotTrust at HEAD (v0.1.1), default options unless stated."""
import importlib.util, json, os, shutil, sys, tempfile
from pathlib import Path
REPO = Path(sys.argv[1])
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import robottrust
from robottrust import crypto
from robottrust.manifest import build_manifest, sign_manifest
from robottrust.verify import verify_release, load_trust_root, Reject
spec = importlib.util.spec_from_file_location("fx", REPO/"experiments/fixtures/generate_fixture.py")
fx = importlib.util.module_from_spec(spec); spec.loader.exec_module(fx)
print("robottrust", robottrust.__version__)
def tr(keys):
    return json.dumps({"schema":"kav.robottrust.trustroot/1","keys":[{"key_id":crypto.key_id(bytes.fromhex(h)),"label":l,"public_key":h} for l,h in keys]})
def pubhex(k): return crypto.public_key_raw(k.public_key()).hex()
def release(base, key, trust):
    root = base/"artifacts"; fx.write_fixture(root, fx.DEFAULT_SEED)
    m = build_manifest(root, release_id="probe", release_seq=3, release_version="3.0.0",
                       publisher_key_id=crypto.key_id(key.public_key()), created="2026-12-02T00:00:00Z")
    (base/"m.json").write_bytes(m); (base/"m.sig").write_bytes(sign_manifest(m, key))
    (base/"tr.json").write_text(tr(trust)); return root
def v(base, **o):
    r = verify_release(base/"tr.json", base/"m.json", base/"m.sig", base/"artifacts", **o)
    return "ACCEPT" if r.ok else "REJECT:"+r.reason
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    # P1: RFC 8032 section 7.2 (Ed25519ctx) published key pairs, used as plain Ed25519 trust anchors
    for label, sk in [("7.2 foo/bar/foo2","0305334e381af78f141cb666f6199f57bc3495335a256a95bd2a55bf546663f6"),
                      ("7.2 foo3","ab9c2853ce297ddab85c993b3ae14bcad39b2c682beabc27d6d4eb20711d6560")]:
        k = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(sk)); b = t/("p1"+label[-4:]); b.mkdir()
        release(b, k, [("rfc", pubhex(k))])
        try: load_trust_root(b/"tr.json"); lt = "loads"
        except Reject as e: lt = "REJECT"
        (b/"artifacts"/"evil_node").write_bytes(b"#!/bin/sh\n")   # attacker content, then re-sign with the PUBLISHED secret
        m = build_manifest(b/"artifacts", release_id="probe", release_seq=99, release_version="9.9.9",
                           publisher_key_id=crypto.key_id(k.public_key()), created="2026-12-02T00:00:00Z")
        (b/"m.json").write_bytes(m); (b/"m.sig").write_bytes(sign_manifest(m, k))
        print(f"P1 RFC 8032 {label} key {pubhex(k)[:16]}: trust root {lt}; attacker-signed release ->", v(b))
    # P2..P8 with an honest throwaway key
    k = Ed25519PrivateKey.generate(); base = t/"cur"; base.mkdir(); release(base, k, [("pub", pubhex(k))])
    print("P0 authentic:", v(base))
    def case(name, mutate, **o):
        b = t/name; shutil.copytree(base, b, symlinks=True); mutate(b/"artifacts"); print(name, v(b, **o))
    listed = sorted(p.relative_to(base/"artifacts") for p in (base/"artifacts").rglob("*") if p.is_file())
    first_dir = next(p.parent for p in listed if str(p.parent) != ".")
    case("P2 empty unlisted directory at root", lambda r: (r/"evil_dir").mkdir())
    case("P3 empty unlisted directory nested", lambda r: (r/first_dir/"evil_dir").mkdir())
    case(f"P4 unlisted file inside existing listed dir {first_dir}", lambda r: (r/first_dir/"evil_node").write_bytes(b"x"))
    case("P5 unlisted hidden file", lambda r: (r/".evil").write_bytes(b"x"))
    case("P6 unlisted symlink", lambda r: os.symlink("/etc/passwd", r/"evil_link"))
    case("P7 listed file modified (default opts)", lambda r: (r/listed[0]).write_bytes((r/listed[0]).read_bytes()+b"x"))
    case("P8 listed file removed (default opts)", lambda r: (r/listed[-1]).unlink())
    case("P9 unlisted zero-byte file", lambda r: (r/"zero").write_bytes(b""))
    case("P10 mode change only on listed file", lambda r: os.chmod(r/listed[0], 0o4755))
