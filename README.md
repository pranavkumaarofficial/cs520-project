# RQ1: Do projects keep spec-driving?

Part of *Plans Lag Code: Does Spec-Driven Development Stick?* (CS 520 / MSR 2027 Mining Challenge).

> **Report and slides material:** [report/](report/README.md) has one file per RQ plus shared
> content, written so an AI agent can draft the paper and the slides. RQ owners: copy
> `report/TEMPLATE_rq.md` to `report/rqN.md` (example: `report/rq2.md`).

**RQ1.** How often do repositories stop updating their specs while development continues,
how quickly, and does it differ by SDD tool or by how the tool was adopted?

## Design

**Follow-up past the snapshot.** SpecMine's commit histories stop at 2026-07-11. We re-mine
every cohort repo from a blobless git clone, which gives spec commits *and* development
commits from the same source up to the mining date (Dec 2026). Taking only development
activity from a second source would make every repo look like it dropped specs right
after the snapshot.

**Definitions.**

| Term | Definition |
|---|---|
| Spec commit (broad, main) | non-bot, non-merge commit on the default branch touching a path of *any* SDD tool (`.specify/`, `openspec/`, `.kiro/specs/`, `specs/**.md`, smaller tools), or a markdown file in a directory that holds a SpecMine spec file (test fixtures, templates, agent command folders and bare `docs/` excluded). Any tool counts, so switching tools is not dropout. |
| Spec commit (strict, sensitivity) | only tool folders (`.specify/`, `openspec/`, `.kiro/specs/`, smaller tools) and Spec Kit feature folders `specs/NNN-name/` |
| Development commit | non-bot, non-merge commit touching at least one non-spec, non-doc, non-lockfile path |
| Start | the repo's first spec commit |
| Gap | a fully observed window of G days (60 / **90** / 120) after a spec commit with no further spec commit |
| Event 1: spec dropout | first gap during which at least K = 5 development commits land |
| Event 2: project dormant | first gap with fewer than K development commits (the whole project went quiet) |
| Censored | no gap that ends before the mining date; censored at (mining date − G) |
| Event time | days from start to the last spec commit before the gap |
| Relapse | a spec commit after the gap |
| Removal | the last spec commit before the gap only deletes spec files |
| Native / retrofit | first spec commit within 14 days of repo creation / later |

Events 1 and 2 are **competing risks**. We report cumulative incidence (Aalen–Johansen,
95% CI) for each, cause-specific log-rank tests by tool and by adoption mode, and
cause-specific Cox models with covariates fixed at the start: tool, adoption mode,
log stars, log human authors and log development commits in the 90 days before the
first spec commit. Proportional hazards are checked with Schoenfeld tests.

**Cohort.** SpecMine repos whose dominant `spec_tool` is a real SDD workflow (OpenSpec,
Spec Kit, Kiro, other named tools, generic `specs/` folders). The full release has no
Kiro repo table, so `rq1.kiro_meta` fetches it from the GitHub GraphQL API (stars as of
the fetch, not July), and Kiro start dates come from git. Path buckets
(`adhoc_other`, `docs_embedded`, `root_bare`) and agent command files named `spec.md`
(editor and agent command folders) are excluded. No forks, archived
repos or templates. The full run uses ≥10 stars, with sensitivity at 1 and 100.

**Validation.** (1) Recall of both detectors against SpecMine's own per-file commit
histories before the cutoff. (2) Precision: commits only we flag, broken down by the path
rule that matched, with a stratified sample of 90 for labelling. (3) Labels for
40 repos stratified by outcome.

> **The labels were assigned by AI assistants, not people.** Claude is the first rater (its labels
> give the reported rates) and Codex the second (agreement only). See the `labelled_by` columns in
> `out/precision_full.csv` and `out/spotcheck_full_G90.csv`, and the rules in
> [rq1/LABELING_GUIDE.md](rq1/LABELING_GUIDE.md). Treat the results as provisional until a person
> has labelled the samples.

## Run

```bash
python -m venv .venv && .venv/Scripts/pip install duckdb pandas pyarrow lifelines matplotlib
# data/full/*.parquet: the full SpecMine release; data/specmine-official/data: the sample

python -m rq1.cohort   --name full --min-stars 10
python -m rq1.mine_git --name full              # blobless clones -> out/commits/*.parquet (resumable)
python -m rq1.survival --name full              # outcomes, summaries, CIF figures, G = 60/90/120
python -m rq1.validate --name full              # recall, precision sample, spot-check sample + evidence
python -m rq1.cox      --name full              # cause-specific Cox models
python -m rq1.validate --name full --score      # label results; run before freeze
python -m rq1.freeze   --name full              # whole grid -> out/RESULTS.md
```

`survival` options: `--min-dev 1 3 5 10`, `--detector strict`, `--min-stars 100`,
`--obs-end 2026-11-13` (cap follow-up), `--no-figures`.

## Status

- [x] Pipeline on the 500-repo sample (not representative; star-curated): 330 repos analysed
- [x] Detector agreement: 99.6% recall on SpecMine's own pre-cutoff spec commits
- [x] Full SpecMine cohort, ≥10 stars: 1,231 repos, 1,192 analysed (Dec 15); detector recall 98.7%
- [x] Cox models, strict detector, K and ≥100-star sensitivity
- [x] Precision sample (90 commits) and outcome sample (40 repos): AI labels, two AI raters
- [x] Numbers frozen Dec 15: [out/RESULTS.md](out/RESULTS.md); write-up: [report/rq1.md](report/rq1.md)
- [ ] Human labels for both samples
- [ ] Kiro in the full run: `rq1/kiro_meta.py` fetches repo metadata, not used in these results
- [ ] ≥1-star cohort

## Threats

AI-assigned labels; teams that plan in files we do not track count as dropouts; survivorship (repos that deleted specs before July are not in SpecMine); repos deleted or made private since July (reported in the funnel);
default branch only; agent-authored commits count as development; short follow-up
(adoption is mostly 2026); tool rhythms differ (OpenSpec archives touch living specs on
every change, Spec Kit writes per feature).

---

# RQ2: Checkbox honesty

Do checked-off OpenSpec tasks point to code that exists, and how often do unchecked tasks or
finished changes lag behind work already done? Design, results, validation and threats:
[rq2/README.md](rq2/README.md). Figure: `out/figures/rq2_exists_full.png`.

```bash
python -m rq2.fetch                        # full tables from Hugging Face (~1.1 GB)
python -m rq2.build    --name full         # parse tasks.md, join task-to-code refs
python -m rq2.analyze  --name full         # cross-tab, rates, sensitivity (>=1/10/100 stars)
python -m rq2.stats    --name full         # checked vs unchecked tests (bootstrap, chi-square, Cohen's h)
python -m rq2.validate --name full --score # precision of the validation labels
```

- [x] Full corpus (>=10 stars: 37,233 task references, 442 repos), sensitivity at 1 and 100
- [x] Validation: 100 "checked but missing" cases, precision 33%; 60 action tags, 83% (labels by Kiro)
- [x] Second rater on 20 cases: 95% agreement (kappa 0.93); 100% on confirmed vs not

---

# RQ3: Unfinished specs

How many specs carry unfinished markers (TBD, TODO, `[NEEDS CLARIFICATION]`) once text the tools write
themselves is removed? Design, results, tests, validation and threats: [rq3/README.md](rq3/README.md).
Figure: `out/figures/rq3_raw_vs_stripped.png`.

```bash
pip install pandas pyarrow numpy scipy matplotlib
python -m rq3.download                        # ~1.7 GB from Zenodo -> data/specmine-full/
python -m rq3.flags    --name full --stars 10 # flags, tables, sensitivity (~3 min)
python -m rq3.flags    --name sample --stars 0   # sample, includes Kiro
python -m rq3.stats    --name full            # raw vs stripped, tool contrasts (bootstrap, permutation, McNemar)
python -m rq3.validate --score                # validation precision, Fisher test
python -m rq3.figure
```
