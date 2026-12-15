"""RQ3 final pipeline: unfinished-spec markers, with and without tool-generated text.

Works on the 500-repo sample or the full SpecMine release (same layout):
    <DATA>/data/spec_files.parquet, spec_content_features.parquet [, kiro_*.parquet]
    <DATA>/specs.jsonl.gz [, kiro_specs.jsonl.gz]

Usage: python -m rq3.flags --name full [--stars 10]     (or --name sample --stars 0)
Writes out/rq3_<name>_{main,by_tool,overall,sensitivity,catalogue,funnel}.* and the per-spec
table out/rq3_<name>_flags.parquet (gitignored, regenerated).

Two flag definitions are reported:
  broad  v1 definition: TBD/TBA/TODO/FIXME/XXX, NEEDS CLARIFICATION, template tokens.
  strict v2 definition after manual validation found that XXX, quoted words,
         negations ("no TODO found") and tool tags (@MX:TODO) are mostly false positives.
Each is computed raw and after removing tool-generated lines.
"""
import argparse, collections, gzip, json, re, sys
from pathlib import Path
import numpy as np, pandas as pd

from .common import BOOT, MAIN_STARS, OUT, SEED, STAR_LEVELS, data_dir

ap = argparse.ArgumentParser()
ap.add_argument("--name", default="full", help="full | sample")
ap.add_argument("--data", help="override the data folder")
ap.add_argument("--stars", type=int, default=MAIN_STARS)
ap.add_argument("--min-group", type=int, default=30)
ap.add_argument("--boot", type=int, default=BOOT)
a = ap.parse_args()
D, R = data_dir(a.name, a.data), OUT; R.mkdir(parents=True, exist_ok=True)

TOKENS = r"\[(?:FEATURE NAME|DATE|Brief Title|Entity \d|Add more|Describe|Explain|initial state|action|expected outcome|boundary condition|error scenario)[^\]]*\]"
BROAD = re.compile(r"\b(?:TBD|TBA|TODO|FIXME|XXX)\b|(?i:NEEDS CLARIFICATION|to be determined|lorem ipsum)|" + TOKENS)
STRICT_PH = re.compile(r"\b(?:TBD|TBA)\b|(?i:to be determined|lorem ipsum)|" + TOKENS)
# TODO/FIXME only as a marker (TODO: / TODO( / [TODO] / line-initial), never a mention such as
# "TODO comments", "TODO.md", "context.TODO()"; NEEDS CLARIFICATION only upper-case.
STRICT_TODO = re.compile(r"(?<![\w./])(?:TODO|FIXME)\s*[:(\]]|^\W*(?:TODO|FIXME)\b|\[\s*(?:TODO|FIXME)")
STRICT_CL = re.compile(r"NEEDS CLARIFICATION")
CODESPAN = re.compile(r"`[^`\n]*`")
QUOTED = re.compile(r'"[^"\n]*"|“[^”\n]*”|「[^」\n]*」')
NEGATED = re.compile(r"(?i)\b(?:no|without|zero|0|avoid)\b[^.|]{0,25}\b(?:TODO|FIXME|TBD|NEEDS CLARIFICATION)\b|\bTODO/FIXME\b|@\w+:TODO|\bmarkers?\b|TBD references")
PURPOSE = re.compile(r"^TBD\s*[-—–]\s*.*\bUpdate Purpose\b", re.I)   # OpenSpec auto-written Purpose line and its variants
HEADING = re.compile(r"^#+\s*\[NEEDS CLARIFICATION\]\s*$")
norm = lambda l: re.sub(r"\s+", " ", l.strip())


def strict_hit(line):
    if NEGATED.search(line):
        return False
    s = QUOTED.sub("", line)
    return bool(STRICT_PH.search(s) or STRICT_TODO.search(CODESPAN.sub("", s)) or STRICT_CL.search(s))


def marker_lines(text):
    out, fence = [], False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            fence = not fence; continue
        if fence: continue
        if BROAD.search(line):
            out.append((norm(line), strict_hit(line)))
    return out


def stream(path, key):
    with gzip.open(path, "rt") as f:
        for l in f:
            d = json.loads(l)
            yield d[key], marker_lines(d["content"])


# ---- metadata + cohort filters -------------------------------------------------
sf = pd.read_parquet(D / "data/spec_files.parquet", columns=[
    "file_url_sha16", "repo_name", "file_path", "spec_tool", "spec_role",
    "repo_stars", "repo_fork", "repo_archived", "repo_is_template"])
sf["source"] = "broad"
frames = [sf.rename(columns={"file_url_sha16": "key"})]
ml = {}
for k, m in stream(D / "specs.jsonl.gz", "file_url_sha16"): ml[k] = m
kiro_path = D / "kiro_specs.jsonl.gz"
if kiro_path.exists() and (D / "data/kiro_repos.parquet").exists():
    kf = pd.read_parquet(D / "data/kiro_files.parquet", columns=["id", "repo_name", "file_path", "kind"])
    kr = pd.read_parquet(D / "data/kiro_repos.parquet", columns=["repo_name", "repo_stars", "repo_fork", "repo_archived", "repo_is_template"])
    kf = kf.merge(kr, on="repo_name", how="left")
    kf = kf[~kf.repo_name.isin(sf.repo_name)]          # broad census wins on overlap (as in RQ1)
    kf["key"] = "kiro:" + kf.id.astype(str); kf["spec_tool"] = "kiro"; kf["spec_role"] = kf.kind; kf["source"] = "kiro"
    frames.append(kf[["key", "repo_name", "file_path", "spec_tool", "spec_role", "repo_stars", "repo_fork", "repo_archived", "repo_is_template", "source"]])
    for k, m in stream(kiro_path, "kiro_file_id"): ml["kiro:" + str(k)] = m
meta = pd.concat(frames, ignore_index=True)
cf = pd.read_parquet(D / "data/spec_content_features.parquet", columns=["file_url_sha16", "is_tiny", "has_open_questions"]).rename(columns={"file_url_sha16": "key"})
meta = meta.merge(cf, on="key", how="left")
funnel = [("all spec files in dataset", len(meta))]
meta = meta[meta.key.isin(ml.keys())]; funnel.append(("with text available", len(meta)))
for lab, mk in [("not a fork", ~meta.repo_fork.fillna(0).astype(bool)),
                ("not archived", ~meta.repo_archived.fillna(0).astype(bool)),
                ("not a template repo", ~meta.repo_is_template.fillna(0).astype(bool)),
                ("not tiny/placeholder-only", ~meta.is_tiny.fillna(0).astype(bool))]:
    meta = meta[mk.reindex(meta.index)]; funnel.append((lab, len(meta)))
meta["sdd"] = ~meta.spec_tool.isin(["adhoc_other", "docs_embedded", "root_bare"])
meta["spec_role"] = meta.spec_role.fillna("na")

# ---- tool-generated catalogue (data-driven + OpenSpec Purpose) ------------------
repo_of = dict(zip(meta.key, meta.repo_name))
ls, lr = collections.defaultdict(set), collections.defaultdict(set)
for k, lines in ml.items():
    if k not in repo_of: continue
    for ln in {x for x, _ in lines}:
        ls[ln].add(k); lr[ln].add(repo_of[k])
catalogue = {ln for ln in ls if len(ls[ln]) >= 5 and len(lr[ln]) >= 3}
is_tool = lambda ln: bool(PURPOSE.match(ln)) or bool(HEADING.match(ln)) or ln in catalogue

recs = []
for k in meta.key:
    L = ml[k]
    hb = [x for x, _ in L if not is_tool(x)]
    hs = [x for x, s in L if s and not is_tool(x)]
    recs.append((k, len(L) > 0, len(hb) > 0, any(s for _, s in L), len(hs) > 0,
                 any(STRICT_PH.search(QUOTED.sub("", x)) for x in hs), any(STRICT_TODO.search(CODESPAN.sub("", QUOTED.sub("", x))) for x in hs),
                 any(STRICT_CL.search(x) for x in hs), "|||".join(hs[:5]), "|||".join(x for x, _ in L if is_tool(x))[:300], "|||".join(hb[:4])[:500]))
fl = pd.DataFrame(recs, columns=["key", "raw_broad", "strip_broad", "raw_strict", "strip_strict",
                                 "fam_placeholder", "fam_todo", "fam_clarif", "human_lines", "tool_lines", "broad_lines"]).merge(meta, on="key")
fl.to_parquet(R / f"rq3_{a.name}_flags.parquet", index=False)
pd.DataFrame(sorted(catalogue), columns=["tool_line"]).assign(n_specs=lambda d: d.tool_line.map(lambda x: len(ls[x])), n_repos=lambda d: d.tool_line.map(lambda x: len(lr[x]))).sort_values("n_specs", ascending=False).to_csv(R / f"rq3_{a.name}_catalogue.csv", index=False)

# ---- rates with repo-cluster bootstrap CIs ---------------------------------------
rng = np.random.default_rng(SEED)
COLS = ["raw_broad", "strip_broad", "raw_strict", "strip_strict", "fam_placeholder", "fam_todo", "fam_clarif"]


def rates(g):
    by = g.groupby("repo_name")[COLS].sum(); n = g.groupby("repo_name").size().values; m = len(by)
    X = by.values.astype(float); tot = n.sum(); pt = X.sum(0) / tot
    idx = rng.integers(0, m, (a.boot, m))
    bs = np.stack([X[i].sum(0) / n[i].sum() for i in idx])
    lo, hi = np.percentile(bs, 2.5, 0), np.percentile(bs, 97.5, 0)
    row = dict(n=int(tot), repos=m)
    for j, c in enumerate(COLS): row[c], row[c + "_lo"], row[c + "_hi"] = pt[j], lo[j], hi[j]
    return row


def table(df, by):
    rows = []
    for key, g in df.groupby(by):
        if len(g) < a.min_group: continue
        r = rates(g); r.update(dict(zip(by, key if isinstance(key, tuple) else (key,)))); rows.append(r)
    return pd.DataFrame(rows)


main = fl[fl.sdd & (fl.repo_stars.fillna(0) >= a.stars)]
funnel += [("SDD workflow tool (drop path buckets)", int(fl.sdd.sum())), (f"stars >= {a.stars}", len(main))]
table(main, ["spec_tool", "spec_role"]).to_csv(R / f"rq3_{a.name}_main.csv", index=False)
table(main, ["spec_tool"]).to_csv(R / f"rq3_{a.name}_by_tool.csv", index=False)
table(main.assign(all="all"), ["all"]).to_csv(R / f"rq3_{a.name}_overall.csv", index=False)
sens = []
for s in STAR_LEVELS:
    g = fl[fl.sdd & (fl.repo_stars.fillna(0) >= s)]
    t = table(g, ["spec_tool", "spec_role"]); t["min_stars"] = s; sens.append(t)
pd.concat(sens).to_csv(R / f"rq3_{a.name}_sensitivity.csv", index=False)
json.dump(funnel, open(R / f"rq3_{a.name}_funnel.json", "w"), indent=1)
for l, n in funnel: print(f"{n:>9,}  {l}")
print("catalogue size", len(catalogue))
m = pd.read_csv(R / f"rq3_{a.name}_main.csv")
pd.set_option("display.width", 250)
print((m[["spec_tool", "spec_role", "n", "repos"] + COLS[:4]].assign(**{c: (m[c] * 100).round(1) for c in COLS[:4]})).to_string(index=False))
