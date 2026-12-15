# RQ3: Unfinished specs, tool text vs human text

Part of *Plans Lag Code: Does Spec-Driven Development Stick?* (CS 520 / MSR 2027 Mining Challenge).
Owner: Nitish Rathore.

**RQ3.** After removing text the tools generate themselves, how common are unfilled
placeholders, TODOs and open clarification markers, by tool and lifecycle role?

## Data

SpecMine v1.0 (July 2026), Zenodo doi 10.5281/zenodo.22102779. Three files: `spec_files.parquet`
(metadata, tool, role, stars), `spec_content_features.parquet` (`is_tiny`) and `specs.jsonl.gz`
(spec text). `python -m rq3.download` fetches only these (~1.7 GB of the 5.3 GB archive).
Kiro text is not in the full release (metadata only), so Kiro is reported on the 500-repo
sample (`data/specmine-official`, git clone of `shyamagarwal13/specmine-official`) only.

## Design

| Term | Definition |
|---|---|
| Marker line | a line outside a code fence matching an unfinished marker |
| Broad flag | TBD, TBA, TODO, FIXME, XXX, NEEDS CLARIFICATION, "to be determined", lorem ipsum, Spec Kit template tokens |
| Strict flag (**reported**) | placeholders (TBD, TBA, template tokens); TODO/FIXME only as a marker (`TODO:`, `TODO(`, `[TODO]`, line-initial); upper-case `NEEDS CLARIFICATION`. Ignored: XXX, quoted text, inline code, negations ("no TODO found"), tool tags (`@MX:TODO`), sentences about markers |
| Tool text | OpenSpec's auto-written Purpose line (`TBD - created by archiving change X. Update Purpose ...`, and variants) plus any marker line repeated verbatim in ≥5 specs across ≥3 repos (155 lines on the full data) |
| Raw / stripped rate | share of specs flagged before / after removing tool text |
| Role | lifecycle role from the path, as given by SpecMine (`living`, `archived`, `change_proposal`, `feature`, `config`, Kiro `requirements`/`design`/`tasks`/`bugfix`) |

**Cohort.** All 470,795 specs → with text → not fork → not archived → not template → not tiny →
SDD tools only (path buckets dropped) → ≥10 stars: **52,697 specs in 1,340 repos**
(`out/rq3_full_funnel.json`). Sensitivity at ≥0, ≥1, ≥100 stars.

**Intervals and tests.** 95% percentile bootstrap resampling repositories (2,000 draws, seed
520), because specs cluster in repos. Groups with <30 specs are dropped and groups with <20
repos are not plotted. `rq3/stats.py` adds (1) raw − stripped difference per group, with
cluster-bootstrap CI and exact McNemar test (optimistic: assumes independent specs, and
stripping can only remove flags); (2) between-group contrasts of the stripped rate, with
bootstrap CI, a repository-level permutation test (10,000 shuffles) and Cohen's h.
Fisher exact test compares validation round 1 and 2.

## Results (full SpecMine, ≥10 stars, strict flag)

| Tool / role | Specs (repos) | Raw flagged | After removing tool text |
|---|---|---|---|
| OpenSpec / living | 9,779 (465) | 34.0% [27.4, 40.6] | **0.4%** [0.2, 0.7] |
| OpenSpec / archived | 25,209 (448) | 0.3% [0.0, 0.6] | 0.0% [0.0, 0.1] |
| OpenSpec / change proposal | 4,774 (355) | 0.0% [0.0, 0.1] | 0.0% [0.0, 0.1] |
| Spec Kit / feature | 3,481 (353) | 4.9% [3.1, 6.9] | **3.1%** [1.7, 4.8] |
| Spec Kit / config | 1,717 (24) | 1.0% [0.1, 18.8] | 0.2% [0.1, 4.5] |
| Generic `specs/` | 3,600 (241) | 4.3% [2.3, 7.1] | 1.5% [0.6, 2.4] |
| Claude Code / config | 112 (78) | 6.2% [1.7, 12.5] | 5.4% [1.0, 11.2] |
| All SDD specs | 52,697 (1,340) | 7.3% [5.7, 9.1] | **0.6%** [0.4, 0.8] |

Kiro (sample, any stars, 81–82 repos per kind): 0.0–0.4% flagged. Figure:
`out/figures/rq3_raw_vs_stripped.png`.

**Tests** (`out/rq3_tests_full.csv`, `out/rq3_contrasts_full.csv`):
- Removing tool text lowers the rate everywhere (OpenSpec living −33.5 points, CI [27.0, 39.5];
  Spec Kit feature −1.8 points [0.8, 3.3]; generic −2.8 points [0.9, 5.6]). All discordant
  specs go one way (McNemar p < 1e-17), so the result is the size of the drop, not its sign.
- After stripping, Spec Kit features carry **more** unfinished markers than OpenSpec living
  specs: 3.1% vs 0.4%, difference −2.7 points [−4.3, −1.3], permutation p = 1e-4, Cohen's h = −0.22
  (small). Before stripping the order is reversed (34.0% vs 4.9%, p = 1e-4, h = 0.80, large).
- Spec Kit feature vs generic `specs/` after stripping: 3.1% vs 1.5%, difference 1.6 points
  [0.0, 3.5], p = 0.07: not significant.
- Of the Spec Kit feature specs still flagged, 63% hold open `NEEDS CLARIFICATION` items,
  27% a placeholder and 11% a TODO (families overlap); 2.0% of all Spec Kit feature specs
  have an open clarification.

**Sensitivity** (OpenSpec living / Spec Kit feature, stripped rate): ≥0 stars 0.9% / 2.9%;
≥1 1.1% / 2.7%; ≥10 0.4% / 3.1%; ≥100 0.2% / 3.9% (CI [0.9, 9.2], 86 repos). The order holds at every level.

## Validation

100 specs per round, labelled by the **AI assistant (Claude)** from the flagged lines;
no human second rater (`out/rq3_validation_round{1,2}.csv`, scored by `rq3.validate --score`
into `out/rq3_validation_summary.csv`).

| Round | Draw | Residual flags truly human-left (n = 50) | Dropped by strict, correctly (n = 25) | Stripped lines truly tool text (n = 25) |
|---|---|---|---|---|
| 1 | sample repos, first rules | 21 = 42% [29, 56] | 24 = 96% | 24 = 96% |
| 2 | held-out repos, final rules | **38 = 76% [63, 86]** | 23 = 92% | **25 = 100%** |

Round 1 exposed that the first rules over-counted (27 of 50 residual flags were OpenSpec
Purpose variants the stripper missed); they were fixed. Round 2 is on repositories outside the
tuning sample. Precision rose from 42% to 76% (Fisher exact p = 0.001), though the two rounds
are different draws. A spot check of 28 labels against full text agreed on 27 and corrected 1;
it was the same labeller, so it is a consistency check, not inter-rater agreement.
**One repo** (`tatargabor/set-core`) holds 268 living specs with a variant Purpose line; it is
stripped. Treating it as human-left would raise OpenSpec living from 0.4% to 3.2% [0.3, 8.8].

## Run

```bash
pip install pandas pyarrow numpy scipy matplotlib
python -m rq3.download                       # ~1.7 GB from Zenodo -> data/specmine-full/
git clone https://github.com/shyamagarwal13/specmine-official data/specmine-official   # sample (Kiro, validation draw)
python -m rq3.flags    --name full --stars 10   # flags, main/sensitivity tables, funnel (~3 min)
python -m rq3.flags    --name sample --stars 0  # sample incl. Kiro (seconds)
python -m rq3.stats    --name full              # tests -> out/rq3_tests_full.csv, out/rq3_contrasts_full.csv
python -m rq3.validate --score                  # validation precision and Fisher test
python -m rq3.figure                            # out/figures/rq3_raw_vs_stripped.png
python -m rq3.validate --draw --round 3 --seed 522   # optional: a fresh 100-spec labelling sheet
```

| Output | Contents |
|---|---|
| `out/rq3_full_main.csv` | main table: rate per tool and role, raw and stripped, broad and strict, CIs, marker families |
| `out/rq3_full_{by_tool,overall,sensitivity,funnel,catalogue}` | per-tool, overall, star sensitivity, filter funnel, stripped-line catalogue |
| `out/rq3_sample_*` | same on the 500-repo sample (Kiro) |
| `out/rq3_tests_full.csv`, `out/rq3_contrasts_full.csv` | significance tests |
| `out/rq3_validation_round{1,2}.csv`, `_summary.csv`, `rq3_spotcheck.csv` | manual labels and precision |
| `out/rq3_<name>_flags.parquet` | per-spec flags (gitignored, regenerated) |

Rates are fractions in the CSVs; `raw_strict`/`strip_strict` are the reported columns, `_lo`/`_hi`
the bootstrap bounds. The bootstrap seed is fixed (520), so reruns reproduce the numbers exactly.

## Threats

Survivorship (SpecMine holds only specs present at crawl time); a marker line is an indirect
proxy for "unfinished" (24% of residual flags in round 2 are sentences about markers); tool text
is found by Purpose patterns and a frequency catalogue, so tools with few repos have upper-bound
residual rates; AI-made labels; Kiro on the sample only; groups with <20 repos have unusable CIs;
tool contrasts compare different repository populations, so they are descriptive, not causal.
