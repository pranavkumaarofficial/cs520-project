"""Mine commit activity for each cohort repo from a blobless bare clone.

A blobless clone downloads commits and trees but no file contents, so `git log
--name-status` runs locally with no API rate limits. Spec commits and development
commits come from the same source over the same window, which keeps follow-up
symmetric past SpecMine's July 2026 cutoff.

Each commit is classified under both spec detectors (broad, strict; see common.py),
and keeps up to MAX_PATHS of its matched spec paths with the rule that matched them,
for the precision check.

Output: out/commits/<owner>__<repo>.parquet (one row per non-merge commit on the
default branch) and out/mine_status_<name>.csv. Resumable: repos already mined in the
current format, by this run or any other, are skipped.

Usage: python -m rq1.mine_git --name full [--workers 8] [--limit N] [--keep-clones]
"""
from __future__ import annotations

import argparse
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from .common import (CLONES, COMMITS, OUT, STRICT_RULES, clean_spec_dirs, is_bot, rmtree,
                     spec_rule, DOC_RE)

FORMAT_VERSION = 2           # bump when the per-commit columns change
MAX_SIZE_KB = 1_500_000      # skip repos over ~1.5 GB on GitHub
MAX_PATHS = 10
CLONE_TIMEOUT = 900
LOG_TIMEOUT = 1800
ENV = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "echo"}
SEP_REC, SEP_FLD = "\x1e", "\x1f"


def slug(repo: str) -> str:
    return repo.replace("/", "__")


def commits_path(repo: str):
    return COMMITS / f"{slug(repo)}.parquet"


def file_mined_at(repo: str) -> str | None:
    """When a repo's commit file was mined, or None if it must be mined again.

    The date lives in the file, not only in the status CSVs: several runs share one
    commit file, and a status row from an older run would end its follow-up too early."""
    try:
        meta = pq.read_schema(commits_path(repo)).metadata or {}
    except (OSError, pa.ArrowInvalid):     # missing or half-written
        return None
    if meta.get(b"rq1_format") != str(FORMAT_VERSION).encode():
        return None
    at = meta.get(b"rq1_mined_at")
    return at.decode() if at else None


def run(cmd: list[str], timeout: int) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, env=ENV, timeout=timeout,
                          encoding="utf-8", errors="replace")


def clone(repo: str) -> tuple[bool, str]:
    dest = CLONES / slug(repo)
    if (dest / "HEAD").exists():
        r = run(["git", "-C", str(dest), "fetch", "--filter=blob:none", "origin",
                 "+HEAD:HEAD"], CLONE_TIMEOUT)
        if r.returncode == 0:
            return True, "reused"
    rmtree(dest)    # stale or half-deleted clone
    r = run(["git", "clone", "--bare", "--filter=blob:none", "--single-branch", "--no-tags",
             f"https://github.com/{repo}.git", str(dest)], CLONE_TIMEOUT)
    if r.returncode != 0:
        rmtree(dest)
        err = r.stderr.strip().splitlines()
        return False, (err[-1] if err else "clone failed")[:200]
    return True, "cloned"


COLUMNS = ["repo_name", "sha", "authored_at", "author_name", "author_email", "subject",
           "is_bot", "n_files", "n_code", "n_spec", "n_spec_deleted", "n_spec_strict",
           "n_spec_deleted_strict", "spec_paths", "spec_rules"]


def parse_log(repo: str, text: str, spec_dirs: tuple[str, ...]) -> pd.DataFrame:
    rows = []
    rule_cache: dict[str, str | None] = {}
    for rec in text.split(SEP_REC):
        if not rec.strip():
            continue
        head, _, body = rec.partition("\n")
        sha, at, name, email, subject = head.split(SEP_FLD, 4)
        n_files = n_code = n_spec = n_del = n_strict = n_del_strict = 0
        paths, rules = [], []
        for line in body.splitlines():
            if "\t" not in line:
                continue
            status, path = line.split("\t", 1)
            n_files += 1
            if path not in rule_cache:
                rule_cache[path] = spec_rule(path, spec_dirs)
            rule = rule_cache[path]
            if rule is None:
                n_code += not DOC_RE.search(path)
                continue
            deleted = status.startswith("D")
            n_spec += 1
            n_del += deleted
            if rule in STRICT_RULES:
                n_strict += 1
                n_del_strict += deleted
            if len(paths) < MAX_PATHS:
                paths.append(path)
                rules.append(rule)
        rows.append((repo, sha, at, name, email, subject, is_bot(name, email), n_files,
                     n_code, n_spec, n_del, n_strict, n_del_strict, paths, rules))
    df = pd.DataFrame(rows, columns=COLUMNS)
    df["authored_at"] = pd.to_datetime(df.authored_at, utc=True, errors="coerce")
    return df


def mine(repo: str, spec_dirs: tuple[str, ...], keep: bool) -> dict:
    t0 = time.time()
    status = {"repo_name": repo, "mined_at": datetime.now(timezone.utc).isoformat()}
    try:
        ok, msg = clone(repo)
        if not ok:
            return {**status, "status": "clone_error", "detail": msg}
        r = run(["git", "-C", str(CLONES / slug(repo)), "log", "HEAD", "--no-merges",
                 "--no-renames", "--name-status",
                 f"--format={SEP_REC}%H{SEP_FLD}%aI{SEP_FLD}%an{SEP_FLD}%ae{SEP_FLD}%s"],
                LOG_TIMEOUT)
        if r.returncode != 0:
            return {**status, "status": "log_error", "detail": r.stderr.strip()[:200]}
        df = parse_log(repo, r.stdout, spec_dirs)
        table = pa.Table.from_pandas(df, preserve_index=False)
        table = table.replace_schema_metadata({**(table.schema.metadata or {}),
                                               b"rq1_format": str(FORMAT_VERSION).encode(),
                                               b"rq1_mined_at": status["mined_at"].encode()})
        tmp = commits_path(repo).with_suffix(".tmp")   # an interrupted run leaves no bad file
        pq.write_table(table, tmp)
        tmp.replace(commits_path(repo))
        return {**status, "status": "ok", "detail": msg, "n_commits": len(df),
                "n_spec_commits": int((df.n_spec > 0).sum()), "secs": round(time.time() - t0, 1)}
    except subprocess.TimeoutExpired:
        return {**status, "status": "timeout"}
    finally:
        if not keep:
            rmtree(CLONES / slug(repo))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="sample")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--keep-clones", action="store_true")
    ap.add_argument("--retry-errors", action="store_true",
                    help="retry repos whose last attempt failed (clone_error, timeout)")
    a = ap.parse_args()

    COMMITS.mkdir(parents=True, exist_ok=True)
    CLONES.mkdir(parents=True, exist_ok=True)
    cohort = pd.read_parquet(OUT / f"cohort_{a.name}.parquet")
    status_path = OUT / f"mine_status_{a.name}.csv"
    prev = pd.read_csv(status_path) if status_path.exists() else pd.DataFrame(columns=["repo_name", "status"])

    # Reuse any repo mined in the current format by any run (status rows carry mined_at).
    others = [pd.read_csv(p) for p in OUT.glob("mine_status_*.csv")]
    known = pd.concat(others).query("status == 'ok'").drop_duplicates("repo_name", keep="last") \
        if others else pd.DataFrame(columns=["repo_name"])
    reuse = known[known.repo_name.isin(cohort.repo_name)]
    reuse = reuse.assign(mined_at=[file_mined_at(r) for r in reuse.repo_name])
    reuse = reuse[reuse.mined_at.notna()]
    done = set(reuse.repo_name)
    if not a.retry_errors:   # failed repos stay failed unless asked
        done |= set(prev.loc[prev.status.isin(["clone_error", "too_large"]), "repo_name"])
    keep_prev = prev[prev.repo_name.isin(done) & ~prev.repo_name.isin(reuse.repo_name)]
    base = pd.concat([keep_prev, reuse], ignore_index=True)
    base.to_csv(status_path, index=False)

    todo = cohort[~cohort.repo_name.isin(done)]
    skipped = todo[todo.size_kb.fillna(0) > MAX_SIZE_KB]
    todo = todo[todo.size_kb.fillna(0) <= MAX_SIZE_KB]
    if a.limit:
        todo = todo.head(a.limit)
    print(f"{len(done)} done, {len(todo)} to mine, {len(skipped)} skipped as too large", flush=True)

    def save(results: list[dict]) -> pd.DataFrame:
        new = pd.DataFrame(results)
        old = pd.read_csv(status_path)
        new = pd.concat([old[~old.repo_name.isin(new.repo_name)], new], ignore_index=True)
        new.to_csv(status_path, index=False)
        return new

    results = [{"repo_name": r, "status": "too_large"} for r in skipped.repo_name]
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(mine, r.repo_name, clean_spec_dirs(r.spec_dirs), a.keep_clones): r.repo_name
                for r in todo.itertuples()}
        for i, f in enumerate(as_completed(futs), 1):
            res = f.result()
            results.append(res)
            print(f"[{i}/{len(todo)}] {res['status']:<11} {res['repo_name']}"
                  f"  {res.get('n_commits', '')}", flush=True)
            if i % 20 == 0:
                save(results)   # checkpoint so a crash loses at most 20 repos

    print(save(results).status.value_counts().to_string())


if __name__ == "__main__":
    main()
