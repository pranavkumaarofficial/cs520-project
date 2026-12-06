import pandas as pd, numpy as np, sys
from scipy.stats import norm
D = sys.argv[1]
sf = pd.read_parquet(f"{D}/spec_files.parquet", columns=["file_url_sha16","repo_name","file_path","spec_tool","spec_role"])
cf = pd.read_parquet(f"{D}/spec_content_features.parquet")
df = sf.merge(cf, on="file_url_sha16", how="inner")
df["f_placeholder"] = df.has_unfilled_placeholder > 0
df["f_todo"] = df.n_todo > 0
df["f_clarif"] = df.n_needs_clarification > 0
df["f_openq"] = df.has_open_questions > 0
df["f_any"] = df[["f_placeholder","f_todo","f_clarif","f_openq"]].any(axis=1)
def wilson(k, n, z=1.96):
    if n == 0: return (np.nan, np.nan)
    p = k/n; d = 1+z*z/n
    c = (p + z*z/(2*n))/d; h = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return (c-h, c+h)
rows = []
for (t, r), g in df.groupby(["spec_tool","spec_role"]):
    n = len(g)
    if n < 30: continue
    row = dict(tool=t, role=r, n=n, repos=g.repo_name.nunique())
    for f in ["f_placeholder","f_todo","f_clarif","f_openq","f_any"]:
        k = int(g[f].sum()); lo, hi = wilson(k, n)
        row[f] = f"{100*k/n:.1f}% [{100*lo:.1f},{100*hi:.1f}]"
    rows.append(row)
out = pd.DataFrame(rows).sort_values("n", ascending=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 20)
print(out.to_string(index=False))
out.to_csv(f"{sys.argv[2]}/rq3_raw_rates.csv", index=False)
df.to_parquet(f"{sys.argv[2]}/rq3_merged.parquet")
