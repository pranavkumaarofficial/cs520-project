"""RQ2 significance tests: does file existence differ between checked and unchecked tasks?

For each (location, action): difference in existence rate (checked minus unchecked), a
95% cluster-bootstrap interval that resamples repositories (both groups together, so
the within-repo pairing is kept), a chi-square test of independence (assumes independent
references, so it is optimistic), and Cohen's h as effect size.

Output: out/rq2_tests_<name>.csv  (main star level, >= 10)
Usage: python -m rq2.stats --name full
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

from .analyze import ref_funnel
from .common import MAIN_STARS, OUT

B, SEED = 2000, 520


def boot_diff(d: pd.DataFrame, rng) -> tuple[float, float]:
    g = d.groupby(["repo_name", "checked"]).exists.agg(["sum", "size"]).unstack(fill_value=0)
    k1, n1 = g[("sum", True)].values, g[("size", True)].values
    k0, n0 = g[("sum", False)].values, g[("size", False)].values
    idx = rng.integers(0, len(g), size=(B, len(g)))
    with np.errstate(invalid="ignore", divide="ignore"):
        diff = k1[idx].sum(1) / n1[idx].sum(1) - k0[idx].sum(1) / n0[idx].sum(1)
    diff = diff[~np.isnan(diff)]
    return round(float(np.quantile(diff, 0.025)), 4), round(float(np.quantile(diff, 0.975)), 4)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="full")
    a = ap.parse_args()
    rng = np.random.default_rng(SEED)
    rows, _ = ref_funnel(pd.read_parquet(OUT / f"rq2_refs_{a.name}.parquet"), MAIN_STARS)
    out = []
    for loc in ["all", "archived", "active"]:
        for act in ["create", "update", "delete"]:
            d = rows[rows.action == act] if loc == "all" else rows[(rows.action == act) & (rows["loc"] == loc)]
            c, u = d[d.checked], d[~d.checked]
            if len(c) < 5 or len(u) < 5:
                continue
            p1, p0 = c.exists.mean(), u.exists.mean()
            tab = [[c.exists.sum(), (~c.exists).sum()], [u.exists.sum(), (~u.exists).sum()]]
            chi2, p, _, _ = chi2_contingency(tab)
            lo, hi = boot_diff(d, rng)
            out.append({"loc": loc, "action": act, "n_checked": len(c), "n_unchecked": len(u),
                        "n_repos": d.repo_name.nunique(), "rate_checked": round(p1, 4),
                        "rate_unchecked": round(p0, 4), "diff": round(p1 - p0, 4),
                        "boot_lo": lo, "boot_hi": hi, "chi2": round(chi2, 1), "p_chi2": p,
                        "cohens_h": round(2 * np.arcsin(np.sqrt(p1)) - 2 * np.arcsin(np.sqrt(p0)), 3)})
    df = pd.DataFrame(out)
    df.to_csv(OUT / f"rq2_tests_{a.name}.csv", index=False)
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
