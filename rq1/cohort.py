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

from .common import OUT, SAMPLE, SDD_TOOLS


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
        kiro = con.sql(f"""
            SELECT r.repo_name, 'kiro' AS tool, 1 AS n_tools, r.repo_stars AS stars,
                   r.repo_fork = 1 AS fork, r.repo_archived = 1 AS archived,
                   r.repo_is_template = 1 AS template, r.repo_created_at,
                   r.repo_size_kb AS size_kb, r.repo_default_branch AS default_branch,
                   r.repo_pushed_at AS pushed_at,
                   min(TRY_CAST(c.authored_at AS TIMESTAMPTZ)) AS first_spec_at,
                   count(DISTINCT c.file_path) AS n_spec_files,
                   ['.kiro/specs/'] AS spec_dirs
            FROM {p('kiro_repos')} r LEFT JOIN {p('kiro_file_commits')} c USING (repo_name)
            GROUP BY ALL
        """).df()
        kiro = kiro[~kiro.repo_name.isin(broad.repo_name)]  # broad census wins on overlap
        kiro["source"] = "kiro"

    repos = pd.concat([broad, kiro], ignore_index=True)
    repos["spec_dirs"] = repos.spec_dirs.apply(lambda d: sorted(x for x in d if x))

    funnel = [("all repos", len(repos))]
    repos["tool_raw"] = repos.tool
    repos["tool"] = repos.tool_raw.map(SDD_TOOLS)
    for label, mask in [
        ("SDD workflow tool (drop path buckets)", repos.tool.notna()),
        ("not a fork", ~repos.fork.fillna(False).astype(bool)),
        ("not archived", ~repos.archived.fillna(False).astype(bool)),
        ("not a template", ~repos.template.fillna(False).astype(bool)),
        ("has first spec date", repos.first_spec_at.notna()),
        (f"stars >= {min_stars}", repos.stars.fillna(0) >= min_stars),
    ]:
        repos = repos[mask.reindex(repos.index)]
        funnel.append((label, len(repos)))
    return repos.reset_index(drop=True), funnel


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(SAMPLE))
    ap.add_argument("--min-stars", type=int, default=0)
    ap.add_argument("--name", default="sample")
    a = ap.parse_args()

    from pathlib import Path
    repos, funnel = build(Path(a.data), a.min_stars)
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
