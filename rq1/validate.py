"""Validate the RQ1 spec detector and outcomes.

1. Recall: before SpecMine's cutoff, every commit SpecMine lists as touching a spec file
   (on the default branch) should be a spec commit for our detector. Reported for both
   detectors.
2. Precision: our detector also counts sibling files (plan.md, tasks.md, design.md) and
   generic specs/ markdown, so it flags more commits than SpecMine. We break those extra
   commits down by the path rule that matched, and draw a sample for manual labelling
   (out/precision_<name>.csv, column `is_spec_activity`: y / n).
3. Spot check: a stratified sample of repos by outcome, with an evidence pack per repo
   (out/spotcheck_<name>_G<gap>.md) for manual labelling in the CSV.
4. Scoring (--score): once labels are filled in, precision of the detector, label
   distribution per stratum, and Cohen's kappa against a second rater (column label_r2).

Usage: python -m rq1.validate --name full [--gap 90]
       python -m rq1.validate --name full --score
"""
from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from .common import FULL, OUT, SAMPLE, SPECMINE_CUTOFF
from .mine_git import commits_path

SPOT_LABELS = ("true_dropout", "feature_complete", "moved_or_switched", "bot_or_noise",
               "still_spec_driving", "other")


def default_data(name: str) -> Path:
    return FULL if name.startswith("full") else SAMPLE


def ok_repos(name: str) -> pd.Series:
    return pd.read_csv(OUT / f"mine_status_{name}.csv").query("status == 'ok'").repo_name


def specmine_commits(data_dir: Path, repos: pd.Series) -> pd.DataFrame:
    p = lambda t: (data_dir / f"{t}.parquet").as_posix()
    q = f"SELECT DISTINCT repo_name, commit_sha AS sha FROM '{p('spec_file_commits')}'"
    if (data_dir / "kiro_file_commits.parquet").exists():   # sample only
        q += f" UNION SELECT repo_name, commit_sha FROM '{p('kiro_file_commits')}'"
    con = duckdb.connect()
    con.register("keep", pd.DataFrame({"repo_name": repos}))
    return con.sql(f"SELECT s.* FROM ({q}) s JOIN keep USING (repo_name)").df()


def agreement(name: str, data_dir: Path, sample_n: int = 100, seed: int = 520):
    repos = ok_repos(name)
    sm = specmine_commits(data_dir, repos)
    sm_by_repo = sm.groupby("repo_name").sha.apply(set).to_dict()
    cut = pd.Timestamp(SPECMINE_CUTOFF, tz="UTC")
    rows, extra = [], []
    for repo in repos:
        c = pd.read_parquet(commits_path(repo), columns=[
            "sha", "authored_at", "n_spec", "n_spec_strict", "spec_rules", "spec_paths"])
        pre = c[c.authored_at <= cut]
        theirs = sm_by_repo.get(repo, set())
        on_branch = theirs & set(pre.sha)       # SpecMine also lists other branches
        broad, strict = set(pre.loc[pre.n_spec > 0, "sha"]), set(pre.loc[pre.n_spec_strict > 0, "sha"])
        rows.append({"repo_name": repo, "specmine": len(theirs), "specmine_on_branch": len(on_branch),
                     "ours": len(broad), "both": len(broad & on_branch),
                     "ours_strict": len(strict), "both_strict": len(strict & on_branch)})
        x = pre[pre.sha.isin(broad - on_branch)]
        if len(x):
            extra.append(x.assign(repo_name=repo))
    df = pd.DataFrame(rows)
    tot = df.sum(numeric_only=True)
    res = {
        "specmine_commits": int(tot.specmine), "specmine_on_default_branch": int(tot.specmine_on_branch),
        "recall_broad": tot.both / max(tot.specmine_on_branch, 1),
        "recall_strict": tot.both_strict / max(tot.specmine_on_branch, 1),
        "ours_broad": int(tot.ours), "ours_strict": int(tot.ours_strict),
        "share_of_ours_specmine_lists": tot.both / max(tot.ours, 1),
        "repos_recall_below_0.8": int(((df.specmine_on_branch >= 5)
                                       & (df.both / df.specmine_on_branch.clip(lower=1) < 0.8)).sum()),
    }
    print(f"SpecMine spec commits on default branch: {res['specmine_on_default_branch']:,} "
          f"of {res['specmine_commits']:,}")
    print(f"recall: broad {res['recall_broad']:.3f}, strict {res['recall_strict']:.3f}")
    print(f"our spec commits: broad {res['ours_broad']:,}, strict {res['ours_strict']:,}; "
          f"SpecMine lists {res['share_of_ours_specmine_lists']:.3f} of broad")

    # Commits only we flag, by the strongest rule among their spec paths.
    x = pd.concat(extra, ignore_index=True)
    order = ["speckit_dir", "openspec", "kiro", "small_tool", "speckit_feature", "generic_md", "extra_dir"]
    x["rule"] = x.spec_rules.apply(lambda rs: min(rs, key=order.index) if len(rs) else "none")
    br = x.rule.value_counts().rename("commits").to_frame()
    br["share"] = (br.commits / br.commits.sum()).round(3)
    print("commits only our detector flags, by matching rule:\n" + br.to_string())
    res["extra_by_rule"] = br.commits.to_dict()

    # Manual precision sample, stratified by rule so rare rules are seen.
    per = max(sample_n // x.rule.nunique(), 5)
    s = (x.groupby("rule", group_keys=False)
          .apply(lambda d: d.sample(min(per, len(d)), random_state=seed)))
    s = s.assign(url="https://github.com/" + s.repo_name + "/commit/" + s.sha,
                 spec_paths=s.spec_paths.apply(lambda p: " | ".join(p)),
                 is_spec_activity="", notes="")
    s[["rule", "repo_name", "url", "authored_at", "spec_paths", "is_spec_activity", "notes"]] \
        .to_csv(OUT / f"precision_{name}.csv", index=False)
    print(f"precision sample: {len(s)} commits -> {OUT / f'precision_{name}.csv'}")
    return df, res


def spot_sample(name: str, gap: int, per: int = 10, seed: int = 520) -> pd.DataFrame:
    o = pd.read_parquet(OUT / f"outcomes_{name}_G{gap}.parquet").query("status == 'ok'")
    strata = {"dropout": o[(o.event == 1) & o.relapse.eq(False)],
              "dropout_relapsed": o[(o.event == 1) & o.relapse.eq(True)],
              "dormant": o[o.event == 2], "censored": o[o.event == 0]}
    parts = [d.sample(min(per, len(d)), random_state=seed).assign(stratum=s) for s, d in strata.items()]
    s = pd.concat(parts)
    s["url"] = "https://github.com/" + s.repo_name + "/commits"
    s["last_spec_before_gap"] = pd.to_datetime(s.t0) + pd.to_timedelta(s["days"], unit="D")
    # `days` is a float, so undo its sub-second error: git dates are whole seconds.
    s["last_spec_before_gap"] = s.last_spec_before_gap.dt.round("s")
    cols = ["stratum", "repo_name", "url", "tool", "t0", "last_spec_before_gap", "dev_in_window",
            "relapse", "removed"]
    path = OUT / f"spotcheck_{name}_G{gap}.csv"
    s = s[cols].assign(label="", label_r2="", notes="")
    if path.exists():   # keep labels already entered for repos still in the sample
        old = pd.read_csv(path).set_index("repo_name")
        for col in ("label", "label_r2", "notes"):
            if col in old:
                s[col] = s.repo_name.map(old[col].fillna("")).fillna("")
    s.to_csv(path, index=False)
    evidence(s, gap, OUT / f"spotcheck_{name}_G{gap}.md")
    print(f"spot-check sample: {len(s)} repos -> {path} (evidence: .md)")
    return s


def evidence(s: pd.DataFrame, gap: int, path: Path) -> None:
    """One section per sampled repo: spec commits around the gap and monthly dev activity."""
    out = [f"# RQ1 spot check (G = {gap} days)\n",
           "Label each repo in the CSV `label` column: " + ", ".join(f"`{x}`" for x in SPOT_LABELS) + ".\n",
           "- **true_dropout**: specs stopped while feature work went on.\n"
           "- **feature_complete**: the specced work was finished; later commits are fixes or chores.\n"
           "- **moved_or_switched**: specs moved somewhere our detector misses, or another planning method took over.\n"
           "- **bot_or_noise**: the development commits are generated, vendored or automated.\n"
           "- **still_spec_driving**: spec work went on through the gap (detector miss).\n"]
    for r in s.itertuples():
        c = pd.read_parquet(commits_path(r.repo_name))
        c = c[~c.is_bot].sort_values("authored_at")
        gs = pd.Timestamp(r.last_spec_before_gap).tz_localize("UTC")
        ge = gs + pd.Timedelta(days=gap)
        sp = c[c.n_spec > 0]
        before, after = sp[sp.authored_at <= gs].tail(5), sp[sp.authored_at > gs].head(3)
        dev = c[c.n_code > 0]
        in_gap = dev[(dev.authored_at > gs) & (dev.authored_at <= ge)]
        monthly = dev.set_index("authored_at").resample("MS").size()
        out.append(f"\n## {r.repo_name}  ({r.stratum}, {r.tool})\n\n<{r.url}>\n\n"
                   f"first spec {pd.Timestamp(r.t0):%Y-%m-%d}; last spec before gap {gs:%Y-%m-%d}; "
                   f"gap ends {ge:%Y-%m-%d}; dev commits in gap {len(in_gap)}"
                   f"{'; spec files deleted' if r.removed else ''}\n")
        for label, d in (("last spec commits before the gap", before), ("first spec commits after", after)):
            out.append(f"\n{label}:\n")
            for x in d.itertuples():
                paths = ", ".join(list(x.spec_paths)[:3])
                out.append(f"- {x.authored_at:%Y-%m-%d} `{x.sha[:8]}` {str(x.subject)[:90]}  \n  {paths}")
        if len(in_gap):
            out.append("\nsample dev commits in the gap:\n")
            for x in in_gap.sample(min(5, len(in_gap)), random_state=0).sort_values("authored_at").itertuples():
                out.append(f"- {x.authored_at:%Y-%m-%d} `{x.sha[:8]}` {str(x.subject)[:90]}")
        out.append("\ndev commits per month: " + ", ".join(f"{k:%y-%m}:{v}" for k, v in monthly.items() if v))
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def kappa(a: pd.Series, b: pd.Series) -> float:
    cats = sorted(set(a) | set(b))
    m = pd.crosstab(a, b).reindex(index=cats, columns=cats, fill_value=0).values
    n = m.sum()
    po, pe = np.trace(m) / n, (m.sum(0) * m.sum(1)).sum() / n ** 2
    return float((po - pe) / (1 - pe)) if pe < 1 else 1.0


def score(name: str, gap: int) -> None:
    p = OUT / f"precision_{name}.csv"
    if p.exists():
        d = pd.read_csv(p).dropna(subset=["is_spec_activity"])
        d = d[d.is_spec_activity.str.lower().isin(["y", "n"])]
        if len(d):
            y = d.is_spec_activity.str.lower() == "y"
            print(f"precision sample: {len(d)} labelled; {y.mean():.3f} are real spec activity")
            print(d.assign(y=y).groupby("rule").y.agg(["size", "mean"]).round(3).to_string())
    s = pd.read_csv(OUT / f"spotcheck_{name}_G{gap}.csv")
    lab = s.dropna(subset=["label"])
    lab = lab[lab.label.isin(SPOT_LABELS)]
    if not len(lab):
        print("spot check: no labels yet")
        return
    print(f"\nspot check: {len(lab)} of {len(s)} labelled")
    print(pd.crosstab(lab.stratum, lab.label, margins=True).to_string())
    drop = lab[lab.stratum.str.startswith("dropout")]
    if len(drop):
        print(f"dropout calls confirmed as true_dropout: {(drop.label == 'true_dropout').mean():.3f} (n={len(drop)})")
    both = lab.dropna(subset=["label_r2"])
    both = both[both.label_r2.isin(SPOT_LABELS)]
    if len(both):
        print(f"Cohen's kappa (n={len(both)}): {kappa(both.label, both.label_r2):.3f}; "
              f"raw agreement {(both.label == both.label_r2).mean():.3f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="sample")
    ap.add_argument("--data")
    ap.add_argument("--gap", type=int, default=90)
    ap.add_argument("--score", action="store_true")
    a = ap.parse_args()
    if a.score:
        score(a.name, a.gap)
        return
    import json
    df, res = agreement(a.name, Path(a.data) if a.data else default_data(a.name))
    df.to_csv(OUT / f"agreement_{a.name}.csv", index=False)
    (OUT / f"validation_{a.name}.json").write_text(json.dumps(res, indent=2, default=str))
    spot_sample(a.name, a.gap)


if __name__ == "__main__":
    main()
