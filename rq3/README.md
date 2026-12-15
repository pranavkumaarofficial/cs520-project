# RQ3: Unfinished specs, tool text vs human text

Part of *Plans Lag Code: Does Spec-Driven Development Stick?*
(CS 520 / MSR 2027 Mining Challenge).

**Owner:** Nitish Rathore.

**RQ3.** After removing text the tools generate themselves, how common are unfilled
placeholders, TODOs and open clarification markers, by tool and lifecycle role?

## Data

SpecMine v1.0 (July 2026), Zenodo DOI: `10.5281/zenodo.22102779`.

Three files are used:

- `spec_files.parquet` — metadata, tool, lifecycle role and stars.
- `spec_content_features.parquet` — content features, including `is_tiny`.
- `specs.jsonl.gz` — specification text.

`python -m rq3.download` fetches only these files (~1.7 GB of the 5.3 GB archive).

Kiro specification text is not available in the full release (metadata only).
Therefore, Kiro is reported separately using the official 500-repository sample
(`data/specmine-official`, cloned from `shyamagarwal13/specmine-official`).

## Design

| Term | Definition |
|---|---|
| Marker line | A line outside a code fence matching an unfinished-work marker |
| Broad flag | TBD, TBA, TODO, FIXME, XXX, NEEDS CLARIFICATION, "to be determined", lorem ipsum, Spec Kit template tokens |
| Strict flag (**reported**) | Placeholders (TBD, TBA, template tokens); TODO/FIXME only as a marker (`TODO:`, `TODO(`, `[TODO]`, line-initial); upper-case `NEEDS CLARIFICATION`. Ignored: XXX, quoted text, inline code, negations ("no TODO found"), tool tags (`@MX:TODO`), and sentences about markers |
| Tool text | OpenSpec's auto-written Purpose line (`TBD - created by archiving change X. Update Purpose ...`, and variants), plus any marker line repeated verbatim in ≥5 specs across ≥3 repositories (155 lines on the full data) |
| Raw / stripped rate | Share of specs flagged by the strict detector before (`raw_strict`) and after (`strip_strict`) removing identified tool text |
| Role | Lifecycle role from the path, as given by SpecMine (`living`, `archived`, `change_proposal`, `feature`, `config`, Kiro `requirements`/`design`/`tasks`/`bugfix`) |

**Cohort.** All 470,795 specs → with text → not fork → not archived →
not template → not tiny → SDD tools only (path buckets dropped) →
≥10 stars: **52,697 specs in 1,340 repositories**
(`out/rq3_full_funnel.json`).

Sensitivity analyses are performed at ≥0, ≥1 and ≥100 stars.

**Intervals and tests.** We report 95% percentile bootstrap confidence
intervals by resampling repositories (2,000 draws, seed 520), since
specifications cluster within repositories.

Groups with fewer than 30 specs are dropped, and groups with fewer than
20 repositories are not plotted.

`rq3/stats.py` performs:

1. Raw − stripped difference per group, with a repository-bootstrap
   confidence interval and exact McNemar test. The McNemar test is
   optimistic because it assumes independent specifications, and stripping
   can only remove flags.
2. Between-group contrasts of the stripped rate, with bootstrap confidence
   intervals, a repository-level permutation test (10,000 shuffles), and
   Cohen's h as the effect size.

Fisher's exact test compares the validation results from rounds 1 and 2.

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
| **All SDD specs** | **52,697 (1,340)** | **7.3% [5.7, 9.1]** | **0.6% [0.4, 0.8]** |

The table shows selected tool and lifecycle-role groups. The overall
row includes all SDD specifications in the analysed cohort.

Kiro (sample only, any star count, 81–82 repositories per kind):
0.0–0.4% flagged after filtering.

Figure: `out/figures/rq3_raw_vs_stripped.png`.

### Main findings

- Across all 52,697 specifications, the prevalence of detected
  unfinished-work markers decreases from 7.3% to 0.6% after removing
  identified tool text.
- OpenSpec living specifications show the largest reduction. Much of
  the raw signal comes from the Purpose line automatically generated
  during the archive step.
- Spec Kit feature specifications retain a higher prevalence of
  unfinished-work markers after stripping, particularly open
  `NEEDS CLARIFICATION` items.
- Explicit unfinished-work markers are uncommon after filtering
  tool-generated text. However, the absence of these markers does not
  establish that specifications are complete or up to date.

### Statistical tests

Outputs: `out/rq3_tests_full.csv`, `out/rq3_contrasts_full.csv`.

- Removing identified tool text lowers the detected marker rate:
  - OpenSpec living: reduction of 33.5 percentage points
    [27.0, 39.5].
  - Spec Kit feature: reduction of 1.8 percentage points
    [0.8, 3.3].
  - Generic `specs/`: reduction of 2.8 percentage points
    [0.9, 5.6].

  All discordant specifications go in one direction (McNemar
  p < 1e-17 for these comparisons). Since stripping can only remove
  flags, the meaningful result is the magnitude of the reduction,
  rather than its direction.

- After stripping, Spec Kit feature specifications carry more
  unfinished-work markers than OpenSpec living specifications:
  3.1% versus 0.4%. The OpenSpec-minus-Spec-Kit difference is
  −2.7 percentage points [−4.3, −1.3], permutation p = 1e-4,
  Cohen's h = −0.22 (small effect).

  Before stripping, the ordering is reversed: 34.0% versus 4.9%,
  permutation p = 1e-4, Cohen's h = 0.80 (large effect).

- Spec Kit feature versus generic `specs/` after stripping:
  3.1% versus 1.5%, difference 1.6 percentage points [0.0, 3.5],
  p = 0.07. The difference is not statistically significant.

- Of the Spec Kit feature specifications still flagged:
  - 63% contain open `NEEDS CLARIFICATION` items.
  - 27% contain a placeholder.
  - 11% contain a TODO.

  These marker families overlap. Overall, 2.0% of Spec Kit feature
  specifications contain an open clarification marker.

### Sensitivity

Stripped marker rates across different repository star thresholds:

| Minimum stars | OpenSpec / living | Spec Kit / feature |
|---|---|---|
| ≥0 | 0.9% | 2.9% |
| ≥1 | 1.1% | 2.7% |
| ≥10 | 0.4% | 3.1% |
| ≥100 | 0.2% | 3.9% |

At ≥100 stars, the Spec Kit feature estimate has a 95% confidence
interval of [0.9, 9.2], based on 86 repositories.

Under the reported stripping rules, the ordering of OpenSpec living
and Spec Kit feature marker rates holds across all four star
thresholds. However, the comparison is sensitive to the treatment
of one influential repository, as discussed below.

## Validation

Two rounds of 100 specifications were labelled:

- 50 specifications with a residual flag.
- 25 specifications dropped by the strict flag.
- 25 specifications whose detected markers were fully stripped.

Round 1 came from the official sample repositories (seed 520) and
was used to tune the detection and stripping rules. Round 2 came
from repositories outside the sample (seed 521), using the final rules.

All labels were assigned by Claude, with no human second rater.
A 28-label spot check against the full specification text was
performed by the same labeller.

The validation sheets are available in
`out/rq3_validation_round{1,2}.csv` and are scored by
`rq3.validate --score` into `out/rq3_validation_summary.csv`.

| Round | Draw | Residual flags classified as human-left (n = 50) | Dropped by strict, correctly (n = 25) | Stripped lines classified as tool text (n = 25) |
|---|---|---|---|---|
| 1 | Sample repositories, initial rules | 21 = 42% [29, 56] | 24 = 96% | 24 = 96% |
| 2 | Held-out repositories, final rules | **38 = 76% [63, 86]** | 23 = 92% | **25 = 100%** |

Round 1 exposed that the initial rules over-counted unfinished
markers: 27 of the 50 residual flags were OpenSpec Purpose variants
that the stripper missed. The rules were subsequently refined.

Round 2 was conducted on repositories outside the tuning sample.
Residual-flag precision increased from 42% to 76%
(Fisher's exact p = 0.001), although the two rounds used
different draws.

In round 2, 24% of residual flags were classified as sentences
about markers rather than genuinely unfinished content. Therefore,
the reported 0.6% residual marker rate still includes some false
positives.

The 28-label spot check against full specification text had
27 agreements and one correction. Since the check was performed
by the same labeller, it is a consistency check, not independent
inter-rater validation.

### Influential repository

One repository (`tatargabor/set-core`) contains 268 living
specifications with a variant Purpose line that is stripped.

Treating these lines as human-left would raise the OpenSpec living
rate from 0.4% to 3.2% [0.3, 8.8].

The substantial reduction in the OpenSpec marker rate after
removing identified tool text remains. However, the relative
ordering of OpenSpec living and Spec Kit feature specifications
is sensitive to this classification decision.

## Run

Run the following commands from the root of the replication
repository.

```bash
# Install dependencies
pip install pandas pyarrow numpy scipy matplotlib

# Download the required full SpecMine files
# Approximately 1.7 GB from Zenodo
python -m rq3.download

# Download the official sample (Kiro and validation draw)
git clone https://github.com/shyamagarwal13/specmine-official data/specmine-official

# Full dataset: flags, main tables, sensitivity tables and funnel
python -m rq3.flags --name full --stars 10

# Sample dataset, including Kiro
python -m rq3.flags --name sample --stars 0

# Statistical tests and between-group contrasts
python -m rq3.stats --name full

# Score the existing validation labels
python -m rq3.validate --score

# Generate the results figure
python -m rq3.figure

# Optional: draw a fresh 100-specification validation sheet
python -m rq3.validate --draw --round 3 --seed 522
```

The full-data flagging stage takes approximately three minutes
under the original experimental setup. Actual runtime depends
on hardware and available resources.

### Outputs

| Output | Contents |
|---|---|
| `out/rq3_full_main.csv` | Main table: rates per tool and role, raw and stripped, broad and strict, confidence intervals, marker families |
| `out/rq3_full_{by_tool,overall,sensitivity,funnel,catalogue}` | Per-tool and overall results, star sensitivity, filter funnel, and stripped-line catalogue |
| `out/rq3_sample_*` | Corresponding results on the official 500-repository sample, including Kiro |
| `out/rq3_tests_full.csv` | Within-group statistical tests |
| `out/rq3_contrasts_full.csv` | Between-group contrasts |
| `out/rq3_validation_round{1,2}.csv` | Validation samples and AI-assigned labels |
| `out/rq3_validation_summary.csv` | Validation precision and statistical comparison |
| `out/rq3_spotcheck.csv` | Same-labeller consistency check against full text |
| `out/rq3_<name>_flags.parquet` | Per-specification flags (gitignored, regenerated by the scripts) |
| `out/figures/rq3_raw_vs_stripped.png` | Main results figure |

Rates are stored as fractions in the CSV files.

The `raw_strict` and `strip_strict` columns contain the reported
rates, while `_lo` and `_hi` contain the bootstrap confidence
interval bounds.

The bootstrap seed is fixed (520), allowing the reported
bootstrap estimates to be reproduced using the same data,
implementation and computational environment.

## Threats to validity

### Construct validity

A marker line is a proxy for unfinished work, not a direct
measure of specification completeness or correctness.

In round 2, 24% of residual flags were classified as sentences
about markers rather than genuinely unfinished content.
Conversely, a specification may be incomplete or outdated
without containing an explicit unfinished-work marker.

Tool text is identified using OpenSpec Purpose patterns and
a frequency catalogue of repeated lines. Tools represented by
few repositories may have incomplete tool-text catalogues,
potentially leaving additional tool-generated markers in the
residual results.

Repeated text is not necessarily tool-generated, and the
treatment of individual Purpose variants can influence
between-tool comparisons.

### Internal validity

The detection and stripping rules were tuned on round 1 and
evaluated on a separate round-2 sample drawn from other
repositories.

All validation labels were assigned by Claude. The 28-label
spot check was performed by the same labeller and does not
constitute independent inter-rater agreement.

AI-generated labels may contain systematic errors that a
same-labeller consistency check cannot reveal. An independent
human second rater remains an opportunity for further
validation.

The two validation rounds contain different samples.
Therefore, the observed improvement in precision should
not be attributed exclusively to the rule changes.

### External validity

SpecMine contains specifications present at the July 2026
crawl. Consequently, the results describe surviving
specifications and do not capture specifications removed
before the crawl.

The main cohort is restricted to repositories with at least
10 stars. Sensitivity runs at ≥0, ≥1 and ≥100 stars examine
the influence of this selection criterion.

Kiro is evaluated only on the official 500-repository sample
because its specification text is unavailable in the full
release. No population-level claim is made about Kiro from
these sample results.

### Conclusion validity

Specifications cluster within repositories, and individual
repositories may contribute disproportionately to the results.

Confidence intervals therefore resample repositories rather
than treating specifications as independent observations.

McNemar p-values are optimistic because they assume independent
specifications. We primarily rely on repository-bootstrap
confidence intervals, repository-level permutation tests and
effect sizes when interpreting the results.

Small repository groups have less informative confidence
intervals and are excluded from the main figure.

Tool contrasts compare different repository populations and
lifecycle roles. These comparisons are descriptive associations,
not evidence of a causal effect of the SDD tool.

The findings concern explicit unfinished-work markers rather
than the overall semantic completeness of specifications.

## Use of AI assistants

RQ3 was designed and implemented by Nitish Rathore, including
the unfinished-marker detection rules, tool-text catalogue
and stripping, repository-bootstrap estimates, star-threshold
sensitivity analyses and statistical tests.

The validation labels were assigned by Claude and spot-checked
by the same labeller. No independent human second rater was used.

The validation sheets, scoring scripts and reported results
are included in the replication package. The limitations of
AI-generated labels are discussed in the threats to validity.

This disclosure is consistent with the methodology,
validation results and contributions statement in the
final project report.

## Replication package

Repository:
https://github.com/pranavkumaarofficial/cs520-project

Dataset:
SpecMine v1.0, July 2026.
Zenodo DOI: https://doi.org/10.5281/zenodo.22102779

Official sample:
https://github.com/shyamagarwal13/specmine-official

Part of the CS 520 final project, Fall 2026,
University of Massachusetts Amherst.

Team Claude Belters:
Prajwal Arage, Pranav Kumaar Sridhar, Nitish Rathore.
