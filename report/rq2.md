# RQ2: Checkbox honesty in OpenSpec task lists

Owner: Prajwal Arage · Status: frozen Nov 14, 2026 · Code: `rq2/` (details in `rq2/README.md`)

All numbers are for the main cohort (repos with ≥10 stars) unless stated otherwise.
Source files are under `out/`.

## 1. Question and answer [report: Introduction, Abstract]

- **RQ2 (verbatim):** In OpenSpec task lists, do checked-off tasks point to code that
  exists, and how often do unchecked tasks or finished changes lag behind work already done?
- **One-sentence answer:** Checkboxes mostly tell the truth. 92.8% of checked "create"
  tasks name a file that exists, against 47.1% of unchecked ones. Only about **1.5%** of
  checked create/update tasks name a file that never appeared, once false alarms are removed
  by manual validation. The lag runs the other way: boxes trail the code, and archived
  ("finished") changes often keep open tasks.
- **Supporting findings:**
  - 65.0% of *unchecked* create tasks in archived changes name a file that already existed
    when the change was archived: the box lags the code.
  - 14.4% of archived changes still hold at least one open task (in 54% of repos). About
    45% of those open tasks are verification or testing steps.
  - 40.9% of active (not archived) changes have every task checked: finished but never closed.
  - The automatic "checked but missing" signal is mostly a timing artefact. Precision is 33%
    on 100 validated cases, with 95% agreement between two raters.
- **Relation to the MSR 2027 challenge** (see `shared.md` §4): this directly answers suggested
  direction **3 (spec–code relationship)**: "A spec names the files it expects to change. How
  often does that code actually exist?" It also answers part of direction **5 (lifecycle,
  abandonment)**: "open tasks that never close".

## 2. Data and cohort [report: Methodology]

- **Source:** SpecMine v1.0 (July 2026 snapshot), Hugging Face Parquet mirror
  `ShyAgarwal/specmine`, revision `ca682c69725fd476cd8a44bf39f1a4ba6969e67c` (Aug 25, 2026).
  Tables used:
  - `openspec_code_refs`: 435,401 task-to-code references. Each has a checked flag
    (`task_done`) and whether the named path existed in the git tree at the anchor commit
    (`exists_at_anchor`).
  - `openspec_artifact_files`: 93,061 `tasks.md` files with raw content.
  - `spec_files`: repo metadata (stars, fork, archived, template, tool).

  Development and prototyping used the official 500-repo sample (GitHub
  `shyamagarwal13/specmine-official`, commit `da606c8`). The sample is star-curated and not
  representative, so it is not used for any reported number.
- **Extra data (validation only):** blobless git clones of the 66 repos in the validation
  sample, mined Nov 13, 2026 (tree at the anchor commit, file add and delete history, tree at HEAD).
- **Anchor commit** (SpecMine's definition, checked by us): the last commit touching the
  change's spec files. On the sample it was the latest spec commit of the change folder for
  4,500 of 4,531 changes. For archived changes it is the archive commit, so "exists at
  anchor" means "existed when the change was closed".
- **Filter funnel** (`out/rq2_funnel_full.json`, `out/rq2_build_full.json`) [main: merge
  into the shared funnel table]:

| step | references | repos |
|---|---|---|
| all task-to-code references in SpecMine | 435,401 | 7,076 |
| drop copied `tasks.md` (same content in another repo or twice in one repo; 3,365 of 93,061 files) | 420,436 | 7,007 |
| repo filters: no fork, template, archived repo or app generator | 418,424 | 6,976 |
| stars ≥ 10 | 52,059 | 511 |
| path-like reference (has a directory and an extension; no glob, placeholder or build output) | 33,145 | 453 |
| named inside a checkbox item (our parser) | 31,568 | 447 |
| git tree resolved at the anchor | 31,160 | 442 |
| **task references** (a reference named by 2 items counts twice; 6 struck-through items removed) | **37,233** | **442** |

- **Units and N per analysis:**
  - Cross-tab of checked × file exists: 37,233 task references in 442 repos; 31,759 in
    archived changes and 5,474 in active ones.
    Action mix: update 19,468, mention 9,109, create 7,789, delete 575, move 292.
  - Archived-change analysis: 12,237 archived changes in 441 repos (229,107 task items).
  - Active-change analysis: 2,310 active changes in 331 repos.
  - Validation: 100 "checked but missing" references (66 repos), 60 action tags, and 20
    cases re-labelled by a second rater.
  - Sensitivity cohorts: ≥1 star, 131,522 references in 1,970 repos; ≥100 stars, 11,680
    references in 132 repos.
- **Concentration:** the 10 largest repos hold 40.0% of the references. This is why the
  intervals resample repositories.

## 3. Method [report: Methodology]

**Why we re-parse.** SpecMine keeps the checked flag of each reference but not the task text,
so we cannot tell what the task asks for. We re-parse every `tasks.md` into checkbox items,
find the item(s) that name each path, and tag what the task does to the file.

| term | definition |
|---|---|
| task item | a `- [ ]`/`- [x]` line plus its wrapped lines and non-checkbox sub-bullets; nested checkboxes are separate items; a fully struck-through item (`~~…~~`) is withdrawn and removed |
| task reference | one task item naming one repo path; the unit of the cross-tab |
| path-like | contains a directory and a file extension; no glob, placeholder (`path/to`, `<x>`, `{x}`) or build output (`dist/`, `node_modules/`). Bare file names are dropped because SpecMine resolves them by name search anywhere in the tree |
| action tag | **create** (the file is the direct object of a create verb, or annotated "(new)"); **update** (edited, or the place where something goes: "Add X to `f`", "Remove X from `f`"); **delete** (direct object of a delete verb); **move** (renamed or moved); **mention** (named without a recognisable action). English plus common Chinese and Japanese verbs |
| exists | the path is in the git tree at the anchor commit (SpecMine's exact or suffix match) |
| archived / active change | `tasks.md` under `openspec/changes/archive/` / under `openspec/changes/` |
| unsupported check | a checked create/update whose file is missing, or a checked delete whose file is still present |
| lagging box | an unchecked create whose file exists (or an unchecked delete whose file is gone) |

**Pipeline** (`rq2/`):
1. `fetch.py` downloads the four tables (about 1.1 GB, pinned revision).
2. `build.py` drops copies, parses 89,110 `tasks.md` into 2.13 M items (`tasks.py`), joins
   references to items, tags actions, and attaches repo filters.
3. `analyze.py` builds the cross-tab and rates for stars ≥1, ≥10 and ≥100, the archived and
   active change metrics, a keyword classification of open items, and the figure.
4. `stats.py` runs the tests.
5. `validate.py`, `evidence.py` and `labels_full.py` handle validation.

**Parser check:** our item counts equal SpecMine's `n_tasks` on 99.7% of `tasks.md` files and
`n_tasks_done` on 99.8%. For references named by one item, our checked flag agrees with
SpecMine's `task_done` 95.8% of the time. All disagreements are paths on a wrapped
continuation line, which SpecMine records as unchecked. We use our flag.

**Statistics:** rates with a 95% cluster bootstrap over repositories (2,000 resamples, seed 520),
plus Wilson intervals and per-repo macro means in the CSVs. Checked vs unchecked is tested
with (a) the difference in rates and a repo-cluster bootstrap interval, (b) a chi-square test
of independence (optimistic, because it assumes independent references), and (c) Cohen's h.
Sensitivity runs use stars ≥1 and ≥100.

**Validation design:**
1. *"Checked but missing" precision.* 100 random checked create/update references with no
   file at the anchor; at most 3 per repo, seed 520, 66 repos. Evidence per case from the git
   clones: is the file at the anchor under the exact path, a suffix, or the same name
   anywhere; when was it first added on any branch; was it deleted before the anchor; is it
   at HEAD. Labels: `confirmed` (never existed, a real false tick), `created_later`, `moved`,
   `not_a_file`, `untracked`, `other`. **First rater: the AI assistant (Kiro)**, from the git
   evidence and the task text; one reason per case is in `rq2/labels_full.py`.
2. *Action-tag accuracy.* 60 references, 15 per tag (create, update, delete, mention);
   labelled by the AI assistant.
3. *Second rater.* Prajwal Arage re-labelled 20 random cases (seed 2027) blind, from a sheet
   without first-rater labels, following `rq2/LABELING_GUIDE.md`. Agreement is measured as
   percent and Cohen's kappa.

## 4. Results [report: Results]

**Table [main]** (`out/rq2_crosstab_full_s10.csv`). *Caption:* "Checked tasks almost always
name a file that exists; unchecked tasks often do too. Share of task references whose named
file exists at the anchor commit, 95% repo-bootstrap CI. 37,233 references, 442 repos, ≥10 stars."

| action (location) | checked | unchecked |
|---|---|---|
| create (archived changes) | 94.3% [91.8, 96.3], n = 6,240 | 65.0% [54.2, 76.4], n = 257 |
| create (active changes) | 82.7% [74.2, 89.8], n = 922 | 34.6% [19.5, 52.2], n = 370 |
| create (all) | 92.8% [90.0, 94.9], n = 7,162 | 47.1% [36.0, 59.6], n = 627 |
| update (all) | 96.6% [95.4, 97.5], n = 18,290 | 78.4% [66.4, 88.7], n = 1,178 |
| delete (all; the file should be gone) | 25.1% present [15.7, 37.1], n = 542 | 36.4% present, n = 33 (too few) |

**Figure [main]:** `out/figures/rq2_exists_full.png`. *Caption:* "File existence by task
action and checkbox, archived vs active changes (bars: 95% repo-bootstrap CI; numbers: references)."

**Tests** (`out/rq2_tests_full.csv`; difference = checked − unchecked existence rate):

| location, action | difference [repo-bootstrap 95% CI] | χ², p | Cohen's h |
|---|---|---|---|
| all, create | +45.8 pp [33.2, 56.7] | 1242.9, p < 1e-200 | 1.09 (large) |
| all, update | +18.1 pp [7.7, 31.1] | 832.5, p < 1e-100 | 0.59 (medium) |
| archived, create | +29.4 pp [16.9, 40.2] | 329.3, p < 1e-70 | 0.79 |
| archived, update | +6.1 pp [1.7, 13.0] | 59.2, p < 1e-13 | 0.26 (small) |
| active, create | +48.1 pp [30.8, 62.4] | 282.2, p < 1e-60 | 1.03 |
| all, delete | −11.3 pp [−47.3, 17.6] | 1.5, p = 0.22 | −0.25 (n.s.) |

**Findings:**
- **Checked boxes are backed by code.** For create tasks, a check raises the chance that the
  file exists from 47.1% to 92.8% (+45.8 pp, CI excludes 0, h = 1.09). The effect holds in
  archived and active changes and for update tasks (+18.1 pp).
- **Unsupported checks are rare after validation.** Automatically, 4.9% [3.8, 6.4] of checked
  create/update/delete references lack support (4.5% for create/update alone). Validation
  (§5) shows only a third of those are real, so about **1.5%** (roughly 1.1–1.9% using the
  precision CI) of checked create/update tasks name a file that never appeared.
- **Boxes lag the code.** 65.0% [54.2, 76.4] of unchecked create tasks in archived changes
  name a file that existed when the change was archived (n = 257, 44 repos). This signal
  was not manually validated (see §6).
- **Finished changes keep open tasks.** 14.4% [11.7, 18.1] of 12,237 archived changes hold
  at least one open task. The median open share among those is 18.4%, and 6.8% [5.3, 8.6] of
  all tasks in archived changes stay open. 54.0% of repos (238 of 441) have at least one such
  change. Keyword pass over the open items (`out/rq2_open_items_full.csv`, not validated):
  45.0% verification or testing, 39.8% other implementation work, 5.6% deploy or release,
  5.4% docs, 4.2% explicitly deferred.
- **Finished changes stay unarchived.** 40.9% [35.6, 46.4] of 2,310 active changes have every
  task checked.
- **Delete tasks are the exception.** 25% of checked delete tasks name a file still present,
  and checked vs unchecked does not differ (p = 0.22, n = 33 unchecked). Small N and suffix
  matching (another file with the same path ending can count as "present") make this the
  least reliable cell; report it as inconclusive.

## 5. Validation and sensitivity results [report: Results]

**"Checked but missing" precision** (`out/rq2_validation_summary_full.json`):

| label | n | what it means |
|---|---|---|
| confirmed | 33 | path never existed on any branch; no file with that name at the anchor |
| other | 37 | existed and was removed before the change closed (11); alternative or conditional path ("`a` (or `b`)") (7); source to port, copy or mirror from (6); repo or anchor commit gone (5); tag error, e.g. "Delete or gut `x`" (3); named in text but not a target (3); only on a non-default branch (2) |
| created_later | 18 | file added after the anchor (14 of them in active changes) |
| not_a_file | 7 | nested repos under `repos/`, import specifiers, engine headers |
| moved | 3 | task note says a differently named file was created instead |
| untracked | 2 | generated or git-ignored files |

- Precision **33%** (Wilson 95% CI 25–43%); 35% over the 95 cases that are still inspectable.
- By location: archived 30 of 76 confirmed (39%), active 3 of 24 (12.5%). In active changes,
  "missing" is mostly timing: the code lands after the anchor.
- By action: create 45%, update 23%.
- **Second rater** (20 cases, blind): 95% agreement, Cohen's κ = 0.93 over six labels;
  100% agreement and κ = 1.0 on confirmed vs not, the distinction that precision depends
  on. The single disagreement (V071, `other` vs `not_a_file`) does not change precision
  (`out/rq2_rerate_summary_full.json`).
- **Action tags:** 50 of 60 correct (83%). By tag: create 15/15, update 13/15, delete 13/15,
  mention 9/15. The usual error is a `mention` that is really an update ("`x.tsx` — extract
  strings"). Create, the headline tag, had no errors in the sample.

**Sensitivity** (`out/rq2_crosstab_full_s{1,100}.csv`, `out/rq2_changes_full.csv`); the
conclusions hold at all star levels:

| metric | ≥1 star | ≥10 (main) | ≥100 |
|---|---|---|---|
| repos / task references | 1,970 / 131,522 | 442 / 37,233 | 132 / 11,680 |
| checked create, file exists | 92.1% | 92.8% | 93.2% |
| unchecked create, file exists | 58.0% | 47.1% | 50.2% |
| archived changes with ≥1 open task | 17.4% | 14.4% | 17.3% |
| active changes fully checked | 44.4% | 40.9% | 36.5% |
| checked create/update/delete unsupported (raw) | 5.3% | 4.9% | 5.9% |

## 6. Threats to validity [report: Discussion]

| threat | type | mitigation or remaining effect |
|---|---|---|
| File existence ≠ task done (especially for update tasks) | construct | report as a necessary condition only; update rates are an upper bound on honesty |
| Timing: checked state is from the July crawl, existence from the anchor commit | internal | archived changes (anchor = archive commit) are the clean population; validation shows "missing" in active changes is mostly code added later (21 of 24 active cases were not confirmed) |
| Automatic signal is noisy (alternatives, sources, other repos) | construct | 100-case validation; headline uses validated precision (33%) |
| Suffix matching makes "exists" generous for short paths | construct | bare file names excluded; delete results reported as inconclusive |
| Action tagger errors | construct | 60-case check, 83% overall, 100% for create |
| "Lagging box" and open-item kinds not manually validated | construct | stated as automatic estimates; validated precision of the opposite signal is the only corrected rate |
| AI first rater | conclusion | blind human second rater on 20 cases, κ = 0.93 |
| A few large repos dominate (top 10 hold 40% of references) | conclusion | repo-cluster bootstrap and macro means; at most 3 validation cases per repo |
| Popular, OpenSpec-only cohort | external | sensitivity at ≥1 and ≥100 stars; no claim about other tools |
| Survivorship (only `tasks.md` present at crawl time) | external | shared threat, see `shared.md` §5 |

## 7. Meaning, limitations and future work [report: Discussion, Conclusion]

- **Meaning:** a checked OpenSpec box is a reliable sign that the named file was created. Tool
  builders could still auto-check or prompt for boxes whose files appear ("lagging boxes"),
  and warn before archiving a change with open tasks. The open tasks are mostly testing and
  verification, the steps that are easiest to skip.
- **"Plans lag code":** **supported, but not as "plans claim code that isn't there".** The
  plan (checkboxes, change status) trails the code: boxes stay unchecked after the file
  exists, changes are archived with open tasks, and fully done changes stay unarchived.
  False ticks are rare (about 1.5%).
- **Future work:** validate the lagging-box signal; check update tasks against diffs instead
  of file existence; extend to Kiro `tasks.md` (not in the full-corpus text); link task
  checks to the commits or PRs that change the file.

## 8. Reproduction [report: Methodology footnote; replication package]

```bash
python -m venv .venv && .venv/Scripts/pip install duckdb pandas pyarrow matplotlib scipy
python -m rq2.fetch                         # ~1.1 GB, pinned HF revision ca682c69, ~5 min
python -m rq2.build    --name full          # ~3 min -> out/rq2_{refs,items}_full.parquet, rq2_build_full.json
python -m rq2.analyze  --name full          # ~1 min -> crosstab, honesty, changes, funnel, figure
python -m rq2.stats    --name full          # tests -> out/rq2_tests_full.csv
python -m rq2.evidence --name full          # optional, ~30 min, clones 66 repos for validation evidence
python -m rq2.labels_full                   # writes validation labels
python -m rq2.validate --name full --score  # precision, tag accuracy
python -m rq2.validate --name full --agreement   # second-rater agreement
```

| report item | file |
|---|---|
| funnel | `out/rq2_funnel_full.json`, `out/rq2_build_full.json` |
| main table, sensitivity | `out/rq2_crosstab_full_s{1,10,100}.csv`, `out/rq2_honesty_full.csv` |
| change metrics, open-item kinds | `out/rq2_changes_full.csv`, `out/rq2_open_items_full.csv` |
| tests | `out/rq2_tests_full.csv` |
| figure | `out/figures/rq2_exists_full.png` |
| validation, agreement | `out/rq2_validation_full.csv`, `out/rq2_validation_summary_full.json`, `out/rq2_rerate_summary_full.json` |

## 9. Slide content [slides]

**Slide RQ2-a: "Checked boxes are backed by code; false ticks are rare"**
- 37,233 OpenSpec task references, 442 repos (≥10★)
- Checked "create": file exists 92.8%; unchecked 47.1% (+46 pp, CI [33, 57])
- Automatic "checked but missing" 4.5% → validated precision 33% → about 1.5% real
- Figure: `out/figures/rq2_exists_full.png`

*Speaker notes:* We re-parsed every OpenSpec task list and tagged whether each task creates,
updates or deletes the file it names. A checked create task almost always has its file. The
automatic false-tick signal looked like 5%, but when we checked 100 cases in git history, two
thirds were files created later, removed or renamed, or paths the task only mentions. So real
false ticks are about 1.5%.

**Slide RQ2-b: "The plan lags the code"**
- 65% of unchecked create tasks in archived changes: file already exists
- 14.4% of archived changes keep open tasks (54% of repos); 45% of those are testing or verification
- 40.9% of active changes are fully checked but not archived
- Validation: 2 raters, κ = 0.93; tagger 83% (create 100%)

*Speaker notes:* The mismatch runs the other way. Code arrives and the box stays empty, or a
change gets archived with its test tasks still open. This supports "plans lag code" in the
sense of bookkeeping falling behind, not of plans claiming code that does not exist.

## 10. Claims guard [for the drafting agent]

- **Safe to claim:** checked boxes are strongly associated with file existence; validated
  false-tick rate about 1.5% for create/update tasks; archived changes with open tasks are
  common; results stable across star levels.
- **Do NOT claim:**
  - that tasks were *implemented correctly* (we check file existence only);
  - that the 4.9% raw rate is the false-tick rate (precision is 33%);
  - anything about tools other than OpenSpec;
  - that the lagging-box (65%) or open-item kind shares are validated;
  - a significant delete result;
  - that labels were all human (the first rater was AI).
- **RQ2-specific related work:** Tan, Wagner, Treude (outdated code element references in
  docs); Wen et al. (code–comment inconsistencies); the SpecMine paper's direction 3 (see
  `shared.md` §6).
