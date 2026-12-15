"""RQ3 validation: draw a held-out labelling sheet, then score the labels.

--draw  Draw 100 specs from the flags table for manual labelling. Rules were tuned on the 500-repo
        sample, so the draw excludes sample repositories. Strata: 50 flagged after stripping
        (strict), 25 flagged by the broad rule only (dropped by strict), 25 where stripping removed
        every flag. Writes out/rq3_validation_round<N>.csv with an empty `label` column; an existing
        file (it holds manual labels) is never overwritten.
--score Precision (Wilson 95% CI) per round and stratum from the labelled sheets, a Fisher exact
        test of round 1 vs round 2 residual precision, and the spot-check agreement.
        Writes out/rq3_validation_summary.csv.

Labels: residual_strict    -> human_unfinished | tool_text_missed | false_positive
        broad_only_dropped -> correctly_dropped | wrongly_dropped
        stripped_to_clean  -> tool_text_correct | uncertain
Usage: python -m rq3.validate --draw --round 3 --seed 522
       python -m rq3.validate --score
"""
from __future__ import annotations

import argparse
import math

import pandas as pd
from scipy.stats import fisher_exact

from .common import DATA, MAIN_STARS, OUT, SEED

CORRECT = {"residual_strict": "human_unfinished", "broad_only_dropped": "correctly_dropped",
           "stripped_to_clean": "tool_text_correct"}
ROUNDS = {1: "round1 (rules v2a, sample-repo draw, seed 520)",
          2: "round2 (final rules, held-out non-sample repos, seed 521)"}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def draw(name: str, rnd: int, seed: int) -> None:
    out = OUT / f"rq3_validation_round{rnd}.csv"
    if out.exists():
        raise SystemExit(f"{out} exists and holds manual labels; pick another --round")
    f = pd.read_parquet(OUT / f"rq3_{name}_flags.parquet")
    sample = set(open(DATA / "specmine-official" / "sample_repos.txt").read().split())
    f = f[f.sdd & ~f.repo_name.isin(sample) & (f.repo_stars.fillna(0) >= MAIN_STARS)]
    a = f[f.strip_strict].sample(50, random_state=seed).assign(group="residual_strict")
    b = f[f.strip_broad & ~f.strip_strict].sample(25, random_state=seed).assign(group="broad_only_dropped")
    c = f[f.raw_broad & ~f.strip_broad].sample(25, random_state=seed).assign(group="stripped_to_clean")
    v = pd.concat([a, b, c]).reset_index(drop=True)
    v.insert(0, "id", range(len(v)))
    v["label"] = ""
    v["note"] = ""
    v[["id", "group", "spec_tool", "spec_role", "repo_name", "file_path", "human_lines", "broad_lines",
       "tool_lines", "label", "note"]].to_csv(out, index=False)
    print(v.group.value_counts(), "->", out)


def score() -> None:
    rows, res = [], {}
    for r, lab in ROUNDS.items():
        d = pd.read_csv(OUT / f"rq3_validation_round{r}.csv")
        for g, ok in CORRECT.items():
            x = d[d.group == g]
            k, n = int((x.label == ok).sum()), len(x)
            lo, hi = wilson(k, n)
            rows.append({"round": lab, "group": g, "n": n, "correct": k, "precision": round(k / n, 3),
                         "lo": round(lo, 3), "hi": round(hi, 3)})
            if g == "residual_strict":
                res[r] = (k, n)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "rq3_validation_summary.csv", index=False)
    print(df.to_string(index=False))
    (k1, n1), (k2, n2) = res[1], res[2]
    odds, p = fisher_exact([[k1, n1 - k1], [k2, n2 - k2]])
    print(f"\nresidual precision round 1 {k1}/{n1} vs round 2 {k2}/{n2}: Fisher exact p = {p:.4f}, odds ratio {odds:.2f}")
    sc = pd.read_csv(OUT / "rq3_spotcheck.csv")
    print(f"spot-check (same labeller, consistency only): {sc.spot_check.str.startswith('agree').sum()}/{len(sc)} agree")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--draw", action="store_true")
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--name", default="full")
    ap.add_argument("--round", type=int, default=3)
    ap.add_argument("--seed", type=int, default=SEED)
    a = ap.parse_args()
    if a.draw:
        draw(a.name, a.round, a.seed)
    if a.score:
        score()
    if not (a.draw or a.score):
        ap.print_help()
