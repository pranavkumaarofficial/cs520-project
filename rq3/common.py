"""Shared paths and constants for RQ3."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
FULL = DATA / "specmine-full"        # three SpecMine v1.0 files from Zenodo (python -m rq3.download)
SAMPLE = DATA / "specmine-official"  # 500-repo challenge sample (git clone)
OUT = ROOT / "out"
FIG = OUT / "figures"
MAIN_STARS = 10
STAR_LEVELS = (0, 1, 10, 100)
SEED = 520
BOOT = 2000


def data_dir(name: str, override: str | None = None) -> Path:
    if override:
        return Path(override)
    return SAMPLE if name == "sample" else FULL
