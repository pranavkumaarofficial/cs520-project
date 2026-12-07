"""RQ2 validation.

1. `--draw`: 100 random "checked but missing" task references (checked create/update
   tasks whose named file is absent at the anchor commit), at most 3 per repo, plus a
   60-reference sample (15 per action) to check the action tagger. Written to
   out/rq2_validation_<name>.csv and out/rq2_actioncheck_<name>.csv. Existing files are
   never overwritten (they hold manual labels) unless --force.
2. `--github`: optional helper columns from the GitHub API (needs GITHUB_TOKEN): whether
   the path exists at the anchor and at HEAD, and same-name files elsewhere at the anchor.
3. `--score`: precision of the labelled samples -> out/rq2_validation_summary_<name>.json.

Labels for rq2_validation (column `label`):
  confirmed      the task is checked, and the named file is not in the repo at the anchor
                 commit under that path or an obvious variant: the check is not backed by
                 the file it names
  created_later  file appears after the anchor commit (timing, not a false check)
  moved          file exists at the anchor under another directory or name
  not_a_file     the reference is not a repo file (placeholder, other repo, URL, package path)
  untracked      generated or git-ignored file, so it can never be in the tree
  other          anything else (explain in `notes`)
Precision = confirmed / labelled.

Usage: python -m rq2.validate --name full --draw [--github] | --score
"""
from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import PurePosixPath

import pandas as pd

from .analyze import ref_funnel, wilson
from .common import MAIN_STARS, OUT

SEED = 520
LABELS = ["confirmed", "created_later", "moved", "not_a_file", "untracked", "other"]


def links(df: pd.DataFrame) -> pd.DataFrame:
    gh = "https://github.com/" + df.repo_name
    df["tasks_at_anchor"] = gh + "/blob/" + df.anchor_sha + "/" + df.artifact_path
    df["file_at_anchor"] = gh + "/blob/" + df.anchor_sha + "/" + df.code_path
    df["tree_at_anchor"] = gh + "/tree/" + df.anchor_sha
    df["file_at_head"] = gh + "/blob/HEAD/" + df.code_path
    df["search"] = "https://github.com/search?type=code&q=" + (
        "repo:" + df.repo_name + " path:" + df.code_path.map(lambda p: PurePosixPath(p).name)
    ).map(urllib.parse.quote)
    return df


def draw(name: str, force: bool) -> None:
    refs = pd.read_parquet(OUT / f"rq2_refs_{name}.parquet")
    rows, _ = ref_funnel(refs, MAIN_STARS)
    cols = ["repo_name", "stars", "loc", "artifact_path", "action", "checked", "code_path", "resolved_path",
            "anchor_sha", "task_text"]

    path = OUT / f"rq2_validation_{name}.csv"
    if path.exists() and not force:
        print(f"keep existing {path} (use --force to redraw)")
    else:
        pool = rows[rows.checked & rows.action.isin(["create", "update"]) & ~rows.exists]
        pool = pool.sample(frac=1, random_state=SEED).groupby("repo_name").head(3)
        s = pool.head(100)[cols].reset_index(drop=True)
        s.insert(0, "case_id", [f"V{i + 1:03d}" for i in range(len(s))])
        s = links(s)
        s["label"], s["notes"] = "", ""
        s.to_csv(path, index=False)
        print(f"{len(s)} cases from {s.repo_name.nunique()} repos (pool {len(pool):,}) -> {path}")

    path = OUT / f"rq2_actioncheck_{name}.csv"
    if path.exists() and not force:
        print(f"keep existing {path}")
    else:
        s = pd.concat([rows[rows.action == a].sample(min(15, (rows.action == a).sum()), random_state=SEED)
                       for a in ["create", "update", "delete", "mention"]])[cols].reset_index(drop=True)
        s.insert(0, "case_id", [f"A{i + 1:03d}" for i in range(len(s))])
        s["tag_ok"], s["correct_action"] = "", ""   # tag_ok: y/n; if n, the right tag
        s.to_csv(path, index=False)
        print(f"{len(s)} action-tag cases -> {path}")


def _get(url: str, token: str):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}",
                                               "Accept": "application/vnd.github+json",
                                               "X-GitHub-Api-Version": "2022-11-28"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (404, 409, 422):
                return None
            if e.code in (403, 429):
                reset = int(e.headers.get("X-RateLimit-Reset", time.time() + 60))
                time.sleep(max(5, reset - time.time() + 2))
                continue
            time.sleep(2 ** attempt)
        except urllib.error.URLError:
            time.sleep(2 ** attempt)
    return None


def github(name: str) -> None:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("set GITHUB_TOKEN (a fine-grained token with public read access is enough)")
    path = OUT / f"rq2_validation_{name}.csv"
    v = pd.read_csv(path, dtype=str, keep_default_na=False)
    trees: dict[tuple[str, str], list[str] | None] = {}

    def tree(repo, ref):
        if (repo, ref) not in trees:
            t = _get(f"https://api.github.com/repos/{repo}/git/trees/{ref}?recursive=1", token)
            trees[(repo, ref)] = None if t is None else [x["path"] for x in t.get("tree", []) if x["type"] == "blob"]
        return trees[(repo, ref)]

    def where(paths, code_path):
        if paths is None:
            return "unavailable", ""
        if code_path in paths:
            return "exact", code_path
        suf = [p for p in paths if p.endswith("/" + code_path)]
        if suf:
            return "suffix", suf[0]
        base = PurePosixPath(code_path).name
        same = [p for p in paths if PurePosixPath(p).name == base]
        return ("same_name_elsewhere" if same else "absent"), "; ".join(same[:3])

    for i, r in v.iterrows():
        v.loc[i, "gh_at_anchor"], v.loc[i, "gh_anchor_match"] = where(tree(r.repo_name, r.anchor_sha), r.code_path)
        v.loc[i, "gh_at_head"], v.loc[i, "gh_head_match"] = where(tree(r.repo_name, "HEAD"), r.code_path)
    v.to_csv(path, index=False)
    print(v.gh_at_anchor.value_counts().to_string(), "\n", v.gh_at_head.value_counts().to_string())


def _raw_exists(repo: str, ref: str, path: str) -> str:
    url = f"https://raw.githubusercontent.com/{repo}/{ref}/{urllib.parse.quote(path)}"
    req = urllib.request.Request(url, method="HEAD")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30):
                return "yes"
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return "no"
            time.sleep(2 ** attempt)
        except urllib.error.URLError:
            time.sleep(2 ** attempt)
    return "unknown"


def precheck(name: str) -> None:
    """No token needed: does the exact path exist at the anchor commit and at HEAD?"""
    path = OUT / f"rq2_validation_{name}.csv"
    v = pd.read_csv(path, dtype=str, keep_default_na=False)
    for i, r in v.iterrows():
        v.loc[i, "exists_at_anchor_now"] = _raw_exists(r.repo_name, r.anchor_sha, r.code_path)
        v.loc[i, "exists_at_head_now"] = _raw_exists(r.repo_name, "HEAD", r.code_path)
        a, h = v.loc[i, "exists_at_anchor_now"], v.loc[i, "exists_at_head_now"]
        v.loc[i, "hint"] = (
            "file IS at anchor: SpecMine missed it -> probably 'other'" if a == "yes" else
            "missing at anchor, present today -> check its history: 'created_later'?" if h == "yes" else
            "missing at anchor and today -> look for it under another path ('moved') or 'confirmed'" if a == "no" else
            "repo unavailable (deleted/private?) -> 'other', note it")
    try:
        v.to_csv(path, index=False)
    except PermissionError:   # file open in Excel
        path = path.with_name(path.stem + "_prechecked.csv")
        v.to_csv(path, index=False)
    print(f"-> {path}")
    print(v.hint.value_counts().to_string())


RERATE_COLS = ["case_id", "repo_name", "loc", "action", "code_path", "task_text", "anchor_date",
               "link_task_list", "link_repo_at_anchor", "link_file_at_anchor", "link_file_history",
               "link_file_today"]


def rerate_draw(name: str, n: int = 20, force: bool = False) -> None:
    """Blind sheet for a second rater: 20 random cases, no first-rater labels or evidence."""
    out = OUT / f"rq2_rerate_{name}.csv"
    if out.exists() and not force:
        print(f"keep existing {out} (use --force to redraw)")
        return
    v = pd.read_csv(OUT / f"rq2_validation_{name}.csv", dtype=str, keep_default_na=False)
    s = v.sample(n, random_state=2027).sort_values("case_id").copy()
    gh = "https://github.com/" + s.repo_name
    s["anchor_date"] = s.get("ev_anchor_date", "").str[:10]
    s["link_task_list"] = s.tasks_at_anchor
    s["link_repo_at_anchor"] = gh + "/tree/" + s.anchor_sha
    s["link_file_at_anchor"] = s.file_at_anchor
    s["link_file_history"] = gh + "/commits/HEAD/" + s.code_path
    s["link_file_today"] = s.file_at_head
    s = s[RERATE_COLS].copy()
    s["label"], s["notes"], s["rater"] = "", "", ""
    s.to_csv(out, index=False)
    print(f"{len(s)} cases -> {out}")


def kappa(a: pd.Series, b: pd.Series) -> float:
    po = float((a == b).mean())
    pe = sum(float((a == c).mean()) * float((b == c).mean()) for c in set(a) | set(b))
    return round((po - pe) / (1 - pe), 4) if pe < 1 else 1.0


def agreement(name: str) -> None:
    r = pd.read_csv(OUT / f"rq2_rerate_{name}.csv", dtype=str, keep_default_na=False)
    r = r[r.label.str.strip() != ""]
    bad = sorted(set(r.label.str.strip()) - set(LABELS))
    if bad:
        raise SystemExit(f"unknown labels {bad}; use {LABELS}")
    v = pd.read_csv(OUT / f"rq2_validation_{name}.csv", dtype=str, keep_default_na=False)
    m = r[["case_id", "label"]].merge(v[["case_id", "label"]], on="case_id", suffixes=("_rater2", "_rater1"))
    a, b = m.label_rater2.str.strip(), m.label_rater1.str.strip()
    res = {"n": len(m),
           "agreement_6_labels": round(float((a == b).mean()), 4), "kappa_6_labels": kappa(a, b),
           "agreement_confirmed_vs_not": round(float(((a == "confirmed") == (b == "confirmed")).mean()), 4),
           "kappa_confirmed_vs_not": kappa(a == "confirmed", b == "confirmed"),
           "disagreements": m[a != b].to_dict("records")}
    (OUT / f"rq2_rerate_summary_{name}.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))


def score(name: str) -> None:
    out = {}
    v = pd.read_csv(OUT / f"rq2_validation_{name}.csv", dtype=str, keep_default_na=False)
    lab = v[v.label.str.strip() != ""]
    bad = sorted(set(lab.label) - set(LABELS))
    if bad:
        raise SystemExit(f"unknown labels {bad}; use {LABELS}")
    k, n = int((lab.label == "confirmed").sum()), len(lab)
    out["checked_but_missing"] = {"labelled": n, "of": len(v), "confirmed": k,
                                  "precision": round(k / n, 4) if n else None, "wilson95": wilson(k, n),
                                  "labels": lab.label.value_counts().to_dict(),
                                  "by_action": lab.groupby("action").label.apply(
                                      lambda s: round(float((s == "confirmed").mean()), 4)).to_dict(),
                                  "by_loc": lab.groupby("loc").label.apply(
                                      lambda s: f"{int((s == 'confirmed').sum())}/{len(s)}").to_dict()}
    # cases whose repo or anchor commit can no longer be inspected
    gone = lab.notes.str.contains("could not be cloned|no longer in the repository", regex=True)
    k2, n2 = int((lab[~gone].label == "confirmed").sum()), int((~gone).sum())
    out["checked_but_missing"]["precision_inspectable"] = {
        "n": n2, "precision": round(k2 / n2, 4) if n2 else None, "wilson95": wilson(k2, n2)}
    a = pd.read_csv(OUT / f"rq2_actioncheck_{name}.csv", dtype=str, keep_default_na=False)
    a = a[a.tag_ok.str.strip().str.lower().isin(["y", "n"])]
    if len(a):
        a["ok"] = a.tag_ok.str.strip().str.lower() == "y"
        out["action_tag"] = {"labelled": len(a), "accuracy": round(float(a.ok.mean()), 4),
                             "precision_by_tag": a.groupby("action").ok.mean().round(4).to_dict(),
                             "confusions": a[~a.ok].groupby(["action", "correct_action"]).size()
                             .rename("n").reset_index().to_dict("records")}
    (OUT / f"rq2_validation_summary_{name}.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="sample")
    ap.add_argument("--draw", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--github", action="store_true")
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--precheck", action="store_true")
    ap.add_argument("--rerate-draw", action="store_true", help="blind 20-case sheet for a second rater")
    ap.add_argument("--agreement", action="store_true", help="compare second-rater labels with the first")
    a = ap.parse_args()
    if a.rerate_draw:
        rerate_draw(a.name, force=a.force)
    if a.agreement:
        agreement(a.name)
    if a.precheck:
        precheck(a.name)
    if a.draw:
        draw(a.name, a.force)
    if a.github:
        github(a.name)
    if a.score:
        score(a.name)


if __name__ == "__main__":
    main()
