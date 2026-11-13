"""Check the git-based spec detector against SpecMine, and draw the manual spot-check sample.

1. Agreement: before SpecMine's cutoff, every commit SpecMine lists as touching a spec
   file should be flagged as a spec commit by our path patterns (recall). Our detector
   also counts sibling files (plan.md, tasks.md, design.md), so it flags more commits
   than SpecMine; we report that overlap as well.
2. Spot check: a stratified sample of repos for manual labelling.

Usage: python -m rq1.validate --name sample [--gap 90]
"""
from __future__ import annotations

import argparse

import duckdb
import pandas as pd

from .common import OUT, SAMPLE, SPECMINE_CUTOFF
from .mine_git import COMMITS, slug


def agreement(name: str, data_dir) -> pd.DataFrame:
    status = pd.read_csv(OUT / f"mine_status_{name}.csv").query("status == 'ok'")
    p = lambda t: (data_dir / f"{t}.parquet").as_posix()
    q = f"SELECT repo_name, commit_sha AS sha FROM '{p('spec_file_commits')}'"
    if (data_dir / "kiro_file_commits.parquet").exists():   # sample only
        q += f" UNION SELECT repo_name, commit_sha FROM '{p('kiro_file_commits')}'"
    sm = duckdb.sql(q).df()
    sm = sm[sm.repo_name.isin(status.repo_name)]
    cut = pd.Timestamp(SPECMINE_CUTOFF, tz="UTC")
    rows = []
    for repo in status.repo_name:
        c = pd.read_parquet(COMMITS / f"{slug(repo)}.parquet")
        pre = c[c.authored_at <= cut]
        ours = set(pre.loc[pre.n_spec > 0, "sha"])
        theirs = set(sm.loc[sm.repo_name == repo, "sha"])
        on_branch = theirs & set(pre.sha)       # SpecMine may include other branches
        rows.append({"repo_name": repo, "specmine": len(theirs), "specmine_on_branch": len(on_branch),
                     "ours": len(ours), "both": len(ours & on_branch)})
    df = pd.DataFrame(rows)
    tot = df.sum(numeric_only=True)
    print(f"SpecMine spec commits found on default branch: {tot.specmine_on_branch:,} of {tot.specmine:,}")
    print(f"recall of our detector on those: {tot.both / max(tot.specmine_on_branch, 1):.3f}")
    print(f"share of our spec commits SpecMine also lists: {tot.both / max(tot.ours, 1):.3f}")
    low = df[(df.specmine_on_branch >= 5) & (df.both / df.specmine_on_branch.clip(lower=1) < 0.8)]
    print(f"repos with recall < 0.8 (>=5 commits): {len(low)}")
    return df


def spot_sample(name: str, gap: int, per: int = 10, seed: int = 520) -> pd.DataFrame:
    o = pd.read_parquet(OUT / f"outcomes_{name}_G{gap}.parquet").query("status == 'ok'")
    strata = {"dropout": o[(o.event == 1) & ~o.relapse], "dropout_relapsed": o[(o.event == 1) & o.relapse],
              "dormant": o[o.event == 2], "censored": o[o.event == 0]}
    parts = [d.sample(min(per, len(d)), random_state=seed).assign(stratum=s) for s, d in strata.items()]
    s = pd.concat(parts)
    s["url"] = "https://github.com/" + s.repo_name + "/commits"
    s["last_spec_before_gap"] = pd.to_datetime(s.t0) + pd.to_timedelta(s["days"], unit="D")
    cols = ["stratum", "repo_name", "url", "tool", "t0", "last_spec_before_gap", "dev_in_window",
            "relapse", "removed"]
    s = s[cols].assign(label="", notes="")
    # label: true_dropout | feature_complete | moved_or_switched | bot_or_noise | still_spec_driving | other
    path = OUT / f"spotcheck_{name}_G{gap}.csv"
    s.to_csv(path, index=False)
    print(f"spot-check sample: {len(s)} repos -> {path}")
    return s


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="sample")
    ap.add_argument("--data", default=str(SAMPLE))
    ap.add_argument("--gap", type=int, default=90)
    a = ap.parse_args()
    from pathlib import Path
    agreement(a.name, Path(a.data)).to_csv(OUT / f"agreement_{a.name}.csv", index=False)
    spot_sample(a.name, a.gap)


if __name__ == "__main__":
    main()
