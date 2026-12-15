"""Shared paths for RQ2."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SAMPLE = DATA / "specmine-official" / "data"     # 500-repo challenge sample (git clone)
FULL = DATA / "specmine-hf" / "data"             # full v1 Parquet mirror (python -m rq2.fetch)
OUT = ROOT / "out"
FIG = OUT / "figures"

TABLES = ("openspec_code_refs", "openspec_artifact_files", "spec_files", "repo_trees")
STAR_LEVELS = (1, 10, 100)
MAIN_STARS = 10


def data_dir(name: str, override: str | None = None) -> Path:
    if override:
        return Path(override)
    return SAMPLE if name == "sample" else FULL


def location(path: str) -> str:
    """Lifecycle location of a tasks.md: archived change, active change, or elsewhere."""
    if re.search(r"(^|/)changes/archive/", path):
        return "archived"
    if re.search(r"(^|/)changes/", path):
        return "active"
    return "other"
