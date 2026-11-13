"""RQ2 analysis: do checked-off OpenSpec tasks point to code that exists, and how often
do unchecked tasks or finished (archived) changes lag behind work already done?

Unit for the cross-tab: a task reference = one checkbox item naming one repo path.
Rates come with two 95% intervals: Wilson (references independent) and a cluster
bootstrap over repositories (a few large repos hold many references, so this is the
one to quote). `macro` is the unweighted mean of per-repo rates.

Outputs: out/rq2_{funnel,report}_<name>.json, out/rq2_crosstab_<name>_s<k>.csv,
out/rq2_honesty_<name>.csv, out/rq2_changes_<name>.csv, out/rq2_open_items_<name>.csv,
out/figures/rq2_exists_<name>.png

Usage: python -m rq2.analyze --name sample|full
"""
from __future__ import annotations

import argparse
import json
import re

import numpy as np
import pandas as pd

from .common import FIG, MAIN_STARS, OUT, STAR_LEVELS

ACTIONS = ["create", "update", "delete", "move", "mention"]
B = 2000
SEED = 520


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 4), round(c + h, 4))


def cluster_ci(repo: pd.Series, hit: pd.Series, rng) -> tuple[float, float]:
    g = pd.DataFrame({"r": repo.values, "k": hit.astype(int).values}).groupby("r").k.agg(["sum", "size"])
    if len(g) < 2:
        return (np.nan, np.nan)
    idx = rng.integers(0, len(g), size=(B, len(g)))
    k, n = g["sum"].values[idx].sum(1), g["size"].values[idx].sum(1)
    est = k / n
    return (round(float(np.quantile(est, 0.025)), 4), round(float(np.quantile(est, 0.975)), 4))


def rate(df: pd.DataFrame, hit: pd.Series, rng, **keys) -> dict:
    n, k = len(df), int(hit.sum())
    out = {**keys, "n": n, "n_repos": df.repo_name.nunique(), "k": k,
           "rate": round(k / n, 4) if n else np.nan}
    out["wilson_lo"], out["wilson_hi"] = wilson(k, n)
    out["boot_lo"], out["boot_hi"] = cluster_ci(df.repo_name, hit, rng) if n else (np.nan, np.nan)
    out["macro"] = round(float(hit.groupby(df.repo_name).mean().mean()), 4) if n else np.nan
    return out


def repo_ok(df: pd.DataFrame, min_stars: int) -> pd.Series:
    return (~df.template.fillna(False).astype(bool) & ~df.fork.fillna(False).astype(bool)
            & ~df.archived_repo.fillna(False).astype(bool) & ~df.app_generator.fillna(False).astype(bool)
            & (df.stars.fillna(0) >= min_stars))


def ref_funnel(refs: pd.DataFrame, min_stars: int) -> tuple[pd.DataFrame, list]:
    one = refs.drop_duplicates("ref_id")
    steps = [("refs in parsed, de-duplicated tasks.md", one)]
    for label, f in [
        ("repo filters (no fork/template/archived/app generator)", lambda d: repo_ok(d, 0)),
        (f"stars >= {min_stars}", lambda d: d.stars.fillna(0) >= min_stars),
        ("path-like reference (has a directory, no glob/placeholder/build output)", lambda d: d.path_kind == "path"),
        ("named inside a checkbox item", lambda d: d.n_items_naming > 0),
        ("tree resolved at anchor commit", lambda d: d.exists_at_anchor.notna()),
    ]:
        steps.append((label, steps[-1][1][f(steps[-1][1])]))
    funnel = [(lbl, len(d), int(d.repo_name.nunique())) for lbl, d in steps]
    keep = set(steps[-1][1].ref_id)
    rows = refs[refs.ref_id.isin(keep) & (refs.item_idx >= 0)]
    struck = rows[rows.struck.astype(bool)]
    rows = rows[~rows.struck.astype(bool)].copy()
    funnel.append(("task references (ref x naming item), struck-through items removed", len(rows),
                   int(rows.repo_name.nunique())))
    rows["exists"] = rows.exists_at_anchor == 1
    rows["checked"] = rows.checked.astype(bool)
    return rows, funnel + [("(struck-through task references removed)", len(struck), int(struck.repo_name.nunique()))]


def crosstab(rows: pd.DataFrame, rng) -> pd.DataFrame:
    out = []
    for loc in ["all", "archived", "active"]:
        d = rows if loc == "all" else rows[rows["loc"] == loc]
        for a in ACTIONS + ["any"]:
            da = d if a == "any" else d[d.action == a]
            for chk in [True, False]:
                x = da[da.checked == chk]
                out.append(rate(x, x.exists, rng, loc=loc, action=a, checked=chk, metric="file_exists"))
    return pd.DataFrame(out)


def honesty(rows: pd.DataFrame, rng, stars: int) -> list[dict]:
    """Checked without code evidence, and unchecked although the code says done."""
    out = []
    for loc in ["all", "archived", "active"]:
        d = rows if loc == "all" else rows[rows["loc"] == loc]
        for metric, sub, hit in [
            ("checked create, file missing", d[d.checked & (d.action == "create")], lambda x: ~x.exists),
            ("checked update, file missing", d[d.checked & (d.action == "update")], lambda x: ~x.exists),
            ("checked delete, file still present", d[d.checked & (d.action == "delete")], lambda x: x.exists),
            ("checked create/update/delete, unsupported", d[d.checked & d.action.isin(["create", "update", "delete"])],
             lambda x: np.where(x.action == "delete", x.exists, ~x.exists)),
            ("unchecked create, file present (box lags code)", d[~d.checked & (d.action == "create")], lambda x: x.exists),
            ("unchecked delete, file gone (box lags code)", d[~d.checked & (d.action == "delete")], lambda x: ~x.exists),
        ]:
            out.append(rate(sub, pd.Series(np.asarray(hit(sub)), index=sub.index), rng,
                            stars=stars, loc=loc, metric=metric))
    return out


OPEN_KIND = [
    ("verification / testing", r"\b(test|tests|testing|verify|verif|validat|qa|smoke|e2e|manual|check|confirm|"
                               r"benchmark|regression|coverage)|测试|測試|验证|驗證|確認|テスト"),
    ("deploy / release / monitoring", r"\b(deploy|release|publish|rollout|roll out|monitor|staging|production|prod|"
                                      r"merge|pr\b|pull request|tag)|部署|发布|發布|リリース"),
    ("docs", r"\b(doc|docs|documentation|readme|changelog|comment)|文档|文件|ドキュメント"),
    ("explicitly deferred / optional", r"\b(defer|deferred|later|follow-?up|future|optional|out of scope|skip|"
                                       r"n/?a|nice to have|todo|tbd|backlog|v2|phase 2)|后续|後續|可选|任意"),
]


def open_kind(text: str | None) -> str:
    t = (text or "").lower()
    for label, pat in OPEN_KIND:
        if re.search(pat, t):
            return label
    return "other (implementation work)"


def changes(items: pd.DataFrame, rows: pd.DataFrame, rng, stars: int) -> tuple[list[dict], pd.DataFrame | None]:
    it = items[repo_ok(items, stars) & ~items.struck.astype(bool) & items["loc"].isin(["archived", "active"])]
    art = it.groupby(["repo_name", "artifact_path", "loc"]).agg(
        n_items=("checked", "size"), n_done=("checked", "sum")).reset_index()
    art["n_open"] = art.n_items - art.n_done
    arch, act = art[art["loc"] == "archived"], art[art["loc"] == "active"]
    out = [
        rate(arch, arch.n_open > 0, rng, stars=stars, metric="archived changes with >= 1 open task"),
        rate(act, act.n_open == 0, rng, stars=stars, metric="active changes with every task checked (finished, not archived)"),
    ]
    # open-task share among items of archived changes
    ia = it[it["loc"] == "archived"]
    out.append(rate(ia, ~ia.checked.astype(bool), rng, stars=stars, metric="tasks in archived changes left open"))
    has_open = arch[arch.n_open > 0]
    out.append({"stars": stars, "metric": "median open share, archived changes with open tasks",
                "rate": round(float((has_open.n_open / has_open.n_items).median()), 4) if len(has_open) else np.nan,
                "n": len(has_open), "n_repos": has_open.repo_name.nunique()})
    repo_any = arch.groupby("repo_name").n_open.apply(lambda s: (s > 0).any())
    out.append({"stars": stars, "metric": "repos with >= 1 archived change holding open tasks",
                "n": len(repo_any), "k": int(repo_any.sum()),
                "rate": round(float(repo_any.mean()), 4) if len(repo_any) else np.nan,
                "n_repos": len(repo_any)})
    # open tasks in archived changes whose named file the code shows as done
    r = rows[(rows["loc"] == "archived") & ~rows.checked & (rows.action == "create")]
    out.append(rate(r, r.exists, rng, stars=stars,
                    metric="open create tasks in archived changes whose file exists"))
    kinds = None
    if stars == MAIN_STARS:
        o = ia[~ia.checked.astype(bool)].copy()
        o["kind"] = o.open_text.map(open_kind)
        kinds = o.groupby("kind").agg(n=("kind", "size"), n_repos=("repo_name", "nunique")).reset_index()
        kinds["share"] = (kinds.n / kinds.n.sum()).round(4)
        kinds = kinds.sort_values("n", ascending=False)
    return out, kinds


def figure(ct: pd.DataFrame, name: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    acts = ["create", "update", "delete", "mention"]
    for ax, loc in zip(axes, ["archived", "active"]):
        for j, chk in enumerate([True, False]):
            d = ct[(ct["loc"] == loc) & (ct.checked == chk)].set_index("action").reindex(acts)
            x = np.arange(len(acts)) + (j - 0.5) * 0.38
            err = np.vstack([d.rate - d.boot_lo, d.boot_hi - d.rate]).clip(min=0)
            ax.bar(x, d.rate, 0.38, yerr=err, capsize=3, label="checked" if chk else "unchecked",
                   color="#3b6ea5" if chk else "#c8a046")
            for xi, n in zip(x, d.n):
                ax.text(xi, 0.02, f"{int(n) if n == n else 0:,}", ha="center", va="bottom", fontsize=7,
                        rotation=90, color="white")
        ax.set_xticks(range(len(acts)), acts)
        ax.set_title(f"{loc} changes")
        ax.set_ylim(0, 1)
    axes[0].set_ylabel("named file exists at anchor commit")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=2, fontsize=8, frameon=False)
    fig.suptitle("OpenSpec task references: file existence by task action and checkbox (95% repo-bootstrap CI)",
                 fontsize=9)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"rq2_exists_{name}.png", dpi=160)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="sample")
    a = ap.parse_args()
    rng = np.random.default_rng(SEED)
    refs = pd.read_parquet(OUT / f"rq2_refs_{a.name}.parquet")
    items = pd.read_parquet(OUT / f"rq2_items_{a.name}.parquet")

    funnels, hon, chg, report = {}, [], [], {}
    for k in STAR_LEVELS:
        rows, funnel = ref_funnel(refs, k)
        funnels[f"stars>={k}"] = funnel
        ct = crosstab(rows, rng)
        ct.to_csv(OUT / f"rq2_crosstab_{a.name}_s{k}.csv", index=False)
        hon += honesty(rows, rng, k)
        c, kinds = changes(items, rows, rng, k)
        chg += c
        if k == MAIN_STARS:
            figure(ct, a.name)
            kinds.to_csv(OUT / f"rq2_open_items_{a.name}.csv", index=False)
            top = rows.repo_name.value_counts()
            report = {
                "main_star_level": k,
                "task_references": len(rows), "repos": int(rows.repo_name.nunique()),
                "share_of_refs_in_top10_repos": round(float(top.head(10).sum() / len(rows)), 4),
                "action_mix": rows.action.value_counts().to_dict(),
                "loc_mix": rows["loc"].value_counts().to_dict(),
                "exists_by_action_checked": {
                    f"{r.loc}|{r.action}|{'checked' if r.checked else 'unchecked'}":
                        {"n": int(r.n), "rate": r.rate, "boot": [r.boot_lo, r.boot_hi], "macro": r.macro}
                    for r in ct[ct.action.isin(["create", "update", "delete", "any"])].itertuples()},
            }
    hon, chg = pd.DataFrame(hon), pd.DataFrame(chg)
    hon.to_csv(OUT / f"rq2_honesty_{a.name}.csv", index=False)
    chg.to_csv(OUT / f"rq2_changes_{a.name}.csv", index=False)
    report["honesty"] = hon[(hon.stars == MAIN_STARS)].drop(columns="stars").to_dict("records")
    report["changes"] = chg[(chg.stars == MAIN_STARS)].drop(columns="stars").to_dict("records")
    (OUT / f"rq2_funnel_{a.name}.json").write_text(json.dumps(funnels, indent=2))
    (OUT / f"rq2_report_{a.name}.json").write_text(json.dumps(report, indent=2, default=float))

    for lbl, n, r in funnels[f"stars>={MAIN_STARS}"]:
        print(f"{n:>9,} {r:>6,}  {lbl}")
    show = ["loc", "metric", "n", "n_repos", "rate", "boot_lo", "boot_hi", "macro"]
    print(hon[hon.stars == MAIN_STARS][show].to_string(index=False))
    print(chg[chg.stars == MAIN_STARS][["metric", "n", "n_repos", "rate", "boot_lo", "boot_hi"]].to_string(index=False))


if __name__ == "__main__":
    main()
