import pandas as pd, numpy as np, json, gzip, re, sys, collections
D, R = sys.argv[1], sys.argv[2]
df = pd.read_parquet(f"{R}/rq3_merged.parquet")
meta = df.set_index("file_url_sha16")[["repo_name","spec_tool","spec_role","file_url" if "file_url" in df else "file_path"]] if False else df.set_index("file_url_sha16")
MARK = re.compile(r"\b(?:TBD|TBA|TODO|FIXME|XXX)\b|(?i:NEEDS CLARIFICATION|to be determined|lorem ipsum)|\[(?:FEATURE NAME|DATE|Brief Title|Entity \d|Add more|Describe|Explain|initial state|action|expected outcome|boundary condition|error scenario)[^\]]*\]")
OPENSPEC_PURPOSE = re.compile(r"^TBD\s*-\s*(created by|synced from)\b.*Update Purpose after archive\.?$", re.I)
def norm(l):
    return re.sub(r"\s+"," ",l.strip())
specs = {}
with gzip.open(f"{D}/specs.jsonl.gz","rt") as f:
    for l in f:
        d = json.loads(l); specs[d["file_url_sha16"]] = d["content"]
# marker lines per spec (outside fenced code blocks)
def marker_lines(text):
    out, fence = [], False
    for line in text.splitlines():
        if line.strip().startswith("```"): fence = not fence; continue
        if fence: continue
        if MARK.search(line): out.append(norm(line))
    return out
ml = {k: marker_lines(v) for k, v in specs.items()}
# data-driven catalogue: marker lines recurring verbatim across >=3 repos and >=5 specs (Spec Kit/other templates)
line_specs = collections.defaultdict(set); line_repos = collections.defaultdict(set)
for k, lines in ml.items():
    if k not in meta.index: continue
    for ln in set(lines):
        line_specs[ln].add(k); line_repos[ln].add(meta.loc[k,"repo_name"])
catalogue = {ln for ln in line_specs if len(line_specs[ln])>=5 and len(line_repos[ln])>=3}
HEADING = re.compile(r"^#+\s*\[NEEDS CLARIFICATION\]\s*$")
def is_tool(ln): return bool(OPENSPEC_PURPOSE.match(ln)) or bool(HEADING.match(ln)) or ln in catalogue
recs = []
for k, lines in ml.items():
    if k not in meta.index: continue
    tool_l = [l for l in lines if is_tool(l)]
    human_l = [l for l in lines if not is_tool(l)]
    recs.append((k, len(lines)>0, len(human_l)>0, len(tool_l), len(human_l), "|||".join(human_l[:5]), "|||".join(tool_l[:3])))
r = pd.DataFrame(recs, columns=["file_url_sha16","raw","stripped","n_tool_lines","n_human_lines","human_lines","tool_lines"]).merge(
    df[["file_url_sha16","repo_name","file_path","spec_tool","spec_role"]], on="file_url_sha16")
def wilson(k,n,z=1.96):
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/d; return max(0,c-h), c+h
rows=[]
for (t,ro),g in r.groupby(["spec_tool","spec_role"]):
    n=len(g)
    if n<30: continue
    a,b=int(g.raw.sum()),int(g.stripped.sum()); la,ha=wilson(a,n); lb,hb=wilson(b,n)
    rows.append(dict(tool=t,role=ro,n=n,repos=g.repo_name.nunique(),raw=f"{100*a/n:.1f}% [{100*la:.1f},{100*ha:.1f}]",stripped=f"{100*b/n:.1f}% [{100*lb:.1f},{100*hb:.1f}]",share_removed=f"{100*(a-b)/a:.0f}%" if a else "-"))
out=pd.DataFrame(rows).sort_values("n",ascending=False)
pd.set_option("display.width",250); print(out.to_string(index=False))
out.to_csv(f"{R}/rq3_raw_vs_stripped.csv",index=False)
print("\ncatalogue size:",len(catalogue)); 
for ln in sorted(catalogue,key=lambda x:-len(line_specs[x]))[:8]: print(len(line_specs[ln]),len(line_repos[ln]),"|",ln[:100])
# validation sample: 15 fully stripped, 15 surviving, seeded
rng=np.random.default_rng(520)
fs=r[(r.raw)&(~r.stripped)]; sv=r[r.stripped]
samp=pd.concat([fs.sample(min(15,len(fs)),random_state=520).assign(group="stripped_to_clean"), sv.sample(min(15,len(sv)),random_state=520).assign(group="still_flagged")])
urls=pd.read_parquet(f"{D}/data/spec_files.parquet",columns=["file_url_sha16","file_url"])
samp=samp.merge(urls,on="file_url_sha16",how="left")
samp["your_label"]=""
samp[["group","spec_tool","spec_role","repo_name","file_path","file_url","tool_lines","human_lines","your_label"]].to_csv(f"{R}/rq3_validation_sample.csv",index=False)
r.drop(columns=["tool_lines","human_lines"]).to_parquet(f"{R}/rq3_flags.parquet")
print("\nflagged raw:",int(r.raw.sum()),"still flagged after strip:",int(r.stripped.sum()))
