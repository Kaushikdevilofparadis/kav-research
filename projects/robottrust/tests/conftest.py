"""Shared test helpers. Every key is generated fresh inside pytest's tmp_path;
no key material is ever written into the repository."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:  # lets plain `pytest` work too, not only PYTHONPATH=src
    sys.path.insert(0, str(SRC))

from robottrust import crypto  # noqa: E402
from robottrust.canonical import SIGNING_PREFIX, canonical_bytes  # noqa: E402
from robottrust.manifest import build_manifest, sign_manifest, signature_file_bytes  # noqa: E402
from robottrust.verify import verify_release  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
FIXTURE_SCRIPT = REPO / "experiments" / "fixtures" / "generate_fixture.py"
CREATED = "2026-12-01T00:00:00Z"


def trust_root_json(*keys, labels=None) -> str:
    entries = []
    for i, k in enumerate(keys):
        pub = k.public_key()
        entries.append({"key_id": crypto.key_id(pub),
                        "label": (labels or {}).get(i, f"test key {i}"),
                        "public_key": crypto.public_key_raw(pub).hex()})
    return json.dumps({"schema": "kav.robottrust.trustroot/1", "keys": entries}, indent=2) + "\n"


def raw_sign(key, manifest_bytes: bytes) -> bytes:
    """Sign arbitrary bytes WITHOUT the signer's safety checks.

    Tests use this to model a trusted publisher who signed a bad manifest, so we
    can reach verifier steps V6-V15, which sit behind the signature check.
    """
    sig = crypto.sign(key, SIGNING_PREFIX + manifest_bytes)
    return signature_file_bytes(crypto.key_id(key.public_key()), sig)


class Release:
    """A signed release laid out in tmp_path, ready to verify and to tamper with."""

    def __init__(self, tmp: Path, files: dict[str, bytes] | None = None, *,
                 release_id="example-nav-stack", release_seq=3, release_version="0.3.0",
                 root: Path | None = None):
        self.tmp = tmp
        self.key = crypto.generate_private_key()
        self.kid = crypto.key_id(self.key.public_key())
        self.root = root or tmp / "root"
        if root is None:
            self.root.mkdir()
            for rel, data in (files or {"config/params.yaml": b"rate: 10\n",
                                        "share/nav/.keep": b""}).items():
                p = self.root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)
        self.trust_root = tmp / "trust-root.json"
        self.trust_root.write_text(trust_root_json(self.key))
        self.manifest = tmp / "robottrust-manifest.json"
        self.sig = tmp / "robottrust-manifest.json.sig"
        self.manifest_bytes = build_manifest(
            self.root, release_id=release_id, release_seq=release_seq,
            release_version=release_version, publisher_key_id=self.kid, created=CREATED)
        self.write(self.manifest_bytes, sign_manifest(self.manifest_bytes, self.key))

    def value(self) -> dict:
        return json.loads(self.manifest_bytes)

    def write(self, manifest_bytes: bytes, sig_bytes: bytes) -> None:
        self.manifest.write_bytes(manifest_bytes)
        self.sig.write_bytes(sig_bytes)

    def resign(self, value_or_bytes, key=None) -> bytes:
        """Write a new manifest (dict -> canonical, or raw bytes) signed by `key`."""
        data = value_or_bytes if isinstance(value_or_bytes, bytes) else canonical_bytes(value_or_bytes)
        self.write(data, raw_sign(key or self.key, data))
        return data

    def verify(self, **opts):
        return verify_release(self.trust_root, self.manifest, self.sig, self.root, **opts)


@pytest.fixture
def release(tmp_path):
    return Release(tmp_path)


@pytest.fixture
def fixture_tree(tmp_path):
    """The deterministic simulated ROS 2 release from experiments/fixtures/."""
    import importlib.util
    if not FIXTURE_SCRIPT.exists():
        pytest.skip("experiments/fixtures/generate_fixture.py not present")
    spec = importlib.util.spec_from_file_location("kav_fixture_gen", FIXTURE_SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    def make(name="fixture", seed=mod.DEFAULT_SEED) -> Path:
        target = tmp_path / name
        mod.write_fixture(target, seed)
        return target
    return make
