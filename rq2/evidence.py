"""Gather git evidence for the "checked but missing" validation cases.

Blobless, no-checkout clones (out/clones_rq2/, gitignored) give the tree at the anchor
commit and the history of each named path, without GitHub API limits. For every case:
  ev_anchor_tree  exact | suffix:<p> | same_name:<p;...> | absent | no_clone | no_anchor
  ev_added_at     first commit that added the exact path (any branch reachable from HEAD)
  ev_added_after  yes if that commit is later than the anchor commit
  ev_removed_before  last commit before the anchor that deleted the path, if any
  ev_head         exact | suffix:<p> | same_name:<p> | absent  (at default-branch HEAD)

Usage: python -m rq2.evidence --name full
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import PurePosixPath

import pandas as pd

from .common import OUT

CLONES = OUT / "clones_rq2"


def git(repo_dir, *args) -> str:
    # never fetch missing blobs: everything here needs trees and commits only
    r = subprocess.run(["git", "-C", str(repo_dir), "-c", "fetch.negotiationAlgorithm=noop", *args],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "GIT_NO_LAZY_FETCH": "1"}, timeout=300)
    return r.stdout if r.returncode == 0 else ""


def clone(repo: str):
    d = CLONES / repo.replace("/", "__")
    if d.exists() and not (d / "objects" / "pack").exists():
        shutil.rmtree(d, ignore_errors=True)          # half-finished clone
    if not (d / "HEAD").exists():
        subprocess.run(["git", "clone", "--bare", "--filter=blob:none", "--quiet",
                        f"https://github.com/{repo}.git", str(d)], capture_output=True)
    return d if (d / "HEAD").exists() else None


def where(paths: list[str], code_path: str) -> str:
    if code_path in paths:
        return "exact"
    suf = [p for p in paths if p.endswith("/" + code_path)]
    if suf:
        return "suffix:" + suf[0]
    base = PurePosixPath(code_path).name
    same = [p for p in paths if PurePosixPath(p).name == base]
    return ("same_name:" + ";".join(same[:3])) if same else "absent"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="full")
    a = ap.parse_args()
    CLONES.mkdir(parents=True, exist_ok=True)
    path = OUT / f"rq2_validation_{a.name}.csv"
    v = pd.read_csv(path, dtype=str, keep_default_na=False)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(8) as ex:   # clone in parallel first
        list(ex.map(clone, sorted(set(v.repo_name))))
    trees: dict = {}
    for i, r in v.iterrows():
        d = clone(r.repo_name)
        if d is None:
            v.loc[i, "ev_anchor_tree"] = "no_clone"
            continue
        for ref in (r.anchor_sha, "HEAD"):
            if (d, ref) not in trees:
                trees[(d, ref)] = git(d, "ls-tree", "-r", "--name-only", ref).splitlines()
        at = trees[(d, r.anchor_sha)]
        v.loc[i, "ev_anchor_tree"] = where(at, r.code_path) if at else "no_anchor"
        v.loc[i, "ev_head"] = where(trees[(d, "HEAD")], r.code_path)
        anchor_t = git(d, "show", "-s", "--format=%cI", r.anchor_sha).strip()
        v.loc[i, "ev_anchor_date"] = anchor_t
        added = git(d, "log", "--all", "--no-renames", "--diff-filter=A", "--format=%H %cI", "--", r.code_path).split()
        if added:
            sha, t = added[-2], added[-1]          # oldest add
            v.loc[i, "ev_added_at"] = t
            v.loc[i, "ev_added_after"] = "yes" if anchor_t and t > anchor_t else "no"
        rem = git(d, "log", r.anchor_sha, "--no-renames", "--diff-filter=D", "-1", "--format=%cI", "--", r.code_path).strip()
        v.loc[i, "ev_removed_before"] = rem
        print(r.case_id, v.loc[i, "ev_anchor_tree"][:60], v.loc[i].get("ev_added_after", ""), flush=True)
    v.to_csv(path, index=False)


if __name__ == "__main__":
    main()
