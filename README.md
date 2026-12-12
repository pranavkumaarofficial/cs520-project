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
commits from the same source up to the mining date (Nov 2026). Taking only development
activity from a second source would make every repo look like it dropped specs right
after the snapshot.

**Definitions.**

| Term | Definition |
|---|---|
| Spec commit | non-bot, non-merge commit on the default branch touching a path of *any* SDD tool (`.specify/`, `openspec/`, `.kiro/specs/`, `specs/**.md`, smaller tools), or a directory that holds a SpecMine spec file. Any tool counts, so switching tools is not dropout. |
| Development commit | non-bot, non-merge commit touching at least one non-spec, non-doc, non-lockfile path |
| Start | the repo's first spec commit |
| Gap | a fully observed window of G days (60 / **90** / 120) after a spec commit with no further spec commit |
| Event 1: spec dropout | first gap during which at least K = 5 development commits land |
| Event 2: project dormant | first gap with fewer than K development commits (the whole project went quiet) |
| Censored | no gap that ends before the mining date; censored at (mining date − G) |
| Event time | days from start to the last spec commit before the gap |
| Relapse | a spec commit after the gap |
| Removal | the last spec commit only deletes spec files |
| Native / retrofit | first spec commit within 14 days of repo creation / later |

Events 1 and 2 are **competing risks**. We report cumulative incidence (Aalen–Johansen)
for each, plus cause-specific log-rank tests by tool and by adoption mode.

**Cohort.** SpecMine repos whose dominant `spec_tool` is a real SDD workflow (OpenSpec,
Spec Kit, Kiro, other named tools, generic `specs/` folders). Path buckets
(`adhoc_other`, `docs_embedded`, `root_bare`) and agent command files named `spec.md`
(editor and agent command folders) are excluded. No forks, archived
repos or templates. The full run uses ≥10 stars, with sensitivity at 1 and 100.

**Validation.** (1) Recall of our path detector against SpecMine's own per-file commit
histories before the cutoff. (2) Manual labelling of 40 repos stratified by outcome.

## Run

```bash
python -m venv .venv && .venv/Scripts/pip install duckdb pandas pyarrow lifelines matplotlib
# data/specmine-official/data/*.parquet from https://github.com/shyamagarwal13/specmine-official
python -m rq1.cohort   --name sample          # cohort + filter funnel
python -m rq1.mine_git --name sample          # blobless clones -> out/commits/*.parquet (resumable)
python -m rq1.survival --name sample          # outcomes, summary tables, figures for G = 60/90/120
python -m rq1.validate --name sample          # detector agreement + spot-check sample
```

## Status

- [x] Pipeline on the 500-repo sample (not representative; star-curated): 330 repos analysed
- [x] Detector agreement: 99.6% recall on SpecMine's own pre-cutoff spec commits
- [x] Full SpecMine cohort, ≥10 stars: 1,231 repos, 1,192 analysed (Nov 13); detector recall 99.1%
- [ ] Kiro in the full run (needs repo metadata from the GitHub API)
- [ ] Precision check of the detector: it flags ~2.8x the commits SpecMine lists
- [ ] Cox model: tool + adoption mode + contributors + stars
- [ ] Manual spot check (40 repos), second rater on 10
- [ ] Freeze numbers (Nov 25)

## Threats

Survivorship (repos that deleted specs before July are not in SpecMine, so dropout rates
are lower bounds); repos deleted or made private since July (reported in the funnel);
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
themselves is removed? Method, results, validation and limitations: [RQ3_REPORT_SECTION.md](RQ3_REPORT_SECTION.md).
Slides: `results/RQ3_final_slides.md`. Status checklist: [RQ3_PLAN.md](RQ3_PLAN.md).

Full step-by-step guide: [RQ3_HOWTO.md](RQ3_HOWTO.md).

```bash
pip install pandas pyarrow numpy matplotlib
python scripts/rq3_download.py                                          # ~1.7 GB from Zenodo -> data/specmine-full/
python scripts/rq3_v2.py data/specmine-full results full --stars 10     # tables + sensitivity (~2 min)
python scripts/rq3_v2.py data/specmine-official results sample --stars 0   # sample, includes Kiro
python scripts/rq3_figure.py                                             # results/rq3_v2_raw_vs_stripped.png
```

- [x] Full corpus, filters, sensitivity (>=0/1/10/100 stars); Kiro on the sample only
- [x] Manual validation, 2 x 100 specs (labels by Claude), spot-check of 28 (1 corrected)
- [ ] Optional: a teammate labels ~20 for inter-rater agreement
