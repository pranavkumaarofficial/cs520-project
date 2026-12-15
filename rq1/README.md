# RQ1: Do Projects Keep Spec-Driving?

Part of *Plans Lag Code: Does Spec-Driven Development Stick?*
(CS 520 / MSR 2027 Mining Challenge).

**Owner:** Pranav Kumaar Sridhar.

**RQ1.** How often do repositories stop updating their specifications while
development continues, how quickly, and does this differ by SDD tool or
by how the tool was adopted?

## Data

SpecMine v1.0 (July 2026), Hugging Face Parquet mirror
`ShyAgarwal/specmine`, revision `ca682c6`.

The analysis uses the `spec_files` and `spec_file_commits` tables for
repository metadata, tool classification and historical specification
commits.

SpecMine's broad census cutoff is July 11, 2026. We extend the
observation period through December 2026 by re-mining cohort
repositories using blobless Git clones (`git clone --filter=blob:none`).

This provides both specification and development commits from the
same source. Extending only development activity beyond the dataset
cutoff would introduce artificial specification dropout.

The official 500-repository sample
(`shyamagarwal13/specmine-official`, commit `da606c8`) was used for
prototyping, not for the reported full-cohort estimates.

## Design

### Definitions

| Term | Definition |
|---|---|
| Spec commit (broad, main) | Non-bot, non-merge commit on the default branch touching a recognised SDD path (`.specify/`, `openspec/`, `.kiro/specs/`, `specs/**.md`, smaller tools), or a Markdown file in a directory containing a SpecMine specification. Test fixtures, templates, agent command folders and bare `docs/` paths are excluded. |
| Spec commit (strict, sensitivity) | Commit touching recognised tool directories or Spec Kit feature directories (`specs/NNN-name/`). |
| Development commit | Non-bot, non-merge commit touching at least one non-specification, non-documentation, non-lockfile path. |
| Start | Repository's first detected specification commit. |
| Gap | A fully observed window of G days (60, 90 or 120) following a specification commit without another specification commit. |
| Event 1: spec dropout | First qualifying gap containing at least K development commits (K = 5 in the main analysis). |
| Event 2: project dormancy | First qualifying gap containing fewer than K development commits. |
| Censored | No fully observed qualifying gap before the mining date; censored at mining date minus G. |
| Event time | Days from the first specification commit to the last specification commit before the qualifying gap. |
| Relapse | A subsequent specification commit after the qualifying gap. |
| One-shot | A repository whose first specification commit is followed by a qualifying inactivity gap. |
| Removal | The last specification commit before the gap only deletes specification files. |
| Native / retrofit | First specification commit within 14 days of repository creation / later. |

Specification commits from any recognised SDD tool are counted.
Switching between tracked tools therefore does not constitute dropout.

Dropout is an operational measure of sustained inactivity in tracked
specification files while development continues. It does not necessarily
indicate permanent abandonment of specification-driven development.

Event times represent the retrospectively identified onset of qualifying
inactivity, rather than the date on which the gap is confirmed.

### Cohort

Repositories are selected using their dominant `spec_tool` (the tool
associated with the largest number of specification files).

The main analysis includes:

- OpenSpec.
- GitHub Spec Kit.
- Generic `specs/` folders.
- Other named SDD tools, grouped together.

Unrelated path buckets (`adhoc_other`, `docs_embedded`, `root_bare`),
agent command files, forks, archived repositories and templates are
excluded.

Kiro is not included in the reported full-cohort analysis because
the full SpecMine release lacks the required repository metadata.
The `rq1/kiro_meta.py` utility supports metadata retrieval for
future analysis.

### Filter funnel

| Step | Repositories |
|---|---:|
| All repositories in the input table | 73,031 |
| Recognised SDD tool | 23,720 |
| Not fork / not archived | 23,720 |
| Not template | 23,597 |
| Has first specification date | 23,529 |
| At least 10 stars | 1,231 |
| Git history mined | 1,204 |
| **Analysed** | **1,192** |

Of the 39 repositories excluded after the star filter:

- 21 were no longer available on GitHub.
- 6 were too large to clone.
- 9 had no detected specification commit in Git.
- 3 had insufficient follow-up.

The main analysis uses repositories with at least 10 stars.
A sensitivity analysis on 315 repositories with at least 100 stars
was also completed. The ≥1-star cohort was not mined.

### Statistical analysis

Specification dropout and project dormancy are treated as competing
first events.

We report:

- Aalen–Johansen cumulative incidence estimates with 95% confidence
  intervals for both outcomes.
- Cause-specific Kaplan–Meier median times.
- Cause-specific log-rank tests by tool and adoption mode.
- Cause-specific Cox regression models.

The Cox models include tool, adoption mode, log stars, log author count
and log development activity in the 90 days preceding the first
specification commit.

The models examine associations between repository characteristics
and the cause-specific hazards of dropout and dormancy. They do not
establish causal effects of SDD tools.

Implementation: Python, DuckDB, pandas, lifelines and matplotlib.

## Results

Full SpecMine cohort, ≥10 stars, G = 90 days, K = 5.

### First observed outcomes

| Outcome | Repositories | Share |
|---|---:|---:|
| Spec dropout | 517 | 43.4% |
| Project dormancy | 399 | 33.5% |
| Right-censored | 276 | 23.2% |
| Total | 1,192 | 100% |

Percentages may not sum exactly to 100% because of rounding.

The cumulative incidence of specification dropout is:

- **27.9% [25.2, 30.6] at 90 days.**
- **37.7% [34.7, 40.7] at 180 days.**

The corresponding dormancy incidence is 23.9% and 27.4%.
The cause-specific median time to dropout is 118 days.

Of the 1,192 repositories, 151 (12.7%) experience a qualifying gap
immediately after their first specification commit.

Dropout is often temporary: 215 of the 517 dropout repositories
(41.6%) subsequently resume specification updates.

### Dropout by tool and adoption mode

Aalen–Johansen cumulative incidence, with 95% confidence intervals.

| Group | Repos | Dropout | Dormant | Censored | Dropout at 90 days | Dropout at 180 days |
|---|---:|---:|---:|---:|---|---|
| OpenSpec | 587 | 225 | 221 | 141 | 25.2% [21.6, 29.0] | 34.0% [29.8, 38.2] |
| Spec Kit | 341 | 160 | 107 | 74 | 30.9% [25.8, 36.1] | 40.3% [34.7, 45.8] |
| Generic `specs/` | 179 | 80 | 47 | 52 | 24.1% [17.5, 31.2] | 38.2% [30.4, 45.9] |
| Other named tools | 85 | 52 | 24 | 9 | 42.4% [31.7, 52.6] | 51.2% [40.3, 61.1] |
| Native adoption | 413 | 181 | 161 | 71 | 30.0% [25.5, 34.7] | 38.8% [34.0, 43.7] |
| Retrofit adoption | 779 | 336 | 238 | 205 | 26.8% [23.5, 30.2] | 37.2% [33.4, 40.9] |
| **Overall** | **1,192** | **517** | **399** | **276** | **27.9% [25.2, 30.6]** | **37.7% [34.7, 40.7]** |

The tool groups differ in cause-specific dropout rates
(log-rank p = 3.6e-5).

No statistically significant difference is detected between native
and retrofit adoption (log-rank p = 0.46).

### Cause-specific Cox regression

OpenSpec is the reference group for tool comparisons.

| Comparison | Hazard ratio | 95% CI |
|---|---:|---|
| Other named tools | 2.08 | [1.53, 2.81] |
| Spec Kit | 1.25 | [1.02, 1.54] |
| Generic `specs/` | 1.12 | [0.87, 1.45] |
| Adoption mode | 1.04 | [0.83, 1.29] |

After adjustment for the measured repository characteristics,
the other named tools and Spec Kit have higher cause-specific
dropout hazards than OpenSpec.

No statistically significant association with dropout is detected
for adoption mode, stars, prior author count or prior development
commits. Stars, authors and earlier development commits are
associated with dormancy (all p < 0.01).

The dropout model has a concordance of 0.56, indicating limited
discriminatory ability. Much of the variation in dropout remains
unexplained by the included predictors.

### Sensitivity analysis

| Configuration | Dropout incidence at 180 days |
|---|---:|
| Main analysis (G = 90, K = 5) | 37.7% |
| G = 60 days | 39.9% |
| G = 120 days | 35.8% |
| Strict specification detector | 41.2% |
| Ignore scaffolding-only commits | 37.8% |
| At least 100 stars (315 repos) | 41.4% [35.4, 47.3] |
| K = 1 development commit | 55.3% |
| K = 10 development commits | 29.6% |

The overall finding is relatively stable across alternative gap
durations and specification detector rules.

The estimated dropout incidence is more sensitive to the minimum
development activity threshold. Changing K also changes which
inactivity windows qualify as dropout rather than dormancy.

The between-tool difference remains statistically significant
across the reported sensitivity runs except in the ≥100-star
cohort (p = 0.11).

Full results: [../out/RESULTS.md](../out/RESULTS.md).

Report material: [../report/rq1.md](../report/rq1.md).

## Validation

Validation evaluates both the specification commit detector and
the repository-level outcome classifications.

Three checks are performed:

1. **Recall:** Comparison against SpecMine's per-file specification
   commit histories before the dataset cutoff.
2. **Precision:** A stratified sample of 90 commits identified only
   by our detector, weighted by the prevalence of each matching
   path rule.
3. **Outcome validation:** A sample of 40 repositories, with 10
   cases each from dropout, dropout followed by relapse, dormancy
   and censoring.

### Labelling methodology

The reported validation labels were assigned through manual,
AI-assisted inspection by Pranav Kumaar Sridhar, using Claude
to assist with examining commit diffs, repository histories and
the development activity within each observation window.

Cases were evaluated using predefined labelling rules documented
in [LABELING_GUIDE.md](LABELING_GUIDE.md).

Codex provided a separate comparison set of labels using a similar
rule set. Its labels are used for agreement analysis only, rather
than calculating the reported validation estimates.

The primary labelling process had access to Codex's aggregate
results, but not its individual case labels.

The reported agreement statistics therefore compare AI-assisted
manual labels with AI-generated comparison labels. They do not
constitute independent human–human inter-rater agreement.

### Detector validation

| Measure | Result |
|---|---|
| Recall on the official sample | 99.6% |
| Recall on the full cohort | 98.7% |
| Additional commits classified as specification activity | 81/90 |
| Weighted precision on additional commits | 94.1% [81.9, 96.6] |
| Label agreement | 95.6% |
| Cohen's kappa | 0.79 |

The weighted precision estimate applies to commits identified
only by our detector, accounting for the frequency of each
matching path rule.

### Outcome validation

| Classification | Supported by validation |
|---|---:|
| Dormancy | 10/10 |
| Censored | 10/10 |
| Dropout, including subsequent relapse | 10/20 |

Of the 20 sampled dropout cases:

| Interpretation | Cases |
|---|---:|
| Genuine dropout under the validation criteria | 10 |
| Planning continued outside tracked specification paths | 6 |
| Feature completed; subsequent work consisted of fixes or releases | 3 |
| Unclear | 1 |

The broader dropout interpretation is supported in 50% [30, 70]
of the sampled cases.

Agreement on dropout classifications is substantially lower than
on commit classifications: 11 of 20 cases (55%), with Cohen's
kappa of 0.25.

These results highlight the distinction between inactivity in
tracked specification files and abandonment of planning itself.

The reported cumulative incidence of 37.7% at 180 days therefore
describes tracked specification inactivity while development
continues, rather than the proportion of repositories that
permanently abandon specification-driven development.

The small, stratified validation sample and limited agreement
do not support directly extrapolating the 50% figure to the
entire cohort.

### Validation materials

- `out/precision_full.csv`
- `out/spotcheck_full_G90.csv`
- `out/validation_labels_full.json`
- `rq1/LABELING_GUIDE.md`

The validation sheets and scoring scripts are included in the
replication package.

## Run

Run all commands from the root of the replication repository.

### Environment

```bash
python -m venv .venv
```

Activate the virtual environment and install the dependencies:

```bash
pip install duckdb pandas pyarrow lifelines matplotlib scipy
```

### Data

Place the full SpecMine Parquet files in `data/full/`.

For the official sample:

```bash
git clone https://github.com/shyamagarwal13/specmine-official data/specmine-official
```

### Analysis

```bash
# Construct the main cohort
python -m rq1.cohort --name full --min-stars 10

# Mine repository histories using resumable blobless clones
python -m rq1.mine_git --name full

# Estimate competing-risks outcomes and generate figures
python -m rq1.survival --name full

# Detector recall, validation samples and supporting evidence
python -m rq1.validate --name full

# Cause-specific Cox regression models
python -m rq1.cox --name full

# Score the existing validation labels
python -m rq1.validate --name full --score

# Run the sensitivity grid and freeze the reported results
python -m rq1.freeze --name full
```

The validation scoring command evaluates the existing labels;
it does not independently reproduce the manual labelling process.

Additional `survival` options:

| Option | Purpose |
|---|---|
| `--min-dev 1 3 5 10` | Alternative development activity thresholds |
| `--detector strict` | Use the stricter specification detector |
| `--min-stars 100` | Restrict analysis to repositories with at least 100 stars |
| `--obs-end 2026-11-13` | Cap follow-up at a specified date |
| `--no-figures` | Skip figure generation |

## Outputs

| Output | Contents |
|---|---|
| `out/RESULTS.md` | Frozen results and sensitivity summary |
| `out/funnel_full.json` | Cohort construction and filter funnel |
| `out/summary_full_G{60,90,120}.csv` | Competing-risks estimates by gap duration |
| `out/cox_full_G90.csv` | Cause-specific Cox regression results |
| `out/precision_full.csv` | Additional-commit validation sample and labels |
| `out/spotcheck_full_G90.csv` | Repository outcome validation sample and labels |
| `out/validation_labels_full.json` | Recorded validation labels |
| `out/figures/cif_*_full_G*.png` | Cumulative incidence figures |
| `out/commits/*.parquet` | Mined per-commit histories (gitignored) |

Large intermediate files and per-commit author data are excluded
from version control and regenerated through the mining pipeline.

## Status

- [x] Pipeline evaluated on the official 500-repository sample
- [x] Full ≥10-star cohort: 1,192 repositories analysed
- [x] Detector recall and precision evaluation
- [x] Competing-risks survival analysis
- [x] Cause-specific Cox regression models
- [x] Gap-duration sensitivity (60, 90 and 120 days)
- [x] Development activity threshold sensitivity
- [x] Strict detector and scaffolding sensitivity
- [x] ≥100-star cohort sensitivity
- [x] Manual, AI-assisted validation of 90 commits and 40 repositories
- [x] Comparison labels and agreement analysis
- [x] Results frozen December 15, 2026
- [ ] Independent human second-rater validation
- [ ] Kiro included in the full-cohort analysis
- [ ] Full ≥1-star cohort analysis

## Threats to validity

### Construct validity

The absence of specification commits for G days while at least
K development commits occur is a proxy for specification dropout.

Some repositories continue planning outside tracked tool directories,
while others complete a feature and subsequently perform fixes,
maintenance or releases without updating specifications.

Agent-authored commits also count as development activity under
the non-bot commit definition.

The dropout estimate depends substantially on the minimum
development activity threshold.

### Internal validity

Validation was performed through manual inspection with AI assistance,
with Codex providing comparison labels.

AI assistance may introduce systematic interpretation errors.
The low agreement on repository-level dropout classifications
limits confidence in conclusions about abandonment beyond the
tracked specification files.

An independent human second rater would strengthen the validation.

### External validity

SpecMine contains specifications present at the July 2026 crawl.
Repositories that removed their specifications before the crawl
are therefore absent, potentially introducing survivorship bias.

Repositories that became unavailable after the snapshot and
repositories that could not be cloned are excluded and documented
in the filter funnel.

The main cohort is restricted to public repositories with at
least 10 stars. Only the ≥100-star sensitivity cohort was
completed for RQ1.

Most specification adoption occurred in 2026, resulting in
relatively short follow-up. Git mining extends the observation
period through December 2026, but longer-term abandonment
remains outside the scope of this study.

Only default-branch history is analysed.

Kiro is excluded from the reported full-cohort results.

### Conclusion validity

Tool comparisons involve different repository populations and
workflow conventions. For example, OpenSpec's archive workflow
updates living specifications, whereas Spec Kit typically
organises specifications around individual features.

These differences may influence measured specification activity
independently of whether teams continue using SDD.

The Cox models identify observational associations, not causal
effects. The dropout model's concordance of 0.56 indicates that
much of the variation remains unexplained.

The results should be interpreted as evidence of interruptions
in tracked specification maintenance, rather than permanent
abandonment of specification-driven development.

## Use of AI assistants

RQ1 was designed and implemented under the direction of
Pranav Kumaar Sridhar, with Claude assisting in implementation,
debugging and analysis.

Codex assisted with auditing the implementation and identified
an error in the initial spot-check sampling procedure, which
was subsequently corrected.

The validation of 90 commits and 40 repositories was performed
manually by Pranav Kumaar Sridhar with Claude's assistance.
Codex provided comparison labels for agreement analysis.

The limitations of AI-assisted validation and the interpretation
of agreement statistics are documented in the final report.

## Ethics

All analysed data originate from public GitHub repositories
included in the SpecMine dataset.

Results are reported in aggregate without identifying individual
developers. Per-commit author data are not committed to the
replication repository.

---

**Owner:** Pranav Kumaar Sridhar

CS 520 Final Project, Fall 2026  
University of Massachusetts Amherst  
Team Claude Belters · MSR 2027 Mining Challenge
