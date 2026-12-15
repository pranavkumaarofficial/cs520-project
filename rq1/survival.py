"""RQ1 outcomes and survival analysis.

For each repo, the clock starts at its first spec commit. We walk its spec commits in
order and stop at the first one followed by a fully observed window of G days with no
spec commit (any SDD tool). That window ends the repo's spec-driving, and is classified:

  event 1  spec dropout     >= K development commits land in the window (code goes on)
  event 2  project dormant  fewer than K development commits (everything went quiet)
  event 0  censored         no such window before (observation end - G)

Event time = days from first spec commit to the last spec commit before the window.
Development commit = non-bot, non-merge, touches a non-spec, non-doc file.

Baseline covariates for the Cox model (cox.py) use only commits up to the start, so
they cannot be shaped by the outcome.

Usage: python -m rq1.survival --name full [--gap 60 90 120] [--min-dev 5]
           [--detector broad|strict] [--min-stars N] [--obs-end YYYY-MM-DD] [--no-figures]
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

from .common import OUT, SCAFFOLD_RE, with_detector
from .mine_git import commits_path

warnings.filterwarnings("ignore", message="Tied event times")  # AJ jitters ties; seeded
NATIVE_DAYS = 14
PRE_DAYS = 90       # look-back window for baseline covariates
MIN_GROUP = 15
DAY = np.timedelta64(1, "D")


def outcome(c: pd.DataFrame, obs_end: pd.Timestamp, gap: int, min_dev: int) -> dict:
    c = c[~c.is_bot & c.authored_at.notna() & (c.authored_at <= obs_end)]
    spec_rows = c[c.n_spec > 0].sort_values("authored_at")
    spec = spec_rows.authored_at.dt.tz_convert(None).values.astype("datetime64[ns]")
    dev = np.sort(c.loc[c.n_code > 0, "authored_at"].dt.tz_convert(None).values.astype("datetime64[ns]"))
    if len(spec) == 0:
        return {"status": "no_spec_in_git"}
    G = np.timedelta64(gap, "D")
    end = np.datetime64(obs_end.tz_convert(None))
    t0 = spec[0]
    if t0 + G > end:
        return {"status": "too_young", "t0": t0}

    at = c.authored_at.dt.tz_convert(None).values.astype("datetime64[ns]")
    pre = (at > t0 - np.timedelta64(PRE_DAYS, "D")) & (at <= t0)
    days = lambda x: (x - t0) / DAY
    base = {"status": "ok", "t0": t0, "n_spec_commits": len(spec), "n_dev_commits": len(dev),
            "n_authors": c.author_email.nunique(),
            "pre_dev_commits": int(((dev > t0 - np.timedelta64(PRE_DAYS, "D")) & (dev < t0)).sum()),
            "pre_authors": int(c.loc[pre, "author_email"].nunique()),
            "pre_all_commits": int((at < t0).sum())}
    for i, s in enumerate(spec):
        if s + G > end:
            break
        if i + 1 < len(spec) and spec[i + 1] <= s + G:
            continue
        n_dev = int(((dev > s) & (dev <= s + G)).sum())
        later = spec[spec > s + G]
        last = spec_rows[spec == s]   # the spec commit(s) right before the gap
        return {**base, "event": 1 if n_dev >= min_dev else 2, "days": days(s),
                "dev_in_window": n_dev, "relapse": len(later) > 0,
                "relapse_days": (later[0] - s) / DAY if len(later) else np.nan,
                "dev_after": int((dev > s).sum()), "spec_commits_before": i + 1,
                "removed": bool(last.n_spec_deleted.sum() > 0
                                and (last.n_spec_deleted == last.n_spec).all())}
    return {**base, "event": 0, "days": days(end - G), "dev_in_window": np.nan,
            "relapse": False, "relapse_days": np.nan, "dev_after": np.nan,
            "spec_commits_before": len(spec[spec <= end - G]), "removed": False}


class Commits:
    """Loads each repo's commits once and reuses them across settings."""

    def __init__(self, name: str, obs_end: str | None, drop_scaffold: bool = False):
        self.drop_scaffold = drop_scaffold
        self.cohort = pd.read_parquet(OUT / f"cohort_{name}.parquet")
        st = pd.read_csv(OUT / f"mine_status_{name}.csv").query("status == 'ok'")
        st = st[st.repo_name.isin(self.cohort.repo_name)]
        cap = pd.Timestamp(obs_end, tz="UTC") if obs_end else None
        self.ends = {r: min(pd.Timestamp(m), cap) if cap is not None else pd.Timestamp(m)
                     for r, m in zip(st.repo_name, st.mined_at)}
        self.cache: dict[str, pd.DataFrame] = {}

    def get(self, repo: str) -> pd.DataFrame:
        if repo not in self.cache:
            c = pd.read_parquet(commits_path(repo), columns=[
                "authored_at", "author_email", "is_bot", "n_code", "n_spec", "n_spec_deleted",
                "n_spec_strict", "n_spec_deleted_strict", "spec_paths"])
            if self.drop_scaffold:
                # Files keep at most MAX_PATHS paths per commit, so a commit with more spec
                # paths than that cannot be judged and stays a spec commit.
                only = [0 < n == len(p) and all(SCAFFOLD_RE.search(x) for x in p)
                        for n, p in zip(c.n_spec, c.spec_paths)]
                c["n_spec"] = c.n_spec.where(~np.array(only, dtype=bool), 0)
            self.cache[repo] = c.drop(columns="spec_paths")
        return self.cache[repo]


def build_outcomes(cm: Commits, gap: int, min_dev: int, detector: str = "broad",
                   min_stars: int = 0) -> pd.DataFrame:
    rows = []
    for repo, end in cm.ends.items():
        o = outcome(with_detector(cm.get(repo), detector), end, gap, min_dev)
        rows.append({"repo_name": repo, "obs_end": end, **o})
    out = cm.cohort.merge(pd.DataFrame(rows), on="repo_name")
    out = out[out.stars.fillna(0) >= min_stars].copy()
    created = pd.to_datetime(out.repo_created_at, utc=True, errors="coerce").dt.tz_convert(None)
    out["age_at_start_days"] = (pd.to_datetime(out.t0) - created).dt.total_seconds() / 86400
    out["adoption"] = np.where(out.age_at_start_days <= NATIVE_DAYS, "native", "retrofit")
    out["gap"], out["min_dev"], out["detector"] = gap, min_dev, detector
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


def fit_cif(d: pd.DataFrame, ev: int) -> AalenJohansenFitter:
    """Aalen-Johansen fit for event `ev`. The variance is slow (seconds), so fit once per event."""
    return AalenJohansenFitter(calculate_variance=True, seed=0).fit(d.days, d.event, event_of_interest=ev)


def cif_at(aj: AalenJohansenFitter, h: float) -> tuple[float, float, float]:
    """Cumulative incidence at day h, with 95% CI."""
    cif, ci = aj.cumulative_density_.iloc[:, 0], aj.confidence_interval_
    idx = cif.index <= h
    if not idx.any():
        return 0.0, 0.0, 0.0
    j = np.flatnonzero(idx)[-1]
    lo, hi = ci.iloc[j, 0], ci.iloc[j, 1]
    return float(cif.iloc[j]), float(lo), float(hi)


def summarize(df: pd.DataFrame, by: str) -> pd.DataFrame:
    rows = []
    for g, d in df.groupby(by):
        row = {"group_by": by, "group": g, "n": len(d), "dropout": int((d.event == 1).sum()),
               "dormant": int((d.event == 2).sum()), "censored": int((d.event == 0).sum()),
               "one_shot": int(((d.event > 0) & (d.spec_commits_before == 1)).sum()),
               "relapsed": int(d.relapse.sum()), "removed": int(d.removed.sum())}
        fits = {ev: fit_cif(d, ev) for ev in (1, 2)}
        for h in (90, 180, 365):
            for ev in (1, 2):
                est, lo, hi = cif_at(fits[ev], h)
                row[f"cif{ev}_{h}d"] = round(est, 3)
                row[f"cif{ev}_{h}d_ci"] = f"[{lo:.3f}, {hi:.3f}]"
        km = KaplanMeierFitter().fit(d.days, d.event == 1)
        row["median_days_to_dropout_cs"] = km.median_survival_time_   # cause-specific, censors dormancy
        rows.append(row)
    return pd.DataFrame(rows)


def analyse(df: pd.DataFrame, tag: str, figures: bool) -> dict:
    ok = df[df.status == "ok"].copy()
    ok["tool_g"] = tool_groups(ok)
    print(f"\n=== {tag} ===")
    print(df.status.value_counts().to_string())

    res = {"status": df.status.value_counts().to_dict()}
    tables = [summarize(ok.assign(all="all"), "all")]
    for by in ("tool_g", "adoption"):
        if ok[by].nunique() > 1:
            lr = multivariate_logrank_test(ok.days, ok[by], ok.event == 1)
            res[f"logrank_{by}_p"] = lr.p_value
        tables.append(summarize(ok, by))
    summary = pd.concat(tables, ignore_index=True)
    with pd.option_context("display.width", 250, "display.max_columns", 40):
        print(summary.drop(columns=[c for c in summary if c.endswith("_ci")]).to_string(index=False))
    print({k: v for k, v in res.items() if k.startswith("logrank")})
    summary.to_csv(OUT / f"summary_{tag}.csv", index=False)
    if figures:
        figs = OUT / "figures"
        figs.mkdir(parents=True, exist_ok=True)
        g = tag.rsplit("_G", 1)[-1]
        cif_plot(ok, "tool_g", f"RQ1: what ends spec-driving, by tool (G = {g} d)",
                 figs / f"cif_tool_{tag}.png")
        cif_plot(ok, "adoption", f"RQ1: native vs retrofit adoption (G = {g} d)",
                 figs / f"cif_adoption_{tag}.png")
    res["overall"] = summary.iloc[0].to_dict()
    return res


def suffix(min_dev: int, detector: str, min_stars: int, obs_end: str | None) -> str:
    s = ""
    if min_dev != 5:
        s += f"_K{min_dev}"
    if detector != "broad":
        s += f"_{detector}"
    if min_stars:
        s += f"_s{min_stars}"
    if obs_end:
        s += f"_to{obs_end.replace('-', '')}"
    return s


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="sample")
    ap.add_argument("--gap", type=int, nargs="+", default=[60, 90, 120])
    ap.add_argument("--min-dev", type=int, nargs="+", default=[5])
    ap.add_argument("--detector", choices=["broad", "strict"], default="broad")
    ap.add_argument("--min-stars", type=int, default=0, help="analyse only repos with this many stars")
    ap.add_argument("--obs-end", help="cap follow-up at this date (default: each repo's mining time)")
    ap.add_argument("--no-figures", action="store_true")
    a = ap.parse_args()

    cm = Commits(a.name, a.obs_end)
    report = {}
    for k in a.min_dev:
        sfx = suffix(k, a.detector, a.min_stars, a.obs_end)
        for gap in a.gap:
            df = build_outcomes(cm, gap, k, a.detector, a.min_stars)
            tag = f"{a.name}{sfx}_G{gap}"
            df.to_parquet(OUT / f"outcomes_{tag}.parquet", index=False)
            report[tag] = analyse(df, tag, figures=not a.no_figures)
    path = OUT / f"report_{a.name}{suffix(5, a.detector, a.min_stars, a.obs_end)}.json"
    if len(a.min_dev) > 1 or a.min_dev != [5]:
        path = path.with_name(path.stem + "_Kgrid.json")
    path.write_text(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()
