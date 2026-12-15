"""Cause-specific Cox models for RQ1.

One model per competing event (spec dropout, project dormancy); the other event is
treated as censoring, which is the standard cause-specific hazard for competing risks.
Covariates are fixed at the start (first spec commit) so the outcome cannot shape them:

  tool                 reference: openspec (largest group)
  adoption             retrofit vs native (first spec within 14 days of repo creation)
  log1p(stars)         SpecMine census value (July 2026; Kiro: fetch date)
  log1p(pre_authors)   distinct human authors in the 90 days up to the start
  log1p(pre_dev)       human development commits in the 90 days before the start

Proportional hazards are checked with Schoenfeld-residual tests (lifelines); a
covariate that fails is reported, and the model is refit stratified on it.

Usage: python -m rq1.cox --name full [--gap 90] [--tag _strict]
"""
from __future__ import annotations

import argparse
import io
import json
from contextlib import redirect_stdout

import numpy as np
import pandas as pd
from lifelines import CoxPHFitter
from lifelines.statistics import proportional_hazard_test

from .common import OUT
from .survival import tool_groups

EVENTS = {1: "spec_dropout", 2: "project_dormant"}


def design(o: pd.DataFrame) -> pd.DataFrame:
    o = o[o.status == "ok"].copy()
    o["tool_g"] = tool_groups(o)
    X = pd.DataFrame({
        "days": o.days.clip(lower=0.5),          # day-0 events: Cox needs positive times
        "event": o.event.astype(int),
        "retrofit": (o.adoption == "retrofit").astype(int),
        "log_stars": np.log1p(o.stars.fillna(0)),
        "log_pre_authors": np.log1p(o.pre_authors),
        "log_pre_dev": np.log1p(o.pre_dev_commits),
    }, index=o.index)
    ref = "openspec" if "openspec" in set(o.tool_g) else o.tool_g.value_counts().index[0]
    for t in sorted(set(o.tool_g) - {ref}):
        X[f"tool_{t}"] = (o.tool_g == t).astype(int)
    X.attrs["ref_tool"] = ref
    return X


def fit(X: pd.DataFrame, ev: int, strata: list[str] | None = None) -> CoxPHFitter:
    d = X.assign(e=(X.event == ev).astype(int)).drop(columns="event")
    cph = CoxPHFitter(penalizer=0.0)
    cph.fit(d, duration_col="days", event_col="e", strata=strata)
    return cph


def ph_failures(cph: CoxPHFitter, X: pd.DataFrame, ev: int, alpha: float = 0.01) -> pd.DataFrame:
    d = X.assign(e=(X.event == ev).astype(int)).drop(columns="event")
    t = proportional_hazard_test(cph, d, time_transform="rank").summary
    return t[t.p < alpha]


def table(cph: CoxPHFitter, label: str) -> pd.DataFrame:
    s = cph.summary
    return pd.DataFrame({
        "model": label, "covariate": s.index,
        "HR": s["exp(coef)"].round(3),
        "HR_lo95": s["exp(coef) lower 95%"].round(3),
        "HR_hi95": s["exp(coef) upper 95%"].round(3),
        "p": s["p"].map(lambda p: float(f"{p:.3g}")),
    })


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="sample")
    ap.add_argument("--gap", type=int, default=90)
    ap.add_argument("--tag", default="", help="outcome-file suffix from survival.py, e.g. _strict")
    a = ap.parse_args()
    tag = f"{a.name}{a.tag}_G{a.gap}"
    X = design(pd.read_parquet(OUT / f"outcomes_{tag}.parquet"))
    print(f"n = {len(X)}, reference tool = {X.attrs['ref_tool']}")

    tables, notes = [], {"n": len(X), "ref_tool": X.attrs["ref_tool"],
                         "events": X.event.value_counts().to_dict()}
    for ev, name in EVENTS.items():
        cph = fit(X, ev)
        bad = ph_failures(cph, X, ev)
        tables.append(table(cph, name))
        notes[name] = {"concordance": round(cph.concordance_index_, 3),
                       "ph_violations_p<0.01": bad.index.tolist()}
        print(f"\n--- cause-specific Cox: {name} (events = {(X.event == ev).sum()}) ---")
        print(tables[-1].to_string(index=False))
        print(f"concordance {cph.concordance_index_:.3f}; PH violations (p < 0.01): {bad.index.tolist() or 'none'}")
        # Refit stratified on binary covariates that violate PH; continuous ones are reported.
        strat = [c for c in bad.index if X[c].nunique() == 2]
        if strat:
            buf = io.StringIO()
            with redirect_stdout(buf):
                cph_s = fit(X, ev, strata=strat)
            tables.append(table(cph_s, f"{name}_stratified_on_{'+'.join(strat)}"))
            print(f"refit stratified on {strat}:")
            print(tables[-1].to_string(index=False))

    out = pd.concat(tables, ignore_index=True)
    out.to_csv(OUT / f"cox_{tag}.csv", index=False)
    (OUT / f"cox_{tag}.json").write_text(json.dumps(notes, indent=2, default=str))
    print(f"-> {OUT / f'cox_{tag}.csv'}")


if __name__ == "__main__":
    main()
