"""Usage: python -m rq3.figure

Figure for the report: raw vs tool-text-removed flag rate, groups with >=20 repos (full data, >=10 stars)."""
from .common import FIG, OUT
import pandas as pd, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
m = pd.read_csv(OUT / "rq3_full_main.csv"); m = m[m.repos >= 20].copy()
m["lab"] = m.spec_tool + "\n" + m.spec_role.replace("na", "")
m = m.sort_values("raw_strict", ascending=False); x = np.arange(len(m)); w = .38
fig, ax = plt.subplots(figsize=(9, 4.4))
for j, (c, name, col) in enumerate([("raw_strict", "Raw", "#b0b7c3"), ("strip_strict", "After removing tool-generated text", "#1f6feb")]):
    v = m[c] * 100; lo = m[c + "_lo"] * 100; hi = m[c + "_hi"] * 100
    ax.bar(x + (j - .5) * w, v, w, label=name, color=col, yerr=[(v - lo).clip(0), (hi - v).clip(0)], capsize=3, error_kw=dict(lw=1))
    for xi, vi in zip(x + (j - .5) * w, v): ax.text(xi, vi + 1, f"{vi:.1f}", ha="center", fontsize=7)
ax.set_xticks(x); ax.set_xticklabels(m.lab, fontsize=8); ax.set_ylabel("% of specs with an unfinished marker")
ax.set_title("RQ3: unfinished-spec markers, full SpecMine, >=10 stars (95% CI, repo bootstrap)", fontsize=10)
ax.legend(frameon=False, fontsize=8); ax.spines[["top", "right"]].set_visible(False); plt.tight_layout(); FIG.mkdir(parents=True, exist_ok=True); plt.savefig(FIG / "rq3_raw_vs_stripped.png", dpi=200)
