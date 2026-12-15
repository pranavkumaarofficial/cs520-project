# Plans Lag Code: Does Spec-Driven Development Stick?

CS 520 Final Project · Fall 2026  
University of Massachusetts Amherst  
MSR 2027 Mining Challenge · SpecMine

**Team Claude Belters:** Prajwal Arage, Pranav Kumaar Sridhar, Nitish Rathore

## Overview

Spec-driven development (SDD) tools use natural-language specifications to guide
AI-assisted software implementation. We investigate whether these specifications
remain maintained as repositories evolve.

Using SpecMine v1.0, a dataset of 470,795 specification files across 73,030
public GitHub repositories, we study three aspects of specification maintenance:
repository-level dropout, task-reference consistency, and unfinished-work markers.

| Research question | Focus | Owner |
|---|---|---|
| RQ1 | Specification dropout and repository activity | Pranav Kumaar Sridhar |
| RQ2 | OpenSpec checkbox–code consistency | Prajwal Arage |
| RQ3 | Unfinished specifications and tool-generated text | Nitish Rathore |

The main analyses use repositories with at least 10 stars, with additional
sensitivity analyses described under each research question.

Report materials and per-RQ write-ups are available in [report/](report/README.md).

## RQ1: Do projects keep spec-driving?

**Research question.** How often do repositories stop updating their specifications
while development continues, how quickly, and does this differ by SDD tool
or adoption mode?

### Design

SpecMine's commit histories stop at July 11, 2026. We extend the observation
period through December 2026 by re-mining cohort repositories using blobless
Git clones.

This captures specification and development commits from the same source,
avoiding artificial dropout caused by extending development history without
extending specification history.

| Term | Definition |
|---|---|
| Spec commit (broad) | Non-bot, non-merge commit on the default branch touching a recognised SDD path or a Markdown file in a directory containing a SpecMine specification. Test fixtures, templates, agent command folders and bare `docs/` paths are excluded. |
| Spec commit (strict) | Commits touching recognised tool folders and Spec Kit feature directories (`specs/NNN-name/`). Used for sensitivity analysis. |
| Development commit | Non-bot, non-merge commit touching at least one non-specification, non-documentation, non-lockfile path. |
| Start | First detected specification commit. |
| Gap | A fully observed window of G days (60, 90 or 120) without another specification commit. |
| Spec dropout | First qualifying gap containing at least K development commits (K = 5 in the main analysis). |
| Project dormancy | First qualifying gap containing fewer than K development commits. |
| Censored | No qualifying gap observed before the mining cutoff; censored at mining date minus G. |
| Event time | Days from the first specification commit to the beginning of the qualifying gap. |
| Relapse | A subsequent specification commit after the qualifying gap. |
| Removal | The last specification commit before the gap only deletes specification files. |
| Native / retrofit | First specification commit within 14 days of repository creation / later. |

Specification commits from any recognised SDD tool are counted, so switching
between tracked tools does not constitute dropout.

Dropout and dormancy are treated as competing first events. We report
Aalen–Johansen cumulative incidence estimates with 95% confidence intervals,
cause-specific log-rank tests, and cause-specific Cox regression models.

The Cox models include tool, adoption mode, log stars, log author count,
and log development activity in the 90 days preceding the first specification
commit.

### Cohort

Repositories are selected using their dominant `spec_tool`, retaining
OpenSpec, Spec Kit, generic `specs/` folders and other named SDD tools.

Forks, archived repositories, templates, unrelated path buckets and agent
command files are excluded.

The main cohort contains 1,231 repositories with at least 10 stars, of which
1,192 were successfully analysed. Sensitivity analysis includes repositories
with at least 100 stars, alternative gap durations, development activity
thresholds and specification detector rules.

Kiro is excluded from the main analysis because the full SpecMine release
does not include the required repository metadata. The `rq1/kiro_meta.py`
utility supports metadata retrieval for future analysis.

### Results

Main cohort: 1,192 repositories, G = 90 days, K = 5.

| Outcome | Repositories | Share |
|---|---:|---:|
| Spec dropout | 517 | 43.4% |
| Project dormancy | 399 | 33.5% |
| Right-censored | 276 | 23.2% |

| Tool | Repositories | Dropout at 90 days | Dropout at 180 days |
|---|---:|---:|---:|
| OpenSpec | 587 | 25.2% | 34.0% |
| Spec Kit | 341 | 30.9% | 40.3% |
| Generic `specs/` | 179 | 24.1% | 38.2% |
| Other named tools | 85 | 42.4% | 51.2% |
| **Overall** | **1,192** | **27.9%** | **37.7%** |

The overall cumulative incidence of dropout is 27.9% [25.2, 30.6]
at 90 days and 37.7% [34.7, 40.7] at 180 days.

These estimates describe the retrospectively identified onset of qualifying
inactivity in tracked specification files, rather than permanent abandonment
of SDD.

- Tool groups differ in cause-specific dropout rates
  (log-rank p = 3.6e-5).
- No statistically significant difference is detected between native and
  retrofit adoption (p = 0.46).
- 215 of 517 dropout repositories (41.6%) subsequently resume specification
  updates.
- Dropout estimates are sensitive to the minimum development activity
  threshold: 55.3% at K = 1 and 29.6% at K = 10.
- The ≥100-star cohort has a 180-day dropout incidence of 41.4%, although
  its between-tool difference is not statistically significant (p = 0.11).

Full results: [out/RESULTS.md](out/RESULTS.md).  
Detailed methodology and write-up: [report/rq1.md](report/rq1.md).

### Validation

RQ1 evaluates both the specification commit detector and the repository-level
outcome classification.

1. Detector recall against SpecMine's pre-cutoff per-file commit histories.
2. A stratified sample of 90 commits identified only by our detector,
   weighted by the frequency of each matching path rule.
3. A sample of 40 repositories stratified across dropout, dropout followed
   by relapse, dormancy and censoring.

Validation and labelling were performed manually by Pranav Kumaar Sridhar
with assistance from Claude. Codex provided a separate AI-assisted comparison
set of labels, used for agreement analysis rather than the reported estimates.

| Validation measure | Result |
|---|---|
| Detector recall | 98.7% |
| Additional commits classified as spec activity | 81/90 |
| Weighted precision on additional commits | 94.1% [81.9, 96.6] |
| Dormant repositories correctly classified | 10/10 |
| Censored repositories correctly classified | 10/10 |
| Dropout cases supporting the broader dropout interpretation | 10/20 |
| Commit-label agreement | 95.6%, Cohen's κ = 0.79 |
| Dropout-label agreement | 55.0%, Cohen's κ = 0.25 |

Among the 20 sampled dropout cases, six continued planning in files outside
the tracked paths, three had completed their feature and continued with
fixes or releases, and one remained unclear.

These findings distinguish inactivity in tracked specification files from
abandonment of planning more generally. The low agreement on dropout cases
also highlights the difficulty of inferring development practices from
repository history alone.

The agreement statistics compare the reported AI-assisted manual labels
with the Codex comparison labels. They do not represent independent
human–human agreement.

Validation materials:

- `out/precision_full.csv`
- `out/spotcheck_full_G90.csv`
- `out/validation_labels_full.json`
- [rq1/LABELING_GUIDE.md](rq1/LABELING_GUIDE.md)

### Run

```bash
python -m venv .venv
```

Activate the virtual environment, then run:

```bash
pip install duckdb pandas pyarrow lifelines matplotlib scipy

# Full SpecMine release: data/full/*.parquet
# Official sample: data/specmine-official/data

python -m rq1.cohort   --name full --min-stars 10
python -m rq1.mine_git --name full
python -m rq1.survival --name full
python -m rq1.validate --name full
python -m rq1.cox      --name full
python -m rq1.validate --name full --score
python -m rq1.freeze   --name full
```

Git mining is resumable. Per-commit histories are written to
`out/commits/*.parquet` and are excluded from version control.

The validation scoring command uses the existing validation labels;
it does not independently reproduce the labelling process.

Additional `survival` options:

- `--min-dev 1 3 5 10`
- `--detector strict`
- `--min-stars 100`
- `--obs-end 2026-11-13`
- `--no-figures`

### Status

- [x] Pipeline evaluated on the official 500-repository sample
- [x] Full ≥10-star cohort: 1,192 repositories analysed
- [x] Detector recall and precision evaluation
- [x] AI-assisted manual validation of commits and repository outcomes
- [x] Comparison labels and agreement analysis
- [x] Competing-risks survival analysis
- [x] Cause-specific Cox regression models
- [x] Gap, activity threshold, detector and ≥100-star sensitivity
- [x] Results frozen December 15, 2026
- [ ] Independent human second-rater validation
- [ ] Kiro included in the full analysis
- [ ] Full ≥1-star cohort analysis

### Threats to validity

Tracked specification inactivity is a proxy for dropout, not direct evidence
of permanent SDD abandonment. Planning may continue outside recognised paths,
and completed features may no longer require specification updates.

Other limitations include survivorship bias, unavailable repositories,
default-branch-only mining, short observation periods, agent-authored
development commits, differences in tool workflows and sensitivity to
the minimum development activity threshold.

AI assistance during validation and the low agreement on repository-level
dropout classifications limit the strength of the broader abandonment claims.

The Cox models describe observational associations rather than causal
effects of SDD tools.

---

## RQ2: Checkbox–code consistency

**Research question.** Do checked-off OpenSpec tasks reference code that exists,
and how often do unchecked tasks or archived changes retain inconsistent
task states?

RQ2 analyses 37,233 task references across 442 repositories, comparing
checkbox state with the existence of referenced paths at the relevant
Git commit.

### Main findings

- 92.8% of checked create references resolve to existing files,
  compared with 47.1% of unchecked create references.
- 65.0% of unchecked create references in archived changes point to
  existing files.
- 14.4% of archived changes retain at least one open task.
- 40.9% of observed active changes have every task checked.

Validation of 100 checked create/update references with missing files
produced a confirmation precision of 33%. Based on this validation,
approximately 1.5% of checked create/update references are estimated to
name files that never appeared in the available repository history.

File existence measures structural consistency and does not establish
semantic task completion.

### Validation

The initial validation labels for 100 checked-but-missing references
and 60 action tags were assigned by Kiro.

Prajwal Arage independently re-labelled 20 reference cases blind,
obtaining 95% agreement (Cohen's κ = 0.93) and 100% agreement on the
confirmed-versus-not-confirmed distinction.

### Run

```bash
python -m rq2.fetch
python -m rq2.build    --name full
python -m rq2.analyze  --name full
python -m rq2.stats    --name full
python -m rq2.validate --name full --score
```

- [x] Full ≥10-star cohort
- [x] Sensitivity at ≥1 and ≥100 stars
- [x] Reference and action-tag validation
- [x] Blind human second-rater validation on 20 cases

Detailed design, results, validation and threats:
[rq2/README.md](rq2/README.md).

Figure: `out/figures/rq2_exists_full.png`.

---

## RQ3: Unfinished specifications

**Research question.** After removing identified tool-generated text,
how common are unfilled placeholders, TODOs and open clarification
markers, by tool and lifecycle role?

RQ3 analyses 52,697 specification files across 1,340 repositories.
It distinguishes explicit unfinished-work markers from repeated
tool-generated boilerplate.

### Main findings

| Metric | Rate |
|---|---:|
| Raw unfinished-marker prevalence | 7.3% [5.7, 9.1] |
| After removing identified tool text | 0.6% [0.4, 0.8] |
| OpenSpec living specs, after stripping | 0.4% |
| Spec Kit feature specs, after stripping | 3.1% |

The reduction demonstrates the limitations of naive marker-based
measurement, particularly for OpenSpec's automatically generated
Purpose lines.

The relative comparison between tools is sensitive to the treatment
of an influential repository. The absence of explicit markers does
not establish specification completeness or correctness.

### Validation

Two rounds of 100 specifications were labelled by Claude. The first
round was used to refine the detection and stripping rules, while the
second used repositories outside the tuning sample.

Residual-flag precision increased from 42% in round 1 to 76% in
round 2, although the rounds used different samples.

A 28-label spot check against full specification text produced
27 agreements and one correction. The same labeller performed
the check, so it is a consistency check rather than independent
inter-rater validation.

No independent human second rater was used.

### Run

```bash
pip install pandas pyarrow numpy scipy matplotlib

python -m rq3.download

git clone https://github.com/shyamagarwal13/specmine-official data/specmine-official

python -m rq3.flags    --name full --stars 10
python -m rq3.flags    --name sample --stars 0
python -m rq3.stats    --name full
python -m rq3.validate --score
python -m rq3.figure
```

- [x] Full ≥10-star cohort
- [x] Tool-text catalogue and marker stripping
- [x] Repository-bootstrap confidence intervals
- [x] Statistical tests and between-tool contrasts
- [x] Sensitivity at ≥0, ≥1 and ≥100 stars
- [x] Two validation rounds and same-labeller consistency check
- [ ] Independent human second-rater validation

Detailed design, results, validation and threats:
[rq3/README.md](rq3/README.md).

Figure: `out/figures/rq3_raw_vs_stripped.png`.

---

## Data and reproducibility

We use SpecMine v1.0, with a broad census cutoff of July 11, 2026.

| Resource | Version / location |
|---|---|
| SpecMine | v1.0, July 2026 |
| Hugging Face Parquet mirror | `ShyAgarwal/specmine`, revision `ca682c6` |
| Zenodo archive | DOI `10.5281/zenodo.22102779` |
| Official 500-repository sample | `shyamagarwal13/specmine-official`, commit `da606c8` |
| RQ1 Git history extension | December 2026 |

Resources:

- Dataset paper: https://arxiv.org/abs/2608.25202
- Zenodo: https://doi.org/10.5281/zenodo.22102779
- Hugging Face: https://huggingface.co/datasets/ShyAgarwal/specmine
- Official sample: https://github.com/shyamagarwal13/specmine-official

Random seeds are fixed where applicable (520, 521 and 2027).

Analysis scripts, reported results, figures and validation materials
are included in the replication package. Large intermediate files
and per-commit author data are excluded from version control.

## Use of AI assistants

AI assistants were used during implementation, debugging, validation
and preparation of the report and slides.

- **RQ1:** Claude assisted with implementation and manual validation
  directed and performed by Pranav Kumaar Sridhar. Codex assisted with
  code auditing and provided comparison labels for agreement analysis.
- **RQ2:** Kiro assisted with implementation and assigned the initial
  validation labels. Prajwal Arage independently re-labelled 20 cases
  blind.
- **RQ3:** Claude assigned the validation labels and performed the
  same-labeller consistency check. No independent human second rater
  was used.

The limitations of AI-assisted and AI-assigned labels are discussed
in the report and the corresponding research-question documentation.

## Ethics

All analysed data originate from public GitHub repositories included
in SpecMine. Results are reported in aggregate, without identifying
individual developers.

Per-commit author data are not committed to the replication repository.

## Contributors

| Contributor | Responsibility |
|---|---|
| Pranav Kumaar Sridhar | RQ1: cohort construction, Git mining, competing-risks analysis, Cox models, sensitivity and validation |
| Prajwal Arage | RQ2: data preparation, task parsing, reference analysis, statistical tests and validation |
| Nitish Rathore | RQ3: marker detection, tool-text filtering, statistical analysis, validation and report coordination |

---

CS 520 · Fall 2026  
University of Massachusetts Amherst  
Team Claude Belters · December 15, 2026
