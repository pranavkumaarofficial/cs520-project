"""Mine commit activity for each cohort repo from a blobless bare clone.

A blobless clone downloads commits and trees but no file contents, so `git log
--name-status` runs locally with no API rate limits. Spec commits and development
commits come from the same source over the same window, which keeps follow-up
symmetric past SpecMine's July 2026 cutoff.

Output: out/commits/<owner>__<repo>.parquet (one row per non-merge commit on the
default branch) and out/mine_status_<name>.csv. Resumable: finished repos are skipped.

Usage: python -m rq1.mine_git --name sample [--workers 6] [--limit N] [--keep-clones]
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

import pandas as pd

from .common import CLONES, OUT, is_bot, is_code, is_spec

COMMITS = OUT / "commits"
MAX_SIZE_KB = 1_500_000      # skip repos over ~1.5 GB on GitHub
CLONE_TIMEOUT = 900
ENV = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "echo"}
SEP_REC, SEP_FLD = "\x1e", "\x1f"


def slug(repo: str) -> str:
    return repo.replace("/", "__")


def run(cmd: list[str], timeout: int) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, env=ENV, timeout=timeout,
                          encoding="utf-8", errors="replace")


def clone(repo: str) -> tuple[bool, str]:
    dest = CLONES / slug(repo)
    if (dest / "HEAD").exists():
        r = run(["git", "-C", str(dest), "fetch", "--filter=blob:none", "origin",
                 "+HEAD:HEAD"], CLONE_TIMEOUT)
        return True, "reused"
    r = run(["git", "clone", "--bare", "--filter=blob:none", "--single-branch", "--no-tags",
             f"https://github.com/{repo}.git", str(dest)], CLONE_TIMEOUT)
    if r.returncode != 0:
        shutil.rmtree(dest, ignore_errors=True)
        err = r.stderr.strip().splitlines()
        return False, (err[-1] if err else "clone failed")[:200]
    return True, "cloned"


def parse_log(repo: str, text: str, spec_dirs: tuple[str, ...]) -> pd.DataFrame:
    rows = []
    for rec in text.split(SEP_REC):
        if not rec.strip():
            continue
        head, _, body = rec.partition("\n")
        sha, at, name, email = head.split(SEP_FLD)
        n_files = n_spec = n_code = n_spec_del = 0
        for line in body.splitlines():
            if "\t" not in line:
                continue
            status, path = line.split("\t", 1)
            n_files += 1
            if is_spec(path, spec_dirs):
                n_spec += 1
                n_spec_del += status.startswith("D")
            elif is_code(path, spec_dirs):
                n_code += 1
        rows.append((repo, sha, at, name, email, is_bot(name, email),
                     n_files, n_spec, n_code, n_spec_del))
    df = pd.DataFrame(rows, columns=["repo_name", "sha", "authored_at", "author_name",
                                     "author_email", "is_bot", "n_files", "n_spec",
                                     "n_code", "n_spec_deleted"])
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
                 f"--format={SEP_REC}%H{SEP_FLD}%aI{SEP_FLD}%an{SEP_FLD}%ae"], 1800)
        if r.returncode != 0:
            return {**status, "status": "log_error", "detail": r.stderr.strip()[:200]}
        df = parse_log(repo, r.stdout, spec_dirs)
        df.to_parquet(COMMITS / f"{slug(repo)}.parquet", index=False)
        return {**status, "status": "ok", "detail": msg, "n_commits": len(df),
                "n_spec_commits": int((df.n_spec > 0).sum()), "secs": round(time.time() - t0, 1)}
    except subprocess.TimeoutExpired:
        return {**status, "status": "timeout"}
    finally:
        if not keep:
            shutil.rmtree(CLONES / slug(repo), ignore_errors=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="sample")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--keep-clones", action="store_true")
    a = ap.parse_args()

    COMMITS.mkdir(parents=True, exist_ok=True)
    CLONES.mkdir(parents=True, exist_ok=True)
    cohort = pd.read_parquet(OUT / f"cohort_{a.name}.parquet")
    status_path = OUT / f"mine_status_{a.name}.csv"
    done = set(pd.read_csv(status_path).query("status == 'ok'").repo_name) \
        if status_path.exists() else set()

    # Reuse repos already mined by another run (e.g. the sample) instead of re-cloning.
    reuse = []
    for other in OUT.glob("mine_status_*.csv"):
        if other == status_path:
            continue
        o = pd.read_csv(other).query("status == 'ok'")
        o = o[o.repo_name.isin(cohort.repo_name) & ~o.repo_name.isin(done)]
        o = o[[(COMMITS / f"{slug(r)}.parquet").exists() for r in o.repo_name]]
        reuse.append(o)
        done |= set(o.repo_name)
    reused = pd.concat(reuse) if reuse else pd.DataFrame()
    if len(reused):
        prev = pd.read_csv(status_path) if status_path.exists() else pd.DataFrame()
        pd.concat([prev, reused]).drop_duplicates("repo_name", keep="last").to_csv(status_path, index=False)
        print(f"reused {len(reused)} repos mined by other runs")

    todo = cohort[~cohort.repo_name.isin(done)]
    skipped = todo[todo.size_kb.fillna(0) > MAX_SIZE_KB]
    todo = todo[todo.size_kb.fillna(0) <= MAX_SIZE_KB]
    if a.limit:
        todo = todo.head(a.limit)
    print(f"{len(done)} done, {len(todo)} to mine, {len(skipped)} skipped as too large")

    def save(results: list[dict]) -> pd.DataFrame:
        new = pd.DataFrame(results)
        if status_path.exists():
            old = pd.read_csv(status_path)
            new = pd.concat([old[~old.repo_name.isin(new.repo_name)], new])
        new.to_csv(status_path, index=False)
        return new

    results = [{"repo_name": r, "status": "too_large"} for r in skipped.repo_name]
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(mine, r.repo_name, tuple(r.spec_dirs), a.keep_clones): r.repo_name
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
