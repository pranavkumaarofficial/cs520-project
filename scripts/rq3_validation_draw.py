"""Draw the held-out validation set for RQ3 from the full-data flags.

Rules were tuned on the 500-repo sample, so the 100 specs are drawn from repositories that are
NOT in the sample. Strata: 50 flagged after stripping (strict), 25 flagged by the broad rule only
(dropped by strict), 25 where stripping removed every flag.
Usage: python scripts/rq3_validation_draw.py FLAGS.parquet SAMPLE_REPOS.txt OUT.csv
"""
import sys, pandas as pd
SEED = int(sys.argv[4]) if len(sys.argv) > 4 else 520
f = pd.read_parquet(sys.argv[1]); sample = set(open(sys.argv[2]).read().split())
f = f[f.sdd & ~f.repo_name.isin(sample) & (f.repo_stars.fillna(0) >= 10)]
a = f[f.strip_strict].sample(50, random_state=SEED).assign(group="residual_strict")
b = f[f.strip_broad & ~f.strip_strict].sample(25, random_state=SEED).assign(group="broad_only_dropped")
c = f[f.raw_broad & ~f.strip_broad].sample(25, random_state=SEED).assign(group="stripped_to_clean")
v = pd.concat([a, b, c]).reset_index(drop=True); v.insert(0, "id", range(len(v)))
v["label"] = ""; v["note"] = ""
v[["id", "group", "spec_tool", "spec_role", "repo_name", "file_path", "human_lines", "broad_lines", "tool_lines", "label", "note"]].to_csv(sys.argv[3], index=False)
print(v.group.value_counts())
