"""Run the full RQ1 analysis grid and write the numbers for the report in one place.

Main analysis: ≥10-star cohort, broad detector, K = 5, G = 60 / 90 / 120.
Sensitivity (G = 90): K = 1 / 3 / 10; strict detector; ≥100 stars; ≥1 stars (if mined);
follow-up capped at the first mining date (2026-11-13), to compare with the November run.
Cause-specific Cox models for the main analysis and the strict detector.

Output: out/RESULTS.md, out/results_<name>.json, plus every summary/outcome file.

Usage: python -m rq1.freeze --name full [--s1-name full_s1]
"""
from __future__ import annotations

import argparse
import io
import json
from contextlib import redirect_stdout
from datetime import date

import pandas as pd

from . import cox
from .common import OUT
from .survival import Commits, analyse, build_outcomes, suffix

FIRST_RUN_END = "2026-11-13"


def run(cm: Commits, name: str, gap: int, k: int = 5, detector: str = "broad", min_stars: int = 0,
        obs_end: str | None = None, figures: bool = False) -> tuple[str, dict, pd.DataFrame]:
    df = build_outcomes(cm, gap, k, detector, min_stars)
    tag = f"{name}{suffix(k, detector, min_stars, obs_end)}_G{gap}"
    df.to_parquet(OUT / f"outcomes_{tag}.parquet", index=False)
    with redirect_stdout(io.StringIO()):
        res = analyse(df, tag, figures)
    return tag, res, df


def overall_row(label: str, tag: str, res: dict, df: pd.DataFrame) -> dict:
    o = res["overall"]
    ok = df[df.status == "ok"]
    ev = ok[ok.event > 0]
    return {
        "setting": label, "n": o["n"], "dropout": o["dropout"], "dormant": o["dormant"],
        "censored": o["censored"],
        "dropout_180d": f"{o['cif1_180d']:.3f} {o['cif1_180d_ci']}",
        "dormant_180d": f"{o['cif2_180d']:.3f} {o['cif2_180d_ci']}",
        "dropout_365d": f"{o['cif1_365d']:.3f}",
        "relapse_share": round(ev.relapse.mean(), 3) if len(ev) else None,
        "logrank_tool_p": float(f"{res.get('logrank_tool_g_p', float('nan')):.3g}"),
        "logrank_adoption_p": float(f"{res.get('logrank_adoption_p', float('nan')):.3g}"),
        "tag": tag,
    }


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        lines.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in r) + " |")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="full")
    ap.add_argument("--s1-name", default="full_s1")
    a = ap.parse_args()
    name = a.name

    cm = Commits(name, None)
    rows, results = [], {}
    for gap in (60, 90, 120):
        tag, res, df = run(cm, name, gap, figures=True)
        rows.append(overall_row(f"main, G = {gap}", tag, res, df))
        results[tag] = res
        if gap == 90:
            main_df = df
    for k in (1, 3, 10):
        tag, res, df = run(cm, name, 90, k=k)
        rows.append(overall_row(f"K = {k}", tag, res, df)); results[tag] = res
    tag, res, df = run(cm, name, 90, detector="strict")
    rows.append(overall_row("strict detector", tag, res, df)); results[tag] = res
    tag, res, df = run(Commits(name, None, drop_scaffold=True), f"{name}_noscaffold", 90)
    rows.append(overall_row("scaffolding-only commits ignored", tag, res, df)); results[tag] = res
    tag, res, df = run(cm, name, 90, min_stars=100)
    rows.append(overall_row("≥100 stars", tag, res, df)); results[tag] = res
    cm_cap = Commits(name, FIRST_RUN_END)
    tag, res, df = run(cm_cap, name, 90, obs_end=FIRST_RUN_END)
    rows.append(overall_row(f"follow-up to {FIRST_RUN_END}", tag, res, df)); results[tag] = res
    if (OUT / f"mine_status_{a.s1_name}.csv").exists():
        cm1 = Commits(a.s1_name, None)
        tag, res, df = run(cm1, a.s1_name, 90, figures=True)
        rows.append(overall_row("≥1 star cohort", tag, res, df)); results[tag] = res
    grid = pd.DataFrame(rows)

    # Per-tool and per-adoption table for the main analysis (G = 90).
    s = pd.read_csv(OUT / f"summary_{name}_G90.csv")
    s = s[s.group_by != "all"]
    groups = s[["group_by", "group", "n", "dropout", "dormant", "censored", "relapsed", "removed",
                "cif1_180d", "cif1_180d_ci", "cif2_180d", "cif2_180d_ci", "median_days_to_dropout_cs"]].copy()
    groups["median_days_to_dropout_cs"] = groups.median_days_to_dropout_cs.round(0)

    # Cox models.
    cox_tabs = {}
    for t in ("", "_strict"):
        with redirect_stdout(io.StringIO()):
            X = cox.design(pd.read_parquet(OUT / f"outcomes_{name}{t}_G90.parquet"))
            tabs = []
            for ev, evname in cox.EVENTS.items():
                cph = cox.fit(X, ev)
                tabs.append(cox.table(cph, evname).assign(
                    concordance=round(cph.concordance_index_, 3),
                    ph_violation=lambda d, c=cph, e=ev: d.covariate.isin(cox.ph_failures(c, X, e).index)))
        cox_tabs[t or "_broad"] = pd.concat(tabs, ignore_index=True)
        cox_tabs[t or "_broad"].to_csv(OUT / f"cox_{name}{t}_G90.csv", index=False)

    val = json.loads((OUT / f"validation_{name}.json").read_text()) \
        if (OUT / f"validation_{name}.json").exists() else {}
    funnel = json.loads((OUT / f"funnel_{name}.json").read_text())
    status = pd.read_csv(OUT / f"mine_status_{name}.csv").status.value_counts().to_dict()
    ok = main_df[main_df.status == "ok"]
    ev = ok[ok.event > 0]

    doc = [f"# RQ1 results (frozen {date.today():%Y-%m-%d})\n",
           "Generated by `python -m rq1.freeze`. Do not edit by hand; rerun instead.\n",
           "## Cohort\n", md_table(pd.DataFrame(funnel, columns=["step", "repos"])),
           f"\nMining status: {status}\n",
           f"Analysed (G = 90): {len(ok)} repos; follow-up runs to each repo's mining date "
           f"({pd.to_datetime(ok.obs_end).min():%Y-%m-%d} to {pd.to_datetime(ok.obs_end).max():%Y-%m-%d}).\n",
           "## Main result and sensitivity\n",
           "CIF = Aalen–Johansen cumulative incidence with 95% CI, days since first spec commit. "
           "`relapse_share` = share of ended repos with any later spec commit. Log-rank p is cause-specific (dropout).\n",
           md_table(grid.drop(columns="tag")),
           "\n## By tool and adoption mode (main, G = 90)\n",
           "`median_days_to_dropout_cs` is the cause-specific Kaplan–Meier median (dormancy censored); "
           "read the CIFs for absolute risk.\n",
           md_table(groups),
           f"\nOf {len(ev)} repos whose spec-driving ended: {int(ev.relapse.sum())} relapsed "
           f"({ev.relapse.mean():.1%}); median days to relapse {ev.relapse_days.median():.0f}; "
           f"{int((ev.spec_commits_before == 1).sum())} had a single spec commit; "
           f"{int(ev.removed.sum())} ended with a commit that only deleted spec files.\n",
           "## Cause-specific Cox models (G = 90)\n",
           f"Reference tool: {X.attrs['ref_tool']}. Covariates fixed at the first spec commit. "
           "`ph_violation` = Schoenfeld test p < 0.01.\n",
           "### Broad detector\n", md_table(cox_tabs["_broad"]),
           "\n### Strict detector\n", md_table(cox_tabs["_strict"]),
           "\n## Detector validation\n"]
    if val:
        doc += [f"- SpecMine spec commits on the default branch before 2026-07-11: "
                f"{val['specmine_on_default_branch']:,} of {val['specmine_commits']:,}",
                f"- Recall: broad {val['recall_broad']:.3f}, strict {val['recall_strict']:.3f}",
                f"- Our spec commits: broad {val['ours_broad']:,}, strict {val['ours_strict']:,}; "
                f"SpecMine lists {val['share_of_ours_specmine_lists']:.1%} of the broad ones",
                f"- Commits only we flag, by rule: {val['extra_by_rule']}",
                ]
    lab_path = OUT / f"validation_labels_{name}.json"
    if lab_path.exists():
        v = json.loads(lab_path.read_text(encoding="utf-8"))
        pr, sp = v["precision"], v["spot_check"]
        doc += ["\n## Label validation (AI-assigned labels, not human)\n",
                f"**Raters:** {v['raters']}. No person has labelled these samples. Rules: `rq1/LABELING_GUIDE.md`.\n",
                f"- Extra commits that are real spec activity: {pr['confirmed']} of {pr['n']} sampled; "
                f"{pr['weighted']:.1%} {pr['weighted_ci95']} weighted by how common each path rule is",
                f"- By rule: {pr['by_rule']}",
                f"- Dropout calls: {sp['dropout_labels']} (n = {sp['dropout_n']}); true dropout "
                f"{sp['true_dropout']:.0%} {sp['true_dropout_ci95']}; weighted by stratum {sp['true_dropout_weighted']:.0%}",
                f"- Dormant calls right: {sp['dormant_right']}; censored calls right: {sp['censored_right']}",
                f"- Agreement between the two AI raters: {v['agreement']}"]
    (OUT / "RESULTS.md").write_text("\n".join(doc) + "\n", encoding="utf-8")
    (OUT / f"results_{name}.json").write_text(json.dumps(
        {"grid": grid.to_dict("records"), "validation": val, "runs": results}, indent=2, default=str))
    print("\n".join(doc))


if __name__ == "__main__":
    main()
