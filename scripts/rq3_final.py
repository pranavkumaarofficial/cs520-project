import pandas as pd, numpy as np, gzip, json, re, collections
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R="results"
r=pd.read_parquet(f"{R}/rq3_flags.parquet")
rows=[("openspec","living"),("openspec","archived"),("openspec","change_proposal"),("speckit","feature")]
rng=np.random.default_rng(520); out=[]
for t,ro in rows:
    g=r[(r.spec_tool==t)&(r.spec_role==ro)]
    a=g.groupby("repo_name").agg(n=("raw","size"),raw=("raw","sum"),st=("stripped","sum"))
    n=a.n.values; k1=a.raw.values; k2=a.st.values; m=len(a)
    bs=[]
    for _ in range(5000):
        i=rng.integers(0,m,m); bs.append((k1[i].sum()/n[i].sum(), k2[i].sum()/n[i].sum()))
    bs=np.array(bs)
    out.append(dict(tool=t,role=ro,n=int(n.sum()),repos=m,raw=k1.sum()/n.sum(),raw_lo=np.percentile(bs[:,0],2.5),raw_hi=np.percentile(bs[:,0],97.5),
                    stripped=k2.sum()/n.sum(),str_lo=np.percentile(bs[:,1],2.5),str_hi=np.percentile(bs[:,1],97.5)))
o=pd.DataFrame(out); o.to_csv(f"{R}/rq3_cluster_ci.csv",index=False)
pd.set_option("display.width",200)
print((o.set_index(["tool","role"])[["n","repos"]].join((o.set_index(["tool","role"])[["raw","raw_lo","raw_hi","stripped","str_lo","str_hi"]]*100).round(1))).to_string())
lab=[f"{t}\n{ro}" for t,ro in rows]; x=np.arange(len(o)); w=.38
fig,ax=plt.subplots(figsize=(8,4.2))
for j,(c,lo,hi,name,col) in enumerate([("raw","raw_lo","raw_hi","Raw flags","#b0b7c3"),("stripped","str_lo","str_hi","After removing tool-generated text","#1f6feb")]):
    v=o[c]*100; ax.bar(x+(j-.5)*w,v,w,label=name,color=col,yerr=[v-o[lo]*100,o[hi]*100-v],capsize=3,error_kw=dict(lw=1))
    for xi,vi in zip(x+(j-.5)*w,v): ax.text(xi,vi+1.2,f"{vi:.1f}%",ha="center",fontsize=8)
ax.set_xticks(x); ax.set_xticklabels(lab); ax.set_ylabel("% of specs flagged unfinished"); ax.set_ylim(0,45)
ax.set_title("RQ3: unfinished-spec markers, raw vs tool text removed\n(500-repo sample, not representative; 95% CI by repo bootstrap)",fontsize=10)
ax.legend(frameon=False,fontsize=8); ax.spines[["top","right"]].set_visible(False); plt.tight_layout(); plt.savefig(f"{R}/rq3_raw_vs_stripped.png",dpi=200)
# spec kit config: what are the human lines?
sc=set(r[(r.spec_tool=="speckit")&(r.spec_role=="config")&(r.stripped)].file_url_sha16)
MARK=re.compile(r"\b(?:TBD|TBA|TODO|FIXME|XXX)\b|(?i:NEEDS CLARIFICATION|to be determined|lorem ipsum)")
C=collections.Counter()
for l in gzip.open("data/specmine-official/specs.jsonl.gz","rt"):
    d=json.loads(l)
    if d["file_url_sha16"] in sc:
        for line in d["content"].splitlines():
            if MARK.search(line): C[line.strip()[:90]]+=1
print("\nspeckit config flagged specs:",len(sc)); [print(v,"|",k) for k,v in C.most_common(6)]
