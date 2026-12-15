# RQ1: Spec dropout

Owner: Pranav Kumaar Sridhar · Status: frozen Dec 15, 2026 · Code: `rq1/`

Main cohort (≥10 stars), G = 90 days, K = 5, unless stated. All numbers are generated into
`out/RESULTS.md`. **All RQ1 validation labels were assigned by AI assistants, not people (§3, §5).**

## 1. Question and answer [report: Introduction, Abstract]

- **RQ1 (verbatim):** How often do repositories stop updating their specs while development
  continues, how quickly, and does it differ by SDD tool or by how the tool was adopted?
- **One-sentence answer:** Often and early: 27.9% [25.2, 30.6] of 1,192 repositories stop
  updating the spec files we track within 90 days of their first spec commit while code work
  continues, and 37.7% [34.7, 40.7] within 180 days.
- **Supporting findings:**
  - Stopping is not always giving up on planning. In 20 sampled dropouts, AI raters' first
    labels call 10 true dropouts; 6 kept planning in places we do not track.
  - Stopping is often temporary: 215 of 517 dropouts (41.6%) later commit to specs again.
  - Smaller named tools lose specs at about twice OpenSpec's rate (hazard ratio 2.08
    [1.53, 2.81]). Spec Kit is modestly higher (1.25 [1.02, 1.54]).
  - Adoption mode, stars, team size and prior activity do not predict dropout.
- **Relation to the MSR 2027 challenge** (`shared.md` §4): direction **5 (lifecycle, evolution
  and abandonment)**: "how often are specs abandoned …, and what predicts abandonment?"

## 2. Data and cohort [report: Methodology]

- **Source:** SpecMine v1.0, Hugging Face mirror `ShyAgarwal/specmine`, revision
  `ca682c69725fd476cd8a44bf39f1a4ba6969e67c` (checked by SHA-256). Tables: `spec_files`,
  `spec_file_commits`.
- **Extra data:** blobless git clones of every cohort repository, mined Dec 5 and Dec 15, 2026.
  Each repository is followed up to its own mining date.
- **Funnel** (`out/funnel_full.json`, `out/RESULTS.md`; unit: repositories):

| step | repositories |
|---|---|
| all | 73,031 |
| SDD workflow tool | 23,720 |
| not a fork, archived or template | 23,597 |
| has a first spec date | 23,529 |
| ≥10 stars | 1,231 |
| mined (21 no longer on GitHub, 6 over 1.5 GB) | 1,204 |
| **analysed** (9 with no spec commit in git, 3 too young) | **1,192** |

- **N per analysis:** main, K, G and Cox 1,192; strict detector 1,080; ≥100 stars 315;
  detector recall 19,698 commits; label validation 90 commits and 40 repositories.
- Kiro is not included: the release has no Kiro repository table. The ≥1-star run was not done.

## 3. Method [report: Methodology]

| term | definition |
|---|---|
| spec commit | non-bot, non-merge commit on the default branch touching a path of any SDD tool, or a markdown file in a directory that holds a SpecMine spec |
| development commit | non-bot, non-merge commit touching a file that is not a spec, document or lockfile |
| start | first spec commit |
| gap | 90 days (60, 120) after a spec commit with no further spec commit |
| spec dropout | first gap, with at least K = 5 development commits in it |
| project dormant | first gap, with fewer than K |
| censored | no completed gap by the mining date |
| relapse | a spec commit after the gap |
| native / retrofit | first spec commit within 14 days of repository creation / later |

- **Pipeline:** `cohort.py` (filters) → `mine_git.py` (clone, classify commits) → `survival.py`
  (outcomes, incidence) → `validate.py` (recall, samples, scoring) → `cox.py` → `freeze.py`.
- **Statistics:** dropout and dormancy are competing risks. Aalen–Johansen cumulative incidence
  with 95% CIs; cause-specific log-rank tests; cause-specific Cox models with covariates fixed
  at the start (tool, adoption, log stars, log authors and log development commits in the 90
  days before). No covariate in the main models fails the Schoenfeld test at p < 0.01.
- **Validation design:**
  - *Recall:* share of SpecMine's own spec commits that our detector finds.
  - *Precision:* 90 commits that only our detector flags, stratified by path rule (seed 520),
    then weighted by how common each rule is.
  - *Outcomes:* 40 repositories, 10 per outcome (dropout, dropout with relapse, dormant, censored).
- **Who labelled: two AI assistants. No person labelled any RQ1 case.**
  - Rater 1, Claude, read the commit diffs and every commit in each gap, using rules written
    beforehand (`rq1/LABELING_GUIDE.md`). Its labels give the reported rates.
  - Rater 2, Codex, labelled the same cases earlier and separately, from commit messages, paths
    and some diffs, with a slightly different rule set (its "correct dormant" and "correct
    censored" labels are mapped to ours).
  - The raters are not fully independent: Claude had seen Codex's overall totals, though not its
    case labels, before labelling.
  - The `labelled_by` columns in both sheets record this per row.

## 4. Results [report: Results]

**Table [main]. Dropout is common for every tool and highest for the smaller ones**
(`out/summary_full_G90.csv`; CIF = cumulative incidence, 95% CI):

| group | repos | dropout, 90 d | dropout, 180 d | dormant, 180 d |
|---|---|---|---|---|
| OpenSpec | 587 | 25.2% [21.6, 29.0] | 34.0% [29.8, 38.2] | 31.1% |
| Spec Kit | 341 | 30.9% [25.8, 36.1] | 40.3% [34.7, 45.8] | 25.3% |
| generic `specs/` | 179 | 24.1% [17.5, 31.2] | 38.2% [30.4, 45.9] | 22.3% |
| other named tools | 85 | 42.4% [31.7, 52.6] | 51.2% [40.3, 61.1] | 21.5% |
| native | 413 | 30.0% [25.5, 34.7] | 38.8% [34.0, 43.7] | 33.9% |
| retrofit | 779 | 26.8% [23.5, 30.2] | 37.2% [33.4, 40.9] | 23.9% |
| **all** | **1,192** | **27.9% [25.2, 30.6]** | **37.7% [34.7, 40.7]** | **27.4%** |

**Figure [main]:** `out/figures/cif_tool_full_G90.png`. Smaller named tools lose specs fastest;
the three large groups overlap.

- **Dropout is the most common ending.** By the mining date 517 repositories had dropped specs
  (43.4%), 399 were dormant (33.5%) and 276 were censored (23.2%).
- **It is often temporary.** 215 of 517 dropouts (41.6%) and 97 of 399 dormant repositories
  (24.3%) made a later spec commit; the median wait is 134 days.
- **Tools differ** (log-rank p = 3.6 × 10⁻⁵). Against OpenSpec, with covariates
  (`out/cox_full_G90.csv`): other named tools HR 2.08 [1.53, 2.81], p = 2.4 × 10⁻⁶; Spec Kit
  1.25 [1.02, 1.54], p = 0.033; generic folders 1.12 [0.87, 1.45], p = 0.39.
- **Adoption mode does not matter for dropout** (log-rank p = 0.46; HR 1.04 [0.83, 1.29]).
- **What predicts dormancy does not predict dropout.** Stars, authors and earlier commits all
  lower the dormancy hazard (p < 0.01); none is related to dropout (p > 0.18).

## 5. Validation and sensitivity results [report: Results]

**Detector.** Recall 98.7% on 19,698 SpecMine commits. SpecMine lists only 32% of the commits we
flag, so we checked the rest: 81 of 90 sampled commits are real spec activity (AI labels), or
94.1% [81.9, 96.6] weighted by path rule. The weak rule is `.specify/` (9 of 14): it also matches
Spec Kit scripts, templates and settings.

**Outcomes (AI labels, `out/spotcheck_full_G90.csv`).**

| outcome called | sampled | result |
|---|---|---|
| dropout | 20 | 10 true dropouts (50% [30, 70]); 6 moved planning elsewhere; 3 feature complete, then only fixes and releases; 1 unclear |
| dormant | 10 | 10 right |
| censored | 10 | 10 right |

- "Moved" means planning files in places the detector does not track, such as `plans/`,
  `docs/android/`, `.wdd/` and `.sisyphus/`. These repositories left the tracked spec
  folders but did not stop planning.
- **The two AI raters agree on commits (95.6%, κ = 0.79) but poorly on dropouts (11 of 20,
  κ = 0.25).** The main difference is planning outside the tracked folders, which rater 1 looked
  for across all files. Over all 40 repositories: 72.5%, κ = 0.65. Treat the 50% as a rough
  figure until a person has labelled the sample.
- **Effect on the headline:** 37.7% is the share that stop updating *tracked spec files*. The
  share that stop planning altogether is lower; the sample is too small to say by how much.

**Sensitivity** (180-day dropout; `out/RESULTS.md`):

| setting | dropout | tool difference |
|---|---|---|
| main (G = 90, K = 5) | 37.7% [34.7, 40.7] | p < 0.001 |
| G = 60 / G = 120 | 39.9% / 35.8% | p < 0.001 / p = 0.001 |
| K = 1 / 3 / 10 | 55.3% / 44.7% / 29.6% | p < 0.001 |
| strict detector | 41.2% [38.0, 44.3] | p < 0.001 |
| commits that only touch tool scaffolding ignored | 37.8% [34.8, 40.7] | p < 0.001 |
| ≥100 stars (n = 315) | 41.4% [35.4, 47.3] | p = 0.11, not significant |

The rate moves little with the gap length or detector but a lot with K, because K decides
whether a quiet project counts as dropout or dormant.

## 6. Threats to validity [report: Discussion]

| threat | type | mitigation or remaining effect |
|---|---|---|
| Planning moves to files we do not track | construct | 6 of 20 sampled dropouts; pushes dropout up; headline worded as "tracked spec files" |
| K = 5 is a choice | construct | K = 1 to 10 reported (55% to 30%) |
| AI labels, no human rater, low agreement on dropouts | internal | stated wherever used; two AI raters; rules and per-row raters published |
| Tool scaffolding counted as spec work | construct | weighted precision 94%; sensitivity run unchanged |
| Repositories that deleted specs before July 2026 are missing | external | pushes dropout down |
| 27 repositories gone or too large | external | 2.2% of the cohort |
| Short follow-up | conclusion | censoring; claims limited to about 180 days |
| Agent-authored commits count as development | construct | cannot be separated reliably |
| Only default branches; Kiro missing; ≥10 stars | external | stated; ≥100-star run reported |

## 7. Meaning, limitations and future work [report: Discussion, Conclusion]

- Dropping specs is a habit change, not a sign of a failing project: what predicts a project
  going quiet does not predict dropout.
- **Supports "plans lag code"?** Yes for tracked spec files. Less strongly for planning in
  general, because some teams plan elsewhere and many come back.
- **Future work:** human labels for the 130 cases; track planning files outside tool folders;
  add Kiro.

## 8. Reproduction [report: Methodology footnote; replication package]

Commands are in `README.md`. Mining 1,231 repositories needs network access and takes roughly 30 to 40 minutes with 8 workers (359 repositories took under 10); `python -m rq1.freeze --name full` then regenerates `out/RESULTS.md`, the summaries,
Cox tables and figures. `python -m rq1.validate --name full --score` recomputes label results.

## 9. Slide content [slides]

See slides 4 and 5 in `slides.md`.

## 10. Claims guard [for the drafting agent]

- **Safe to claim:** the cumulative incidences with CIs, as "stop updating tracked spec files";
  smaller named tools drop out faster than OpenSpec; adoption mode makes no detectable difference.
- **Do NOT claim:** that 37.7% stop planning; that dropout is permanent; that rates are lower
  bounds; that RQ1 has manual or human validation; that a tool *causes* dropout; that tool
  differences hold at ≥100 stars.
- **References for this RQ:** Kaplan and Meier 1958, Mantel 1966, Cox 1972, Aalen and Johansen
  1978 (full entries in `shared.md` §6).
