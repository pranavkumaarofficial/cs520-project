"""Fetch repository metadata for the full Kiro census from the GitHub GraphQL API.

The full SpecMine release ships Kiro spec files (kiro_files.parquet) without the repo
table the sample has (kiro_repos.parquet). This rebuilds that table with the columns
cohort.py needs. Uses the `gh` CLI's login; about 260 queries of 50 repos each.

Caveat for the report: stars here are from the fetch date, not SpecMine's July 2026
census, so Kiro star counts run a few months later than the other tools'.

Usage: python -m rq1.kiro_meta [--data data/full]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pandas as pd

from .common import FULL

BATCH = 50
FIELDS = """nameWithOwner stargazerCount isFork isArchived isTemplate createdAt pushedAt
            diskUsage defaultBranchRef { name }"""


def query(names: list[str]) -> dict:
    parts = []
    for i, n in enumerate(names):
        owner, repo = n.split("/", 1)
        parts.append(f'r{i}: repository(owner: {json.dumps(owner)}, name: {json.dumps(repo)}) {{ {FIELDS} }}')
    q = "query { " + "\n".join(parts) + " rateLimit { remaining resetAt } }"
    for attempt in range(5):
        r = subprocess.run(["gh", "api", "graphql", "-f", f"query={q}"], capture_output=True,
                           encoding="utf-8", errors="replace")
        # Missing repos come back as errors alongside data; gh exits 1 but stdout has JSON.
        try:
            out = json.loads(r.stdout)
        except json.JSONDecodeError:
            time.sleep(10 * (attempt + 1))
            continue
        if out.get("data") is not None:
            return out["data"]
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"GraphQL failed for batch starting {names[0]}: {r.stderr[:300]}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(FULL))
    a = ap.parse_args()
    data = Path(a.data)
    out_path = data / "kiro_repos.parquet"
    names = duckdb.sql(f"SELECT DISTINCT repo_name FROM '{(data / 'kiro_files.parquet').as_posix()}' "
                       "ORDER BY 1").df().repo_name.tolist()
    have = pd.read_parquet(out_path) if out_path.exists() else pd.DataFrame(columns=["repo_name"])
    todo = [n for n in names if n not in set(have.repo_name)]
    print(f"{len(names)} Kiro repos, {len(todo)} to fetch", flush=True)

    rows = []
    fetched_at = datetime.now(timezone.utc).isoformat()
    for b in range(0, len(todo), BATCH):
        batch = todo[b:b + BATCH]
        d = query(batch)
        for i, n in enumerate(batch):
            r = d.get(f"r{i}")
            if r is None:
                rows.append({"repo_name": n, "fetch_status": "not_found", "fetched_at": fetched_at})
                continue
            rows.append({
                "repo_name": n, "repo_stars": r["stargazerCount"], "repo_fork": int(r["isFork"]),
                "repo_archived": int(r["isArchived"]), "repo_is_template": int(r["isTemplate"]),
                "repo_created_at": r["createdAt"], "repo_pushed_at": r["pushedAt"],
                "repo_size_kb": r["diskUsage"],
                "repo_default_branch": (r.get("defaultBranchRef") or {}).get("name"),
                "repo_name_now": r["nameWithOwner"], "fetch_status": "ok", "fetched_at": fetched_at,
            })
        if (b // BATCH) % 20 == 19 or b + BATCH >= len(todo):
            pd.concat([have, pd.DataFrame(rows)], ignore_index=True).to_parquet(out_path, index=False)
            print(f"{b + len(batch)}/{len(todo)}  rate limit left: {d['rateLimit']['remaining']}", flush=True)

    df = pd.read_parquet(out_path)
    print(df.fetch_status.value_counts().to_string())
    print(f"stars >= 10: {(df.repo_stars.fillna(0) >= 10).sum()}  -> {out_path}")


if __name__ == "__main__":
    main()
