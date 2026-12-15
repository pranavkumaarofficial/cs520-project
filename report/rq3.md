# RQ3: Unfinished specs, tool text vs human text

Owner: Nitish Rathore · Code: `rq3/` (details in `rq3/README.md`)

Main cohort unless stated: full SpecMine v1.0, SDD tools, ≥10 stars, strict flag. Source files are under `out/`.

## 1. Question and answer [report: Introduction, Abstract]
- **RQ3 (verbatim):** After removing text the tools generate themselves, how common are unfilled
  placeholders, TODOs and open clarification markers, by tool and lifecycle role?
- **One-sentence answer:** Very rare once tool text is removed: 0.6% [0.4, 0.8] of 52,697 specs
  (1,340 repos) carry an unfinished marker, against 7.3% [5.7, 9.1] raw, so raw counts overstate
  human-left unfinished work about twelve-fold.
- **Supporting findings:**
  - OpenSpec: the signal is the tool. 34.0% [27.4, 40.6] of living specs carry the auto-written
    `TBD` Purpose line; after removal 0.4% [0.2, 0.7].
  - Spec Kit: the signal is the human. 4.9% → 3.1% [1.7, 4.8]; 63% of the residual are open
    `[NEEDS CLARIFICATION]` items. After stripping, Spec Kit features carry more markers than
    OpenSpec living specs (3.1% vs 0.4%, permutation p = 1e-4).
  - Precision of the residual flags is 76% [63, 86] on held-out repos (AI-labelled).
- **Relation to the MSR 2027 challenge** (`shared.md` §4): direction **2 (anatomy and quality of
  specifications)**: "unfilled placeholders" and "How much of a spec is reused template
  boilerplate"; and direction **5**: "placeholders never filled".

## 2. Data and cohort [report: Methodology]
- **Source:** SpecMine v1.0 (July 2026), Zenodo doi 10.5281/zenodo.22102779: `spec_files`,
  `spec_content_features`, `specs.jsonl.gz`. The 500-repo sample (git clone) supplies Kiro.
- **Funnel** (`out/rq3_full_funnel.json`; unit: spec files): 470,795 all → 470,795 with text →
  470,795 not fork → 470,793 not archived → 467,452 not template → 466,270 not tiny →
  392,855 SDD tool (path buckets dropped) → **52,697 with ≥10 stars (1,340 repos)**.
- N per analysis: main table 52,697 specs; per cell see §4; sensitivity N in `out/rq3_full_sensitivity.csv`;
  Kiro sample 40,745 specs (all stars); validation 2 × 100 specs.

## 3. Method [report: Methodology]
- **Definitions:** marker line, broad flag, strict flag, tool text, raw/stripped rate, role: table in `rq3/README.md`.
- **Pipeline** (`rq3/`): `download.py` (3 files) → `flags.py` (parse marker lines outside code fences,
  build tool-text catalogue, flag raw and stripped, rates + bootstrap, sensitivity) →
  `stats.py` (tests) → `validate.py` (draw, score) → `figure.py`.
- **Statistics:** 95% repo-cluster bootstrap (2,000, seed 520); raw−stripped difference with
  bootstrap CI and exact McNemar; between-group contrasts with bootstrap CI, repo-level
  permutation test (10,000) and Cohen's h; Fisher exact for validation rounds.
  The plan called RQ3 descriptive; the tests were added.
- **Validation design:** 2 rounds × 100 specs (50 residual-flagged, 25 dropped by strict, 25 fully
  stripped). Round 1 from sample repos (seed 520, tuned the rules), round 2 from repos outside the
  sample (seed 521, final rules). **Labelled by the AI assistant (Claude); no human second rater.**
  Spot check of 28 labels against full text by the same labeller.

## 4. Results [report: Results]
**Table [main]** (`out/rq3_full_main.csv`). *Caption:* "Most 'unfinished' OpenSpec specs are the tool's
own TBD line; Spec Kit's remainder is human. Share of specs with an unfinished marker, raw and after
removing tool text, 95% repo-bootstrap CI. 52,697 specs, 1,340 repos, ≥10 stars."

| Tool / role | Specs (repos) | Raw | After removing tool text |
|---|---|---|---|
| OpenSpec / living | 9,779 (465) | 34.0% [27.4, 40.6] | 0.4% [0.2, 0.7] |
| OpenSpec / archived | 25,209 (448) | 0.3% [0.0, 0.6] | 0.0% [0.0, 0.1] |
| OpenSpec / change proposal | 4,774 (355) | 0.0% [0.0, 0.1] | 0.0% [0.0, 0.1] |
| Spec Kit / feature | 3,481 (353) | 4.9% [3.1, 6.9] | 3.1% [1.7, 4.8] |
| Spec Kit / config | 1,717 (24) | 1.0% [0.1, 18.8] | 0.2% [0.1, 4.5] |
| Generic `specs/` | 3,600 (241) | 4.3% [2.3, 7.1] | 1.5% [0.6, 2.4] |
| Claude Code / config | 112 (78) | 6.2% [1.7, 12.5] | 5.4% [1.0, 11.2] |
| All SDD specs | 52,697 (1,340) | 7.3% [5.7, 9.1] | 0.6% [0.4, 0.8] |

**Figure [main]:** `out/figures/rq3_raw_vs_stripped.png` (groups with ≥20 repos). *Caption:* "Removing
tool-written text collapses the OpenSpec rate but not the Spec Kit rate."

**Tests** (`out/rq3_tests_full.csv`, `out/rq3_contrasts_full.csv`)

| comparison | result |
|---|---|
| raw − stripped, OpenSpec living (n = 9,779) | 33.5 points [27.0, 39.5]; 3,280 specs flagged only raw, 0 only stripped (McNemar p < 1e-300, optimistic) |
| raw − stripped, Spec Kit feature (n = 3,481) | 1.8 points [0.8, 3.3]; 62 vs 0 (p = 4e-19) |
| raw − stripped, generic `specs/` (n = 3,600) | 2.8 points [0.9, 5.6]; 102 vs 0 |
| stripped, OpenSpec living vs Spec Kit feature | 0.4% vs 3.1%, diff −2.7 points [−4.3, −1.3], permutation p = 1e-4, Cohen's h = −0.22 |
| stripped, OpenSpec all vs Spec Kit feature | 0.1% vs 3.1%, diff −3.0 points [−4.5, −1.7], p = 1e-4, h = −0.28 |
| stripped, Spec Kit feature vs generic | 3.1% vs 1.5%, diff 1.6 points [0.0, 3.5], p = 0.07 (not significant) |
| raw, OpenSpec living vs Spec Kit feature | 34.0% vs 4.9%, diff 29.1 points [22.4, 36.0], p = 1e-4, h = 0.80 |

- **OpenSpec's raw signal is the tool.** 3,280 of the 3,341 OpenSpec specs flagged raw lose their flag when tool text is removed.
- **Spec Kit's residual is human.** 63% of residual flagged feature specs hold an open
  `NEEDS CLARIFICATION` (27% placeholder, 11% TODO; overlapping); 2.0% of all Spec Kit feature specs.
- **Kiro** (sample, no stars filter, 81–82 repos per kind): 0.0–0.4% (requirements 0.3%, design 0.3%, tasks 0.4%, bugfix 0.0%).

## 5. Validation and sensitivity results [report: Results]
| Round | residual flags truly human-left (n = 50) | dropped by strict, correct (n = 25) | stripped lines truly tool text (n = 25) |
|---|---|---|---|
| 1 (sample repos, first rules) | 21 = 42% [29, 56] | 24 = 96% [81, 99] | 24 = 96% [81, 99] |
| 2 (held-out repos, final rules) | **38 = 76% [63, 86]** | 23 = 92% [75, 98] | **25 = 100% [87, 100]** |

- Fisher exact, residual precision round 1 vs 2: p = 0.001, odds ratio 0.23 (different draws).
- **Headline correction:** the residual 0.6% overstates human-left unfinished text by about a quarter
  (precision 76%); 24% of residual flags are sentences about markers. Use "about 0.5%" only if the
  correction is stated; the reported rate is the validated-rule rate.
- Spot check: 27 of 28 agree, 1 corrected (same labeller; not inter-rater).
- **One repo** (`tatargabor/set-core`, 268 living specs, a variant Purpose line) is stripped; counting it as
  human-left gives OpenSpec living 3.2% [0.3, 8.8] (vs 0.4%). Conclusion unchanged.
- **Sensitivity** (OpenSpec living / Spec Kit feature, stripped): ≥0 stars 0.9% / 2.9%; ≥1 1.1% / 2.7%;
  ≥10 0.4% / 3.1%; ≥100 0.2% / 3.9% (Spec Kit CI [0.9, 9.2], 86 repos). The ordering holds at every level.

## 6. Threats to validity [report: Discussion]
| threat | type | mitigation or remaining effect |
|---|---|---|
| A marker line is a proxy for "unfinished" | construct | strict flag; 24% of residual flags are sentences about markers, so rates are upper bounds |
| Tool text found by pattern and frequency catalogue | construct | validated: 25/25 stripped correctly in round 2; tools with few repos have no catalogue, so their residual rates are upper bounds |
| AI labels, no human second rater | internal | stated; 28-label same-labeller spot check; second rater listed as open |
| Rules tuned on round 1 | internal | round 2 drawn from repos outside the tuning sample |
| Survivorship: only specs present at crawl time | external | rates describe surviving specs |
| ≥10 stars, mostly 2026 adopters | external | sensitivity at 0, 1, 100 stars |
| Kiro text missing from full release | external | sample only, stated |
| Tool contrasts compare different repos | conclusion | descriptive, no causal claim; permutation at repo level |
| Small groups (<20 repos) | conclusion | not plotted or interpreted |

## 7. Meaning, limitations and future work [report: Discussion, Conclusion]
- **For tool builders:** OpenSpec's archive step writes a `TBD` Purpose line into about a third of
  living specs; filling it in or omitting it would remove the main false "unfinished" signal. Spec
  Kit's open clarification markers are real and rarely closed.
- **"Plans lag code"?** Weak support. Specs are mostly finished once tool text is removed (0.6%);
  the Spec Kit clarification residual (about 2% of feature specs) is the part where plans are left open.
- **Future work:** track whether markers are closed over a spec's history; a human second rater.

## 8. Reproduction [report: Methodology footnote; replication package]
Commands and outputs: `rq3/README.md` (Run section). Order: `download` (~15 min, 1.7 GB) → `flags --name full`
(~3 min) → `flags --name sample --stars 0` → `stats` (~1 min) → `validate --score` → `figure`. Deterministic (seed 520).

## 9. Claims guard [for the drafting agent]
- **Safe to claim:** after removing tool text 0.6% [0.4, 0.8] of SDD specs are flagged; OpenSpec's raw flags are the tool's;
  Spec Kit features retain more markers than OpenSpec living specs; precision of residual flags 76% [63, 86].
- **Do NOT claim:** human-validated labels (they are AI labels); that rates are causal by tool; that Kiro was measured on the
  full corpus; that 0.6% is a lower bound (it is closer to an upper bound for human-left markers, and survivorship is separate).
