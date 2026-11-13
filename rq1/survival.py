"""RQ1 outcomes and survival analysis.

For each repo, the clock starts at its first spec commit. We walk its spec commits in
order and stop at the first one followed by a fully observed window of G days with no
spec commit (any SDD tool). That window ends the repo's spec-driving, and is classified:

  event 1  spec dropout     >= K development commits land in the window (code goes on)
  event 2  project dormant  fewer than K development commits (everything went quiet)
  event 0  censored         no such window before (observation end - G)

Event time = days from first spec commit to the last spec commit before the window.
Development commit = non-bot, non-merge, touches a non-spec, non-doc file.

Usage: python -m rq1.survival --name sample [--gap 90] [--min-dev 5]
"""
from __future__ import annotations

import argparse
import json
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from lifelines import AalenJohansenFitter, KaplanMeierFitter
from lifelines.statistics import multivariate_logrank_test

from .common import OUT
from .mine_git import COMMITS, slug

warnings.filterwarnings("ignore", message="Tied event times")  # AJ jitters ties; seeded
NATIVE_DAYS = 14
MIN_GROUP = 15


def outcome(c: pd.DataFrame, obs_end: pd.Timestamp, gap: int, min_dev: int) -> dict:
    c = c[~c.is_bot & c.authored_at.notna() & (c.authored_at <= obs_end)]
    spec = np.sort(c.loc[c.n_spec > 0, "authored_at"].values)
    dev = np.sort(c.loc[c.n_code > 0, "authored_at"].values)
    if len(spec) == 0:
        return {"status": "no_spec_in_git"}
    G = np.timedelta64(gap, "D")
    end = np.datetime64(obs_end.tz_convert(None))
    spec = spec.astype("datetime64[ns]")
    dev = dev.astype("datetime64[ns]")
    t0 = spec[0]
    if t0 + G > end:
        return {"status": "too_young", "t0": t0}

    days = lambda x: (x - t0) / np.timedelta64(1, "D")
    base = {"status": "ok", "t0": t0, "n_spec_commits": len(spec), "n_dev_commits": len(dev),
            "n_authors": c.author_email.nunique()}
    for i, s in enumerate(spec):
        if s + G > end:
            break
        if i + 1 < len(spec) and spec[i + 1] <= s + G:
            continue
        n_dev = int(((dev > s) & (dev <= s + G)).sum())
        later = spec[spec > s + G]
        last_rows = c[c.n_spec > 0].sort_values("authored_at").tail(1)
        return {**base, "event": 1 if n_dev >= min_dev else 2, "days": days(s),
                "dev_in_window": n_dev, "relapse": len(later) > 0,
                "relapse_days": (later[0] - s) / np.timedelta64(1, "D") if len(later) else np.nan,
                "dev_after": int((dev > s).sum()),
                "removed": bool((last_rows.n_spec_deleted == last_rows.n_spec).all()
                                and last_rows.n_spec_deleted.sum() > 0)}
    return {**base, "event": 0, "days": days(end - G), "dev_in_window": np.nan,
            "relapse": False, "relapse_days": np.nan, "dev_after": np.nan, "removed": False}


def build_outcomes(name: str, gap: int, min_dev: int) -> pd.DataFrame:
    cohort = pd.read_parquet(OUT / f"cohort_{name}.parquet")
    status = pd.read_csv(OUT / f"mine_status_{name}.csv").query("status == 'ok'")
    rows = []
    for r in status.itertuples():
        c = pd.read_parquet(COMMITS / f"{slug(r.repo_name)}.parquet")
        o = outcome(c, pd.Timestamp(r.mined_at), gap, min_dev)
        rows.append({"repo_name": r.repo_name, **o})
    out = cohort.merge(pd.DataFrame(rows), on="repo_name")
    created = pd.to_datetime(out.repo_created_at, utc=True, errors="coerce").dt.tz_convert(None)
    out["adoption"] = np.where((pd.to_datetime(out.t0) - created).dt.days <= NATIVE_DAYS,
                               "native", "retrofit")
    return out


def tool_groups(df: pd.DataFrame) -> pd.Series:
    counts = df.tool.value_counts()
    return df.tool.where(df.tool.isin(counts[counts >= MIN_GROUP].index), "other")


def cif_plot(df: pd.DataFrame, by: str, title: str, path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for ax, ev, label in [(axes[0], 1, "Spec dropout (code continues)"),
                          (axes[1], 2, "Project dormant (everything stops)")]:
        for g, d in df.groupby(by):
            aj = AalenJohansenFitter(calculate_variance=True, seed=0)
            aj.fit(d.days, d.event, event_of_interest=ev, label=f"{g} (n={len(d)})")
            aj.plot(ax=ax, ci_show=True)
        ax.set_title(label)
        ax.set_xlim(0, 365)  # few repos are still at risk past a year
        ax.legend(fontsize=8, loc="upper left")
        ax.set_xlabel("days since first spec commit")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("cumulative incidence")
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def summarize(df: pd.DataFrame, by: str) -> pd.DataFrame:
    rows = []
    for g, d in df.groupby(by):
        row = {by: g, "n": len(d), "dropout": int((d.event == 1).sum()),
               "dormant": int((d.event == 2).sum()), "censored": int((d.event == 0).sum()),
               "one_shot": int(((d.event > 0) & (d.days == 0)).sum()),
               "relapsed": int(d.relapse.sum()), "removed": int(d.removed.sum())}
        for h in (90, 180):
            for ev in (1, 2):
                aj = AalenJohansenFitter(seed=0).fit(d.days, d.event, event_of_interest=ev)
                cif = aj.cumulative_density_.iloc[:, 0]
                row[f"cif{ev}_{h}d"] = round(float(cif[cif.index <= h].iloc[-1]) if (cif.index <= h).any() else 0.0, 3)
        km = KaplanMeierFitter().fit(d.days, d.event == 1)
        row["median_days_to_dropout"] = km.median_survival_time_
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="sample")
    ap.add_argument("--gap", type=int, nargs="+", default=[60, 90, 120])
    ap.add_argument("--min-dev", type=int, default=5)
    a = ap.parse_args()
    figs = OUT / "figures"
    figs.mkdir(parents=True, exist_ok=True)

    report = {}
    for gap in a.gap:
        df = build_outcomes(a.name, gap, a.min_dev)
        df.to_parquet(OUT / f"outcomes_{a.name}_G{gap}.parquet", index=False)
        ok = df[df.status == "ok"].copy()
        ok["tool_g"] = tool_groups(ok)
        tag = f"{a.name}_G{gap}"
        print(f"\n=== G = {gap} days, K = {a.min_dev} ===")
        print(df.status.value_counts().to_string())

        lr_tool = multivariate_logrank_test(ok.days, ok.tool_g, ok.event == 1)
        lr_adopt = multivariate_logrank_test(ok.days, ok.adoption, ok.event == 1)
        overall = summarize(ok.assign(all="all"), "all")
        by_tool = summarize(ok, "tool_g")
        by_adopt = summarize(ok, "adoption")
        for t in (overall, by_tool, by_adopt):
            print(t.to_string(index=False))
        print(f"log-rank (cause-specific, dropout) by tool: p = {lr_tool.p_value:.4g}; "
              f"by adoption: p = {lr_adopt.p_value:.4g}")

        pd.concat([overall, by_tool, by_adopt]).to_csv(OUT / f"summary_{tag}.csv", index=False)
        cif_plot(ok, "tool_g", f"RQ1: what ends spec-driving, by tool (G = {gap} d)",
                 figs / f"cif_tool_{tag}.png")
        cif_plot(ok, "adoption", f"RQ1: native vs retrofit adoption (G = {gap} d)",
                 figs / f"cif_adoption_{tag}.png")
        report[gap] = {"status": df.status.value_counts().to_dict(),
                       "logrank_tool_p": lr_tool.p_value, "logrank_adoption_p": lr_adopt.p_value,
                       "overall": overall.to_dict("records")[0]}
    (OUT / f"report_{a.name}.json").write_text(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()
