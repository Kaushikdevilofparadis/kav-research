"""Fail if secrets are tracked. Cheap guard; GitHub secret scanning is the real one."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = [
    re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----"),
    re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
]


def tracked_files():
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True)
        return [ROOT / p for p in out.stdout.splitlines()]
    except (OSError, subprocess.CalledProcessError):
        return [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]


def test_no_secrets_in_tracked_files():
    offenders = []
    for path in tracked_files():
        if path.name == "test_repo_hygiene.py" or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if any(p.search(text) for p in PATTERNS):
            offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []


def test_env_file_not_tracked():
    names = {p.name for p in tracked_files()}
    assert ".env" not in names
