# RQ3 – Unfinished specs: how much is the tool's, how much is the human's?

## Method
1. **Flag.** A spec is flagged if a line outside a code fence contains an unfinished marker. Two definitions:
   - *broad* (first version): TBD, TBA, TODO, FIXME, XXX, NEEDS CLARIFICATION, "to be determined", Lorem ipsum, Spec Kit template tokens.
   - *strict* (reported): placeholders (TBD, TBA, template tokens), TODO/FIXME **only as a marker** (`TODO:`, `TODO(`, `[TODO]`, line-initial), upper-case `NEEDS CLARIFICATION`. Ignored: XXX (an ID notation such as `FS-XXX`), quoted text, inline code, negations ("no TODO found"), tool tags (`@MX:TODO`), and sentences that talk about markers. These exclusions came from the first manual validation round (below).
2. **Strip tool text.** Remove (a) OpenSpec's auto-written Purpose line (`TBD - created by archiving change X. Update Purpose after archive.` and variants such as `TBD — restored after delta-sync structural cleanup. Update Purpose with ...`) and (b) any marker line repeated verbatim in ≥5 specs across ≥3 repositories (155 lines on the full data, mostly Spec Kit template text). Recompute flags.
3. **Cohort.** Full SpecMine v1.0 (470,795 specs), SDD tools only (path buckets dropped), not archived, not a template, not tiny, ≥10 stars → 52,697 specs in 1,340 repositories. Sensitivity at ≥0, ≥1, ≥100 stars. Forks are already excluded by the dataset.
4. **Intervals.** 95% percentile bootstrap resampling repositories (2,000 draws), because specs cluster in repositories. Groups with fewer than ~20 repositories have unreliable intervals and are not plotted.

## Results (full data, ≥10 stars, strict definition)

| Tool / role | Specs (repos) | Raw flagged | After removing tool text |
|---|---|---|---|
| OpenSpec / living | 9,779 (465) | 34.0% [27.4, 40.6] | **0.4%** [0.2, 0.7] |
| OpenSpec / archived | 25,209 (448) | 0.3% [0.0, 0.6] | 0.0% [0.0, 0.1] |
| OpenSpec / change proposal | 4,774 (355) | 0.0% [0.0, 0.1] | 0.0% [0.0, 0.1] |
| Spec Kit / feature | 3,481 (353) | 4.9% [3.1, 6.9] | **3.1%** [1.7, 4.8] |
| Spec Kit / config (agent command files) | 1,717 (24) | 1.0% [0.1, 18.8] | 0.2% [0.1, 4.5] |
| Generic `specs/` | 3,600 (241) | 4.3% [2.3, 7.1] | 1.5% [0.6, 2.4] |
| Claude Code / config | 112 (78) | 6.2% [1.7, 12.5] | 5.4% [1.0, 11.2] |
| All SDD specs | 52,697 (1,340) | 7.3% [5.7, 9.1] | **0.6%** [0.4, 0.8] |

Other tools (Conductor, Kitty, MoAI, dot_specs, OpenCode, Codex, Trae) have ≤6 to 46 repositories and are in `rq3_v2_full_main.csv` with that caveat. Kiro has no full-corpus text (the Zenodo release ships `kiro_files` as metadata only), so it is reported on the 500-repo sample only, at any star count: 0.0–0.4% flagged per artifact kind (requirements 0.3%, design 0.3%, tasks 0.4%, bugfix 0.0%), in 81–82 repositories.

**Findings**
- **OpenSpec: the signal is the tool.** About one third of living specs carry the auto-written `TBD` Purpose line; after removing it, 0.4% are unfinished. Archived specs and change proposals are essentially clean.
- **Spec Kit: the signal is the human.** Only about a third of the flags are template text (4.9% → 3.1%). What remains is mostly open `[NEEDS CLARIFICATION CL-00N]` items that nobody closed (2.0% of feature specs), plus TBDs.
- **Overall**, removing tool text turns a 7.3% raw rate into 0.6%, so raw "unfinished" counts overstate human-left unfinished work roughly twelve-fold on this cohort.
- **Sensitivity.** OpenSpec living after stripping: 0.9% (all stars), 1.1% (≥1), 0.4% (≥10), 0.2% (≥100). Spec Kit feature: 2.9%, 2.7%, 3.1%, 3.9% (CI wide at ≥100). The conclusions hold across thresholds; more-starred repositories leave fewer OpenSpec TBDs.

## Validation (manual, n = 100 per round)
Labels were assigned by Claude from each spec's flagged lines (`results/rq3_v2_validation_round*.csv`, column `label`). A spot-check of 28 labels against the full spec text (`results/rq3_v2_spotcheck.csv`) agreed on 27 and corrected 1 (round 2, id 46, now `human_unfinished`). The spot-check was done by the same labeler, so it is a consistency check, not inter-rater agreement.

| Round | Draw | Residual flags that are truly human-left | Dropped by strict that were really unfinished | Stripped lines that were really tool text |
|---|---|---|---|---|
| 1 | sample repos, broad rules | 21/50 = 42% [29, 56] | 1/25 wrongly dropped | 24/25 |
| 2 | **held-out repositories** (not in the 500-repo sample), final rules | **38/50 = 76%** [63, 86] | 2/25 wrongly dropped (92% correct) | **25/25** |

- Round 1 showed that the first rules over-counted: 27 of 50 residual flags were OpenSpec Purpose-line variants the stripper missed, and 2 were not unfinished text. The strip pattern and the strict flag were fixed.
- Round 2 draws from repositories outside the 500-repo sample (so it was not the data the rules were tuned on), with a different seed. Remaining false positives (12/50) are mostly sentences that instruct readers to mark TBD/NEEDS CLARIFICATION or that discuss TODOs. Two genuine TODO/TBD lines were dropped because "marker" appears in a repository or file name; this is left as a known limitation to keep the validated rules unchanged.
- The 100-spec plan was met as two rounds of 100. Reported unfinished rates are therefore reasonably but not perfectly precise: the residual strict rate overstates human-left unfinished text by about a quarter.
- **One repository drives a sensitivity.** The variant `TBD — restored after delta-sync structural cleanup. Update Purpose with ...` occurs in 268 living specs, all in a single repository (`tatargabor/set-core`), so it is a project-specific script or agent, not OpenSpec itself. It is still machine-written Purpose boilerplate and is stripped. Counting it as human-left instead would raise OpenSpec living from 0.4% to 3.2% [0.3, 8.8]; the OpenSpec conclusion (a third of living specs carry tool text, few carry human-left markers) holds either way. The main OpenSpec line (`TBD - created by archiving change ...`) occurs in 20,240 specs across 2,600+ repositories.

## Limitations
- Survivorship: SpecMine only holds specs present at crawl time, so rates describe surviving specs.
- A marker line is an indirect proxy for "unfinished". The strict flag still includes some sentences about markers (24% of residual flags in round 2).
- Tool text is identified by Purpose-line patterns and a frequency catalogue (≥5 specs, ≥3 repos). Tools used by very few repositories have no catalogue entries, so their residual rates are upper bounds.
- Kiro on the sample only; no full-corpus Kiro text.
- Groups with few repositories (Codex, OpenCode, Kitty, MoAI, dot_specs) have intervals that are not meaningful.

## Reproduce
Step-by-step guide: [RQ3_HOWTO.md](RQ3_HOWTO.md).
```
python scripts/rq3_download.py                                          # ~1.7 GB, only the files RQ3 needs
python scripts/rq3_v2.py data/specmine-full results full --stars 10      # also writes sensitivity tables
python scripts/rq3_v2.py data/specmine-official results sample --stars 0  # Kiro, sample
python scripts/rq3_validation_draw.py results/rq3_v2_full_flags.parquet data/specmine-official/sample_repos.txt results/rq3_v2_validation_roundN.csv SEED
python scripts/rq3_figure.py
```
Data: `spec_files.parquet`, `spec_content_features.parquet` and `specs.jsonl.gz` from the SpecMine v1.0 Zenodo archive (doi 10.5281/zenodo.22102779) in `data/specmine-full/`; the 500-repo sample in `data/specmine-official/`.
