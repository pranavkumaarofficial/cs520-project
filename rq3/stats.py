"""RQ3 significance tests (main cohort: SDD tools, >= 10 stars, full SpecMine).

1. Does removing tool text change the rate?  Per group: raw minus stripped rate (strict flag),
   cluster-bootstrap 95% CI, and an exact McNemar test on the spec-level discordant pairs
   (flagged raw only vs stripped only; the second count is 0 by construction because stripping
   only removes lines). The McNemar p treats specs as independent, so it is optimistic; the
   bootstrap interval resamples repositories and is the one to quote.
2. Do tools differ after stripping?  Residual strict rate of one group minus another, repository-
   cluster bootstrap CI (each group resampled on its own), a two-sided permutation test that
   shuffles group labels across repository clusters, and Cohen's h.
3. Is the Spec Kit residual mostly open clarification markers?  Share by family.

Output: out/rq3_tests_<name>.csv (paired), out/rq3_contrasts_<name>.csv (between groups)
Usage: python -m rq3.stats --name full
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd
from scipy.stats import binomtest

from .common import BOOT, MAIN_STARS, OUT, SEED

PERM = 10000
GROUPS = {   # label -> (spec_tool, spec_role or None)
    "OpenSpec / living": ("openspec", "living"),
    "OpenSpec / archived": ("openspec", "archived"),
    "OpenSpec / all": ("openspec", None),
    "Spec Kit / feature": ("speckit", "feature"),
    "Generic specs/": ("specs_generic", None),
}
CONTRASTS = [("OpenSpec / living", "Spec Kit / feature"), ("OpenSpec / all", "Spec Kit / feature"),
             ("Spec Kit / feature", "Generic specs/"), ("OpenSpec / living", "OpenSpec / archived")]


def pick(df, tool, role):
    d = df[df.spec_tool == tool]
    return d if role is None else d[d.spec_role == role]


def clusters(d, col):
    g = d.groupby("repo_name")[col].agg(["sum", "size"])
    return g["sum"].values.astype(float), g["size"].values.astype(float)


def boot_paired(d, rng):
    k1, n = clusters(d, "raw_strict"); k0, _ = clusters(d, "strip_strict")
    idx = rng.integers(0, len(n), (BOOT, len(n)))
    diff = (k1[idx].sum(1) - k0[idx].sum(1)) / n[idx].sum(1)
    return np.quantile(diff, [0.025, 0.975])


def cohens_h(p1, p0):
    return 2 * np.arcsin(np.sqrt(p1)) - 2 * np.arcsin(np.sqrt(p0))


def contrast(da, db, col, rng):
    ka, na = clusters(da, col); kb, nb = clusters(db, col)
    obs = ka.sum() / na.sum() - kb.sum() / nb.sum()
    ia = rng.integers(0, len(na), (BOOT, len(na))); ib = rng.integers(0, len(nb), (BOOT, len(nb)))
    bs = ka[ia].sum(1) / na[ia].sum(1) - kb[ib].sum(1) / nb[ib].sum(1)
    k, n = np.concatenate([ka, kb]), np.concatenate([na, nb])
    perm = np.empty(PERM)
    for i in range(PERM):
        s = rng.permutation(len(n)); a = s[:len(na)]; b = s[len(na):]
        perm[i] = k[a].sum() / n[a].sum() - k[b].sum() / n[b].sum()
    p = (1 + (np.abs(perm) >= abs(obs) - 1e-12).sum()) / (PERM + 1)
    return obs, *np.quantile(bs, [0.025, 0.975]), p, ka.sum() / na.sum(), kb.sum() / nb.sum()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="full")
    ap.add_argument("--stars", type=int, default=MAIN_STARS)
    a = ap.parse_args()
    rng = np.random.default_rng(SEED)
    fl = pd.read_parquet(OUT / f"rq3_{a.name}_flags.parquet")
    df = fl[fl.sdd & (fl.repo_stars.fillna(0) >= a.stars)]

    rows = []
    for lab, (tool, role) in GROUPS.items():
        d = pick(df, tool, role)
        b, c = int((d.raw_strict & ~d.strip_strict).sum()), int((~d.raw_strict & d.strip_strict).sum())
        lo, hi = boot_paired(d, rng)
        rows.append({"group": lab, "n_specs": len(d), "n_repos": d.repo_name.nunique(),
                     "raw": round(d.raw_strict.mean(), 4), "stripped": round(d.strip_strict.mean(), 4),
                     "diff": round(d.raw_strict.mean() - d.strip_strict.mean(), 4),
                     "boot_lo": round(lo, 4), "boot_hi": round(hi, 4),
                     "raw_only": b, "stripped_only": c,
                     "p_mcnemar": binomtest(b, b + c, 0.5).pvalue if b + c else 1.0})
    paired = pd.DataFrame(rows)
    paired.to_csv(OUT / f"rq3_tests_{a.name}.csv", index=False)

    rows = []
    for ga, gb in CONTRASTS:
        da, db = pick(df, *GROUPS[ga]), pick(df, *GROUPS[gb])
        for col, lab in [("raw_strict", "raw"), ("strip_strict", "stripped")]:
            diff, lo, hi, p, ra, rb = contrast(da, db, col, rng)
            rows.append({"a": ga, "b": gb, "measure": lab, "rate_a": round(ra, 4), "rate_b": round(rb, 4),
                         "diff": round(diff, 4), "boot_lo": round(lo, 4), "boot_hi": round(hi, 4),
                         "p_perm": p, "cohens_h": round(cohens_h(ra, rb), 3),
                         "repos_a": da.repo_name.nunique(), "repos_b": db.repo_name.nunique()})
    con = pd.DataFrame(rows)
    con.to_csv(OUT / f"rq3_contrasts_{a.name}.csv", index=False)

    sk = pick(df, "speckit", "feature")
    fam = sk[sk.strip_strict][["fam_placeholder", "fam_todo", "fam_clarif"]].mean().round(3)
    pd.set_option("display.width", 250)
    print(paired.to_string(index=False)); print(); print(con.to_string(index=False))
    print("\nSpec Kit feature, residual flagged specs by family (share):", fam.to_dict())
    print("Spec Kit feature, all specs clarification rate:", round(sk.fam_clarif.mean(), 4))


if __name__ == "__main__":
    main()
