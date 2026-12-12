"""Download the SpecMine v1 tables RQ2 needs from the Hugging Face Parquet mirror (~1.1 GB).

Usage: python -m rq2.fetch [--rev main]
"""
from __future__ import annotations

import argparse
import shutil
import urllib.request

from .common import FULL, TABLES

URL = "https://huggingface.co/datasets/ShyAgarwal/specmine/resolve/{rev}/data/{table}.parquet"


def main() -> None:
    ap = argparse.ArgumentParser()
    # revision used for every RQ2 number in the report (Hugging Face commit of 2026-08-25)
    ap.add_argument("--rev", default="ca682c69725fd476cd8a44bf39f1a4ba6969e67c",
                    help="dataset revision; 'main' for the latest")
    a = ap.parse_args()
    FULL.mkdir(parents=True, exist_ok=True)
    for t in TABLES:
        dst = FULL / f"{t}.parquet"
        if dst.exists():
            print(f"have {dst.name}")
            continue
        part = dst.with_suffix(".part")
        print(f"get  {t} ...", flush=True)
        with urllib.request.urlopen(URL.format(rev=a.rev, table=t), timeout=120) as r, open(part, "wb") as f:
            shutil.copyfileobj(r, f, length=1 << 20)
        part.rename(dst)


if __name__ == "__main__":
    main()
