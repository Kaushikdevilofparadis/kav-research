"""Locate the repository root so commands work from any subdirectory."""

from __future__ import annotations

import os
from pathlib import Path


def repo_root(start: Path | None = None) -> Path:
    """Walk upwards until we find agents/registry.yaml. KAV_ROOT overrides."""
    if os.environ.get("KAV_ROOT"):
        return Path(os.environ["KAV_ROOT"]).resolve()
    here = (start or Path.cwd()).resolve()
    for candidate in [here, *here.parents]:
        if (candidate / "agents" / "registry.yaml").is_file():
            return candidate
    raise FileNotFoundError("Not inside a KAV Research repository (agents/registry.yaml not found).")
