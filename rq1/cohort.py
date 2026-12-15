"""Build the RQ1 repository cohort from SpecMine.

One row per repository: tool, metadata, first spec commit, and the directories that
hold its spec files (used to recognise spec activity in git history).

Usage: python -m rq1.cohort [--data DIR] [--min-stars N]
"""
from __future__ import annotations

import argparse
import json

import duckdb
import pandas as pd

from .common import FULL, OUT, SAMPLE, SDD_TOOLS


def build(data_dir, min_stars: int) -> tuple[pd.DataFrame, list[tuple[str, int]]]:
    con = duckdb.connect()
    p = lambda t: f"'{(data_dir / f'{t}.parquet').as_posix()}'"

    broad = con.sql(f"""
        WITH f AS (
            SELECT repo_name, spec_tool, file_path,
                   TRY_CAST(file_first_commit_at AS TIMESTAMPTZ) AS first_at,
                   repo_stars, repo_fork, repo_archived, repo_is_template,
                   repo_created_at, repo_size_kb, repo_default_branch, repo_pushed_at
            FROM {p('spec_files')}
        ),
        tool AS (   -- dominant tool per repo by number of spec files
            SELECT repo_name, first(spec_tool ORDER BY n DESC, spec_tool) AS tool,
                   count(*) AS n_tools
            FROM (SELECT repo_name, spec_tool, count(*) n FROM f GROUP BY ALL)
            GROUP BY repo_name
        )
        SELECT f.repo_name, any_value(t.tool) AS tool, any_value(t.n_tools) AS n_tools,
               max(repo_stars) AS stars, bool_or(repo_fork = 1) AS fork,
               bool_or(repo_archived = 1) AS archived, bool_or(repo_is_template = 1) AS template,
               any_value(repo_created_at) AS repo_created_at, max(repo_size_kb) AS size_kb,
               any_value(repo_default_branch) AS default_branch,
               any_value(repo_pushed_at) AS pushed_at,
               min(first_at) AS first_spec_at, count(*) AS n_spec_files,
               list(DISTINCT regexp_extract(file_path, '^(.*/)', 1)) AS spec_dirs
        FROM f JOIN tool t USING (repo_name)
        GROUP BY f.repo_name
    """).df()
    broad["source"] = "broad"

    kiro = pd.DataFrame()
    if (data_dir / "kiro_repos.parquet").exists():
        # The sample ships Kiro commit histories; the full release does not, so there the
        # first spec date comes from our own git mining (survival.py uses git dates only).
        if (data_dir / "kiro_file_commits.parquet").exists():
            first = f"""SELECT repo_name, min(TRY_CAST(authored_at AS TIMESTAMPTZ)) AS first_spec_at,
                               count(DISTINCT file_path) AS n_spec_files
                        FROM {p('kiro_file_commits')} GROUP BY 1"""
        else:
            first = f"""SELECT repo_name, NULL::TIMESTAMPTZ AS first_spec_at,
                               count(DISTINCT file_path) AS n_spec_files
                        FROM {p('kiro_files')} GROUP BY 1"""
        status = "r.fetch_status = 'ok'" if "fetch_status" in con.sql(
            f"DESCRIBE SELECT * FROM {p('kiro_repos')}").df().column_name.values else "true"
        kiro = con.sql(f"""
            SELECT r.repo_name, 'kiro' AS tool, 1 AS n_tools, r.repo_stars AS stars,
                   r.repo_fork = 1 AS fork, r.repo_archived = 1 AS archived,
                   r.repo_is_template = 1 AS template, r.repo_created_at,
                   r.repo_size_kb AS size_kb, r.repo_default_branch AS default_branch,
                   r.repo_pushed_at AS pushed_at, f.first_spec_at,
                   coalesce(f.n_spec_files, 0) AS n_spec_files,
                   ['.kiro/specs/'] AS spec_dirs, {status} AS still_on_github
            FROM {p('kiro_repos')} r LEFT JOIN ({first}) f USING (repo_name)
        """).df()
        kiro = kiro[~kiro.repo_name.isin(broad.repo_name)]  # broad census wins on overlap
        kiro["source"] = "kiro"
        kiro["first_from_git"] = kiro.first_spec_at.isna()

    repos = pd.concat([broad, kiro], ignore_index=True)
    repos["spec_dirs"] = repos.spec_dirs.apply(lambda d: sorted(x for x in d if x))
    for col in ("still_on_github", "first_from_git"):
        if col not in repos:
            repos[col] = pd.NA
    repos["still_on_github"] = repos.still_on_github.fillna(True).astype(bool)
    repos["first_from_git"] = repos.first_from_git.fillna(False).astype(bool)

    funnel = [("all repos", len(repos))]
    repos["tool_raw"] = repos.tool
    repos["tool"] = repos.tool_raw.map(SDD_TOOLS)
    for label, mask in [
        ("SDD workflow tool (drop path buckets)", repos.tool.notna()),
        ("Kiro repo still on GitHub at metadata fetch", repos.still_on_github),
        ("not a fork", ~repos.fork.fillna(False).astype(bool)),
        ("not archived", ~repos.archived.fillna(False).astype(bool)),
        ("not a template", ~repos.template.fillna(False).astype(bool)),
        ("has first spec date (or Kiro: taken from git)", repos.first_spec_at.notna() | repos.first_from_git),
        (f"stars >= {min_stars}", repos.stars.fillna(0) >= min_stars),
    ]:
        repos = repos[mask.reindex(repos.index)]
        funnel.append((label, len(repos)))
    return repos.reset_index(drop=True), funnel


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", help="SpecMine parquet dir (default: full release for --name full*, else the sample)")
    ap.add_argument("--min-stars", type=int, default=0)
    ap.add_argument("--name", default="sample")
    a = ap.parse_args()

    from pathlib import Path
    data = Path(a.data) if a.data else (FULL if a.name.startswith("full") else SAMPLE)
    repos, funnel = build(data, a.min_stars)
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"cohort_{a.name}.parquet"
    repos.to_parquet(out, index=False)
    (OUT / f"funnel_{a.name}.json").write_text(json.dumps(funnel, indent=2))

    for label, n in funnel:
        print(f"{n:>7,}  {label}")
    print(repos.tool.value_counts().to_string())
    print(f"-> {out}")


if __name__ == "__main__":
    main()
