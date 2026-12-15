# RQ2: Checkbox honesty in OpenSpec task lists

Part of *Plans Lag Code: Does Spec-Driven Development Stick?* (CS 520 / MSR 2027 Mining Challenge).
Owner: Prajwal Arage.

**RQ2.** In OpenSpec task lists, do checked-off tasks point to code that exists, and how
often do unchecked tasks or finished changes lag behind work already done?

## Data

SpecMine v1.0 (July 2026), Hugging Face Parquet mirror `ShyAgarwal/specmine`, tables
`openspec_code_refs` (435,401 task-to-code references), `openspec_artifact_files` (93,061
`tasks.md`), `spec_files` (repo metadata) and `repo_trees`. Prototyped on the official
500-repo sample (`--name sample`). The sample is star-curated, so it is not representative.

SpecMine resolves each reference against the git tree at the **anchor commit**: the last
commit to the change's spec files. We checked this on the sample: it is the latest
spec commit in the change folder for 4,500 of 4,531 changes. For archived changes this is
the archive commit, so "exists at anchor" means "existed when the change was closed".

## Design

SpecMine's reference table keeps the checked flag but not the task text. We re-parse every
`tasks.md` into checkbox items (`rq2/tasks.py`), find the item(s) naming each path, and tag
what each task does to the file.

| Term | Definition |
|---|---|
| Task item | a `- [ ]` / `- [x]` line plus its wrapped lines and non-checkbox sub-bullets. Nested checkboxes are separate items. Whole-item strikethrough (`~~...~~`) = withdrawn, removed. |
| Task reference | one task item naming one repo path (unit of the cross-tab). A path named by 2 items gives 2 references. |
| Path-like | has a directory part and a file extension; no glob, placeholder (`path/to`, `<x>`, `{x}`) or build output (`dist/`, `node_modules/`, ...). Bare file names are dropped because SpecMine resolves them by name search anywhere in the tree. |
| create | the file is the direct object of a create verb (`Create \`a/b.ts\``) or annotated new (`\`a/b.ts\` (new)`) |
| delete | the file is the direct object of a delete verb (`Remove \`a/b.ts\``, `删除 \`a/b.ts\``) |
| update | the file is edited or is where something goes (`Add X to \`a/b.ts\``, `Remove X from \`a/b.ts\``, `In \`a/b.ts\`, ...`) |
| move / mention | renamed or moved / named without a recognisable action (reported, not interpreted) |
| Unsupported check | checked create/update whose file is missing at the anchor, or checked delete whose file is still there |
| Lagging box | unchecked create whose file exists, or unchecked delete whose file is gone |
| Archived / active | `tasks.md` under `openspec/changes/archive/` / under `openspec/changes/` |

Tagging handles English plus common Chinese and Japanese verbs. Its accuracy is checked
by hand (validation 2 below).

**Filters.** We drop forks, templates, archived repos and app generators. We also drop
`tasks.md` copies: the same content in another repo (we keep the most-starred copy) or
twice in one repo (we keep the archived copy). The main run uses ≥10 stars; sensitivity
runs use ≥1 and ≥100 (all tables carry a `stars` column or `_s<k>` suffix).

**Intervals.** Each rate has a Wilson interval and a cluster bootstrap over repositories
(2,000 resamples). Quote the bootstrap interval, because the 10 largest repos hold 40%
of the references in the main run. `macro` is the unweighted mean of per-repo rates.

## Results (full SpecMine, ≥10 stars, Nov 13)

Funnel: 435,401 refs → 420,436 after de-duplication → 52,059 in 511 repos with ≥10 stars →
33,145 path-like → 31,160 inside a checkbox item with a resolved tree → **37,233 task
references in 442 repos**.

File exists at the anchor commit (rate, 95% repo-bootstrap CI):

| action | checked | unchecked |
|---|---|---|
| create (archived changes) | 94.3% [91.8, 96.3] (n=6,240) | 65.0% [54.2, 76.4] (n=257) |
| create (active changes) | 82.7% [74.2, 89.8] (n=922) | 34.6% [19.5, 52.2] (n=370) |
| update (all) | 96.6% [95.4, 97.5] (n=18,290) | 78.4% [66.4, 88.7] (n=1,178) |
| delete (all) | 25.1% [15.7, 37.1] (n=542) | 36.4% (n=33, too few) |

- **Unsupported checks (automatic signal):** 4.9% [3.8, 6.4] of checked create/update/delete
  references (4.4% in archived changes, 9.0% in active ones). For checked deletes, 25% of
  the files are still present.
- **Unsupported checks (after validation):** only 33 of 100 sampled "checked but missing"
  create/update cases hold up (precision 33%, Wilson 95% CI 25–43%). This puts the share of
  checked create/update tasks whose file never appears at **about 1.5%**
  (4.5% × 0.33, a rough correction because the sample takes at most 3 cases per repo).
  Most false alarms are work that did happen: the file was created after the anchor
  commit (18), or it existed and was removed before the change closed. Others are paths
  the task names as alternatives, sources to port from, or files in other repositories.
- **Lagging boxes:** 65% [54, 76] of *unchecked* create tasks in archived changes name
  a file that exists when the change is archived.
- **Finished changes with open tasks:** 14.4% [11.7, 18.1] of 12,237 archived changes
  keep at least one open task (median 18% of their tasks), in 54% of repos. Overall, 6.8%
  of the tasks in archived changes stay open. A keyword pass over the open items:
  45% are verification/testing, 40% implementation work, 6% deploy/release, 5% docs,
  4% explicitly deferred.
- **Finished changes not archived:** 40.9% [35.6, 46.4] of active changes have every task checked.

Sensitivity (≥1 / ≥100 stars) is in `out/rq2_honesty_full.csv`, `out/rq2_changes_full.csv`
and `out/rq2_crosstab_full_s{1,100}.csv`. These are automatic signals; see Validation for
how far they can be trusted.

Figure: `out/figures/rq2_exists_full.png`.

## Validation

0. **Parser vs SpecMine** (`out/rq2_build_full.json`): our item counts match SpecMine's
   `n_tasks` on 99.7% of `tasks.md` files, and done counts match on 99.8%. For references
   named by one item, our checked flag agrees with SpecMine's `task_done` 95.8% of the
   time. Every disagreement has the path on a wrapped continuation line, where SpecMine
   records `task_done = 0`. We use our own flag.
1. **"Checked but missing" precision** (`out/rq2_validation_full.csv`, results in
   `out/rq2_validation_summary_full.json`). The sample is 100 random checked create/update
   references with no file at the anchor (≤3 per repo, seed 520, 66 repos).
   `python -m rq2.evidence` clones each repo (history only) and records, for each case:
   the tree at the anchor (exact path, suffix or same file name anywhere), when the path
   was first added on any branch, whether it was deleted before the anchor, and the
   tree at HEAD. Labels and a one-line reason per case are in `rq2/labels_full.py`.

   | label | n | meaning |
   |---|---|---|
   | confirmed | 33 | path never existed on any branch, and no file with that name is at the anchor |
   | other | 37 | existed and was removed before the change closed (11); alternative or conditional path (7); source to port, copy or mirror (6); repo or anchor commit gone (5); tag error, e.g. "Delete or gut `x`" (3); named in text but not a target (3); only on a non-default branch (2) |
   | created_later | 18 | file added after the anchor (14 in active changes) |
   | not_a_file | 7 | nested repos under `repos/`, import specifiers, engine headers |
   | moved | 3 | task note says a differently named file was created instead |
   | untracked | 2 | generated or git-ignored files |

   Precision is 33% (95% CI 25–43%), or 35% over the 95 cases that can still be inspected.
   By location: 30 of 76 archived cases are confirmed, against 3 of 24 active ones, so the
   active-change signal is mostly timing.
2. **Action tags** (`out/rq2_actioncheck_full.csv`): 50 of 60 tags are correct (83%).
   By tag: create 15/15, update 13/15, delete 13/15, mention 9/15. The usual error is a
   `mention` that is really an update ("`x.tsx` — extract strings").

**Who labelled.** The AI assistant (Kiro) labelled both sheets from the git evidence and
the task text on Nov 13. **A team member should check them before the numbers are frozen.**
Second-rater check: follow [LABELING_GUIDE.md](LABELING_GUIDE.md) on the blind 20-case sheet
`out/rq2_rerate_full.csv` (seed 2027, first-rater labels hidden). Then run
`python -m rq2.validate --name full --agreement` for percent agreement and Cohen's kappa.

**Second rater (Prajwal Arage, blind, Nov 13):** on 20 cases, the two raters agree on 19
(95%, Cohen's kappa 0.93 over six labels). On "confirmed vs not", which is what precision
depends on, they agree on all 20 (kappa 1.0). The one disagreement is V071 (`other` vs
`not_a_file`: the task rewrites a path mentioned in docs). Both labels count as not
confirmed, so precision is unchanged. Summary: `out/rq2_rerate_summary_full.json`.

## Run

```bash
python -m venv .venv && .venv/Scripts/pip install duckdb pandas pyarrow matplotlib
python -m rq2.fetch                        # full tables -> data/specmine-hf/data (~1.1 GB)
# sample: git clone https://github.com/shyamagarwal13/specmine-official data/specmine-official
python -m rq2.build    --name full         # parse tasks.md, join refs -> out/rq2_{refs,items}_full.parquet
python -m rq2.analyze  --name full         # tables, report, figure for stars >= 1/10/100
python -m rq2.stats    --name full         # checked vs unchecked tests -> out/rq2_tests_full.csv
python -m rq2.validate --name full --draw  # validation sheets (never overwrites labels)
python -m rq2.evidence --name full         # git evidence per case (clones ~66 repos, ~30 min)
python -m rq2.labels_full                  # write the labels
python -m rq2.validate --name full --score # precision and tag accuracy
```

The full build takes about 3 minutes on a laptop.

## Status

- [x] Pipeline on the 500-repo sample and the full dataset
- [x] Parser agreement with SpecMine's task counts (99.7%)
- [x] Label 100 "checked but missing" cases: precision 33% (AI-labelled)
- [x] Label 60 action tags: accuracy 83% (AI-labelled)
- [x] Human review of the labels: second rater on 20 cases, 95% agreement, kappa 0.93
- [ ] Freeze numbers (Nov 25)

## Threats

- **Existence, not implementation.** A file that exists does not show that the task's change
  was made. "Update" tasks in particular can only be checked for existence.
- **Timing.** The checked state comes from the crawl (July 2026), but existence comes from
  the anchor commit. For active changes the code can land after the anchor, which inflates
  "checked but missing" there. Archived changes are the cleaner population.
- **Path resolution.** SpecMine also accepts suffix matches (`skills/x.py` → `backend/src/.../skills/x.py`).
  This makes "exists" generous for short paths.
- **Survivorship.** Repos or changes deleted before the crawl are missing.
- **Concentration.** A few repos hold many references, which is why we report repo-bootstrap and macro rates.
- **Privacy.** We report aggregates only. The validation sheets list public repo paths and
  no author names.
