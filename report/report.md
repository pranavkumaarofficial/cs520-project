<!--
DRAFT v2, Dec 15, 2026. Generated from report/shared.md, rq1.md, rq2.md and rq3.md. All open items
are tagged [TODO: owner] and listed at the end. Format for the PDF: 11 pt main text, 1-inch
margins, US letter; target length ~10 pages without references and appendix.
-->

# Plans Lag Code: Does Spec-Driven Development Stick?

**Prajwal Arage, Pranav Kumaar Sridhar, Nitish Rathore**
CS 520, Fall 2026 · Team Claude Belters · MSR 2027 Mining Challenge track
Replication package: https://github.com/pranavkumaarofficial/cs520-project

## Abstract

Spec-driven development (SDD) tools such as GitHub Spec Kit, OpenSpec and AWS Kiro have a
developer or an agent write a natural-language specification that an AI coding agent then
implements, and they treat that spec as the source of truth. Whether teams keep their specs in
step with the code has not been measured. Using SpecMine v1.0 (470,795 specs in 73,030 GitHub
repositories), extended with git clones up to December 2026, we study three ways plans can lag
code. **RQ1:** among 1,192 repositories with at least 10 stars, 27.9% stop updating the spec files we track within 90 days of starting while development continues (37.7% by 180 days), and dropout differs by tool (log-rank p < 10⁻⁴). Some of these teams keep planning in other files. **RQ2:** in OpenSpec task lists
(37,233 task–file references in 442 repositories), 92.8% of checked "create" tasks name a file
that exists, against 47.1% of unchecked ones; after validation, only about 1.5% of
checked tasks name a file that never appeared. The lag runs the other way: 65% of unchecked
create tasks in archived changes already have their file, and 14.4% of archived changes keep
open tasks. **RQ3:** after removing text the tools write themselves, 0.6% of 52,697 specs carry
an unfinished marker, against 7.3% raw. Plans lag code mainly in bookkeeping and in whether
specs are updated at all, not in false claims or unfilled placeholders.

## 1 Introduction

SDD tools appeared in 2025 and spread quickly: GitHub Spec Kit, OpenSpec, AWS Kiro and more
than a dozen smaller tools have a developer, or an agent on the developer's behalf, write a
structured specification before an AI coding agent writes the code [SpecMine]. The tools treat
the spec as the source of truth: the agent reads it, reviewers check against it, and later
changes are supposed to start from it. That only works if the spec stays current. Decades of
work show that documentation and comments drift from code [Aghajani19, Wen19, Tan24], and that
teams abandon development practices they adopted with enthusiasm [Widder18]. A stale spec is
worse than a stale comment, because an agent acts on it. Yet nobody has measured whether SDD
teams keep their specs, keep them honest, or finish them. The SpecMine authors list spec–code
synchronisation and spec abandonment as open questions, and their interviewees report that they
check specs against code mainly when a change is completed rather than over time [SpecMine].

We study three ways in which plans can lag code:

1. **RQ1 (dropout).** How often do repositories stop updating their specs while development
   continues, how quickly, and does it differ by SDD tool or by how the tool was adopted?
2. **RQ2 (checkbox honesty).** In OpenSpec task lists, do checked-off tasks point to code that
   exists, and how often do unchecked tasks or finished changes lag behind work already done?
3. **RQ3 (unfinished specs).** After removing text the tools generate themselves, how common
   are unfilled placeholders, TODOs and open clarification markers, by tool and lifecycle role?

**Answers in brief.**

- **RQ1.** Spec dropout is common and fast. Of 1,192 repositories with ≥10 stars, 27.9%
  [25.2, 30.6] stop updating tracked spec files within 90 days of their first spec commit while
  code work continues, and 37.7% [34.7, 40.7] within 180 days. It is often temporary: 41.6% of
  dropouts later return to specs. Tools differ (log-rank p = 3.6 × 10⁻⁵), driven by the smaller
  named tools; native and retrofit adopters do not (p = 0.46). In a sample of 20 dropouts
  labelled by AI assistants, 6 had moved their planning to files we do not track.
- **RQ2.** Checkboxes are honest. Checked "create" tasks name an existing file 92.8% of the
  time, against 47.1% for unchecked ones (+45.8 points, 95% CI [33.2, 56.7]). An automatic
  "checked but missing" signal flags 4.5% of checked create/update tasks, but only 33% of 100
  validated cases are real, which puts false ticks at about 1.5%. The plan trails the code
  instead: 65.0% of unchecked create tasks in archived changes already have their file, 14.4%
  of archived changes keep at least one open task, and 40.9% of active changes are fully
  checked but never archived.
- **RQ3.** Specs are rarely left unfinished by humans. 7.3% of 52,697 specs carry an unfinished
  marker, but after removing tool-written text only 0.6% [0.4, 0.8] do. In OpenSpec the signal is
  the tool's own `TBD` Purpose line (34.0% of living specs raw, 0.4% after removal); in Spec Kit
  it is human, mostly open `[NEEDS CLARIFICATION]` items (3.1% of feature specs after removal).

Together, the results support the title in a specific sense: plans lag code through
abandonment (RQ1) and stale bookkeeping (RQ2), not through specs that claim code that does not
exist (RQ2) or through unfilled placeholders (RQ3).

**Contributions.** (1) The first survival analysis of spec dropout in SDD, separating dropout
from project dormancy. (2) A task-level check of OpenSpec checklists against the git tree, with
validated precision and a blind second rater. (3) A method that separates tool-written from
human-left unfinished text, with two validation rounds. (4) A replication package with pinned
data versions, scripts for every table and figure, and all validation sheets.

**Relation to the MSR 2027 Mining Challenge.** We use SpecMine only (not GitSkills). RQ1
answers the challenge's direction 5 ("Lifecycle, evolution, and abandonment": "how often are
specs abandoned …, and what predicts abandonment?"). RQ2 answers direction 3 ("The spec–code
relationship": "A spec names the files it expects to change. How often does that code actually
exist?") and part of direction 5 ("open tasks that never close"). RQ3 answers direction 2
("Anatomy and quality of specifications": "unfilled placeholders", "reused template
boilerplate") and part of direction 5 ("placeholders never filled").

## 2 Background and Related Work

**Spec-driven development.** In SDD, the developer and an agent first agree on a specification
and the agent then implements it. Tools differ in their artefacts. OpenSpec keeps *living*
capability specs under `openspec/specs/` and one folder per *change* under
`openspec/changes/<name>/` with a proposal, a design and a `tasks.md` checklist; when a change
is finished it is moved to `openspec/changes/archive/` and its deltas are merged into the living
specs. Spec Kit writes one numbered feature folder per feature with `spec.md`, `plan.md` and
`tasks.md`, and marks open questions as `[NEEDS CLARIFICATION]`. Kiro stores
`requirements.md`, `design.md` and `tasks.md` under `.kiro/specs/`. SpecMine [SpecMine] is the
first corpus of these artefacts: 470,795 spec files in 73,030 repositories attributed to 17
named tools, a Kiro census, full per-file commit histories, 39 structural features per spec,
5,992 spec-touching pull requests, and 435,401 OpenSpec task-to-code references resolved against
the git tree. Its companion study, based on interviews with 21 practitioners and 266 repositories,
reports that practitioners add implementation detail to specs, use SDD selectively, and check
specs against code mainly when a change completes. We test these practices at scale: RQ2
measures spec–code agreement exactly at the archive commit, and RQ1 measures how long the
practice lasts.

**Documentation and comment drift.** Aghajani et al. [Aghajani19] built a taxonomy of
documentation issues mined from developer discussions and found outdated and incomplete content
among the recurring problems. Wen et al. [Wen19] mined 1.3 billion AST-level changes in 1,500 systems and showed that
many code changes leave related comments inconsistent. Tan, Wagner and Treude [Tan24] detected
documentation references to code elements that no longer exist and found that most of 3,000
GitHub projects contained such an outdated reference at some point. RQ2 applies the same idea,
checking a named file against the repository tree, to a new artefact, the OpenSpec task list,
and adds a signal prior work lacks: the checkbox, an explicit claim that the work is done.

**Abandonment of development practices.** Widder et al. [Widder18] studied why projects abandon
Travis CI after adopting it and modelled abandonment with community and technical factors;
Miller et al. [Miller19] studied why contributors disengage from open source. RQ1 asks the
abandonment question for SDD and, unlike studies of tool removal, separates two endings: the
spec practice stopping while code continues (dropout), and the whole project going quiet
(dormancy). We model these as competing risks.

**Unfinished-work markers.** Potdar and Shihab [Potdar14] introduced self-admitted technical
debt: comments such as `TODO` and `FIXME` in which developers admit that code is unfinished.
RQ3 looks at the same kind of markers in specs. Specs differ from code in one important way:
the tools write many markers themselves (templates, auto-generated Purpose lines), so a raw
count measures the tool, not the developer. RQ3 separates the two.

**Mining GitHub.** Kalliamvakou et al. [Kalliamvakou14] showed that most GitHub repositories are
personal or inactive and that forks distort samples. This motivates our filters (no forks,
templates or archived repositories; a ≥10-star main cohort with sensitivity runs) and our use of
repository-level resampling.

## 3 Methodology

### 3.1 Data and shared filters

**Dataset.** SpecMine v1.0, collected in July 2026 (broad census cutoff July 11, 2026)
[SpecMine]. We use it through three channels, all of the same v1.0 snapshot (Table 1). We
prototyped every analysis on the official 500-repository sample; it is star-curated and not
representative, and we report no numbers from it except Kiro rates in RQ3, which the full
release does not ship as text.

**Table 1. Data used per research question.**

| RQ | SpecMine source and version | extra data |
|---|---|---|
| RQ1 | `spec_files`, `spec_file_commits`  from the same Hugging Face revision as RQ2 | blobless git clones of every cohort repository, mined December 2026 |
| RQ2 | Hugging Face Parquet mirror `ShyAgarwal/specmine`, revision `ca682c69` (Aug 25, 2026): `openspec_code_refs`, `openspec_artifact_files`, `spec_files` | blobless clones of the 66 validation repositories (Nov 13, 2026) |
| RQ3 | Zenodo archive v1.0 (doi 10.5281/zenodo.22102779): `spec_files`, `spec_content_features`, `specs.jsonl.gz` | 500-repository sample for Kiro text |

**Shared filters.** Every RQ removes forks, templates and archived repositories; keeps SDD
tools only (SpecMine's path buckets `adhoc_other`, `docs_embedded` and `root_bare`, and agent
command files that happen to be named `spec.md`, are dropped); and uses repositories with at
least 10 stars as the main cohort, with sensitivity runs at ≥1 and ≥100 stars (RQ1 only ≥100; RQ3 also ≥0).
RQ2 also drops auto-generated app repositories and copied `tasks.md` files. Table 2 shows the
resulting N for each RQ.

**Table 2. Filter funnels; the last row is the N each main analysis is based on.**

| step | RQ1 (repositories) | RQ2 (task–file references / repos) | RQ3 (specs / repos) |
|---|---|---|---|
| all | 73,031 | 435,401 / 7,076 | 470,795 / 73,030 |
| SDD tool only | 23,720 | (OpenSpec only) | 392,855 / 38,705 |
| de-duplicated, repo filters (fork, template, archived, app generator; tiny specs in RQ3) | 23,529 (has a first spec date) | 418,424 / 6,976 | (applied before the tool filter: 466,270 / 72,507) |
| stars ≥ 10 | 1,231 | 52,059 / 511 | **52,697 / 1,340** |
| analysis-specific | 1,192 analysed (21 no longer on GitHub, 6 too large to clone, 9 no spec commit in git, 3 too young) | 37,233 task references / 442 (path-like, inside a checkbox item, tree resolved) | — |
| **main analysis N** | **1,192 repositories** | **37,233 references / 442 repos** | **52,697 specs / 1,340 repos** |

**Shared statistics.** Specs, task references and commits cluster within repositories, and a
few large repositories hold many of them (in RQ2, the 10 largest repositories hold 40% of the
references). We therefore report 95% intervals from a **cluster bootstrap that resamples
repositories** (2,000 resamples, seed 520) [Efron93], and give per-repository macro means in the
replication package. Proportions from manual validation use Wilson intervals [Wilson27];
agreement between raters uses Cohen's κ [Cohen60] read with the Landis–Koch bands [Landis77].
RQ1 uses survival methods (§3.2).

**Validation and AI-assigned labels.** Each RQ checks its automatic signal against labelled
samples. **Many of these labels were assigned by AI assistants, not people:** all labels in RQ1
(Claude, with Codex as a second rater), the first round in RQ2 (Kiro) and all labels in RQ3
(Claude). Only RQ2 has a human rater, who relabelled 20 cases blind. We repeat this wherever
such labels are reported.

### 3.2 RQ1: spec dropout

**Follow-up past the snapshot.** SpecMine's commit histories stop at July 11, 2026. Taking spec
activity from SpecMine and development activity from elsewhere would make every repository look
as if it dropped its specs right after the snapshot. We therefore re-mine every cohort repository
from a blobless git clone, which gives both spec and development commits from one source up to
the mining date (December 2026).

**Definitions.** A *spec commit* is a non-bot, non-merge commit on the default branch that
touches a path of any SDD tool (`.specify/`, `openspec/`, `.kiro/specs/`, `specs/**.md`, the
smaller tools' folders) or a markdown file in a directory holding a SpecMine spec; because any tool counts, switching
tools is not dropout. A *development commit* is a non-bot, non-merge commit touching at least one
non-spec, non-documentation, non-lockfile path. The clock starts at a repository's first spec
commit. A *gap* is a fully observed window of G days (G = 90 main; 60 and 120 sensitivity) after
a spec commit with no further spec commit. The first gap ends spec-driving and is classified as
**spec dropout** if at least K = 5 development commits land in it, or **project dormant**
otherwise. Repositories without a completed gap before the mining date are **censored**. The
event time is the number of days from the first spec commit to the last spec commit before the
gap. We also record *relapse* (a spec commit after the gap). *Native* adopters made their first spec commit within 14 days of
creating the repository; the others are *retrofit*.

**Analysis.** Dropout and dormancy are competing risks. We estimate cumulative incidence
functions (Aalen–Johansen [Aalen78]) for each, by tool group (OpenSpec, Spec Kit, generic `specs/`
folders, other named tools) and by adoption mode, and test differences with cause-specific
log-rank tests [Mantel66]. Cause-specific Cox models [Cox72] relate each outcome to tool, adoption mode, stars, and the number of authors and development commits in the 90 days before the first spec commit. Kiro is not in the full run because its
repository metadata is not in the release.

**Validation.** (1) Detector recall: before the cutoff, every commit SpecMine lists as touching a
spec should be one our detector flags. (2) Detector precision: 90 commits that only our detector flags,
stratified by path rule and weighted by how common each rule is. (3) Outcomes: 40 repositories
stratified by outcome (dropout, dropout with relapse, dormant, censored; 10 each, seed 520).
**No person labelled samples (2) and (3).** Claude labelled them from the commit diffs and the
full commit list of each gap, using rules written beforehand (`rq1/LABELING_GUIDE.md`); we report
its labels. Codex had labelled the same cases separately with a similar rule set, and we
use its labels to measure agreement. Claude knew Codex's overall totals but not its case labels.

### 3.3 RQ2: checkbox honesty

**Unit.** SpecMine resolves each path named in a `tasks.md` against the git tree at the
**anchor commit**, the last commit touching the change's spec files. For an archived change this
is the archive commit (we confirmed this on the sample for 4,500 of 4,531 changes), so
"exists at anchor" means "existed when the change was declared finished". SpecMine keeps the
checked flag but not the task text, so we re-parse all 89,110 de-duplicated `tasks.md` files into
2.13 million checkbox items. A *task item* is a checkbox line with its wrapped lines and
non-checkbox sub-bullets; struck-through items are withdrawn and removed. A *task reference*,
our unit, is one item naming one path. Our item counts equal SpecMine's on 99.7% of files.

**Filters.** We keep path-like references only (a directory and an extension; no globs,
placeholders or build output). Bare file names are dropped because SpecMine resolves them by
name anywhere in the tree. This leaves 37,233 task references in 442 repositories (31,759 in
archived changes, 5,474 in active ones).

**Action tags.** A rule-based tagger, covering English and common Chinese and Japanese verbs,
labels what each task does to its file: **create** (direct object of a create verb, or annotated
"(new)"), **update** (edited, or the place where something goes: "Add X to `f`"), **delete**,
**move**, or **mention** (no recognisable action).

**Measures.** For each action and checkbox state, the share of references whose file exists at
the anchor. An *unsupported check* is a checked create/update whose file is missing, or a checked
delete whose file is present; a *lagging box* is an unchecked create whose file exists. At the
change level: archived changes with open tasks, and active changes with every task checked.
Checked vs unchecked is tested with the difference in rates and its repository-bootstrap
interval, a χ² test (optimistic, as it assumes independent references) and Cohen's h.

**Validation.** (1) 100 random checked create/update references with no file at the anchor (at
most 3 per repository, seed 520, 66 repositories). For each case we cloned the repository and
recorded whether the file was at the anchor under any path, when it was first added on any
branch, whether it was deleted before the anchor, and whether it is present today. Labels:
*confirmed* (never existed: a real false tick), *created later*, *moved*, *not a file*,
*untracked*, *other*. The first rater was the AI assistant Kiro, working from this git evidence
and the task text; a human (P. Arage) re-labelled 20 random cases blind. (2) 60 references,
15 per tag, to check the action tagger.

### 3.4 RQ3: unfinished specs

**Flag.** A spec is flagged if a line outside a code fence contains an unfinished marker. The
reported *strict* flag counts placeholders (TBD, TBA, template tokens), `TODO`/`FIXME` only when
used as a marker (`TODO:`, `TODO(`, `[TODO]`, line-initial) and upper-case
`NEEDS CLARIFICATION`; it ignores ID notations such as `FS-XXX`, quoted or inline-code text,
negations and sentences about markers. The exclusions came from the first validation round.

**Removing tool text.** We strip (a) OpenSpec's auto-written Purpose line
(`TBD - created by archiving change X. Update Purpose after archive.` and its variants) and (b)
any marker line that appears verbatim in at least 5 specs across at least 3 repositories (155
lines, mostly Spec Kit template text), then recompute the flag. We report the share of specs
flagged *raw* and *after removal*, by tool and lifecycle role.

**Analysis.** Repository-bootstrap intervals; raw vs stripped differences with bootstrap
intervals and exact McNemar tests; between-tool contrasts with bootstrap intervals, a
repository-level permutation test (10,000 permutations) and Cohen's h.

**Validation.** Two rounds of 100 specs: 50 with a residual flag, 25 dropped by the strict
rules, 25 fully stripped. Round 1 came from sample repositories and was used to tune the rules;
round 2 came from held-out repositories outside the sample, with the final rules. Labels were
assigned by the AI assistant Claude; a 28-label spot check against the full spec text was done
by the same labeller.

## 4 Results

### 4.1 RQ1: How often and how quickly do repositories drop their specs?

**Spec dropout is common and early.** Of the 1,192 analysed repositories (G = 90), 517 (43.4%)
stopped updating specs while code work continued, 399 (33.5%) went dormant, and 276 (23.2%) were
still spec-driving or too recent to tell (censored). Accounting for the competing risk,
**27.9% [25.2, 30.6] of repositories stop updating tracked spec files within 90 days of their
first spec commit and 37.7% [34.7, 40.7] within 180 days**; 23.9% and 27.4% go dormant in the same
windows. Dropout is often temporary: 215 of the 517 (41.6%) made a spec commit again later.

**Table 3. RQ1 outcomes by tool and adoption mode (G = 90 days, ≥10 stars).** CIF = cumulative
incidence. 95% CIs in brackets. Source: `out/summary_full_G90.csv`.

| group | repos | dropout CIF 90 d | dropout CIF 180 d | dormant CIF 180 d |
|---|---|---|---|---|
| OpenSpec | 587 | 25.2% [21.6, 29.0] | 34.0% [29.8, 38.2] | 31.1% |
| Spec Kit | 341 | 30.9% [25.8, 36.1] | 40.3% [34.7, 45.8] | 25.3% |
| generic `specs/` | 179 | 24.1% [17.5, 31.2] | 38.2% [30.4, 45.9] | 22.3% |
| other named tools | 85 | 42.4% [31.7, 52.6] | 51.2% [40.3, 61.1] | 21.5% |
| native adopters | 413 | 30.0% [25.5, 34.7] | 38.8% [34.0, 43.7] | 33.9% |
| retrofit adopters | 779 | 26.8% [23.5, 30.2] | 37.2% [33.4, 40.9] | 23.9% |
| **all** | **1,192** | **27.9% [25.2, 30.6]** | **37.7% [34.7, 40.7]** | **27.4%** |

![Figure 1](../out/figures/cif_tool_full_G90.png)
**Figure 1.** *Repositories using the smaller named tools drop their specs fastest; the three
large tool groups overlap.* Cumulative incidence of spec dropout (left) and project dormancy
(right) by tool, G = 90 days, 1,192 repositories; bands are 95% confidence intervals.

**Tools differ; adoption mode does not.** The cause-specific log-rank test for dropout by tool
is significant (p = 3.6 × 10⁻⁵). In the Cox model, the 85 repositories using smaller named tools
(Conductor, MoAI, SpecWeave and others) drop specs at about twice OpenSpec's rate (hazard ratio
2.08 [1.53, 2.81]); Spec Kit is modestly higher (1.25 [1.02, 1.54]). Whether a repository adopted
SDD at creation or later makes no detectable difference (HR 1.04 [0.83, 1.29]), and neither do stars,
authors or earlier commits. The last three do predict dormancy (all p < 0.01), so dropping specs
is not simply a sign of a fading project.

**Sensitivity.** 180-day dropout is 39.9% with a 60-day gap, 35.8% with a 120-day gap and 41.4%
[35.4, 47.3] at ≥100 stars, where the tool difference is no longer significant (p = 0.11, n = 315).
It depends more on how much code work counts as continued development: 55.3% at K = 1 and 29.6% at
K = 10.

**Validation (AI-assigned labels, no human rater).** The detector finds 98.7% of the spec commits
SpecMine lists before its cutoff. It also flags about three times as many commits, because it
counts sibling files such as `plan.md` and `tasks.md`; of 90 such commits, 81 are real spec
activity, or 94.1% [81.9, 96.6] weighted by path rule. All 10 dormant and all 10 censored
repositories were classified correctly. Of 20 dropouts, only 10 (50% [30, 70]) are true dropouts;
6 moved their planning to files we do not track, such as a `plans/` folder, 3 had finished their
feature and only made fixes, and 1 was unclear. The two AI raters agreed well on commits (95.6%,
κ = 0.79) but poorly on dropouts (11 of 20, κ = 0.25), so the 50% is a rough figure. **We therefore
read 37.7% as the share that stop updating tracked spec files, not the share that stop planning.**

### 4.2 RQ2: Do checked tasks point to code that exists?

**Checked boxes are backed by code.** Table 4 and Figure 2 show that a checked task almost
always names a file that exists. For create tasks, checking the box raises the existence rate
from 47.1% to 92.8% (+45.8 points [33.2, 56.7], χ² = 1243, Cohen's h = 1.09, large); for update
tasks the gain is +18.1 points [7.7, 31.1] (h = 0.59). The effect holds separately in archived
changes (create +29.4 points [16.9, 40.2]) and active ones (+48.1 points [30.8, 62.4]).

**Table 4. Share of task references whose named file exists at the anchor commit (95%
repository-bootstrap CI).** 37,233 references, 442 repositories, ≥10 stars. Source:
`out/rq2_crosstab_full_s10.csv`, tests in `out/rq2_tests_full.csv`.

| action (location) | checked | unchecked |
|---|---|---|
| create (archived changes) | 94.3% [91.8, 96.3], n = 6,240 | 65.0% [54.2, 76.4], n = 257 |
| create (active changes) | 82.7% [74.2, 89.8], n = 922 | 34.6% [19.5, 52.2], n = 370 |
| create (all) | 92.8% [90.0, 94.9], n = 7,162 | 47.1% [36.0, 59.6], n = 627 |
| update (all) | 96.6% [95.4, 97.5], n = 18,290 | 78.4% [66.4, 88.7], n = 1,178 |
| delete (all; file should be gone) | 25.1% present [15.7, 37.1], n = 542 | 36.4% present, n = 33 |

![Figure 2](../out/figures/rq2_exists_full.png)
**Figure 2.** *Checked tasks almost always name a file that exists; unchecked create tasks often
do too.* File existence at the anchor commit by task action and checkbox, archived vs active
changes; bars show 95% repository-bootstrap CIs, numbers are references.

**False ticks are rare once validated.** Automatically, 4.5% of checked create/update references
(4.9% including deletes) name a file missing at the anchor. Of 100 such cases checked against
git history, only 33 are real false ticks (precision 33%, Wilson CI [25, 43]). The rest are
work that did happen or was never asked for: files created after the anchor (18, of which 14 in
active changes), files that existed and were removed before the change closed (11), alternative
or conditional paths ("`a.py` (or `b.py`)", 7), files named as a source to port or copy from (6),
paths in other repositories or import specifiers (7), renamed files (3) and other cases. Precision
is 39% in archived changes and 12.5% in active ones, where "missing" is mostly a timing effect.
Applied to the automatic rate, **about 1.5% of checked create/update tasks name a file that
never appeared**. A blind human second rater agreed with the first rater on 19 of 20 cases (95%,
κ = 0.93) and on all 20 for confirmed vs not (κ = 1.0). The action tagger was right on 50 of 60
checked tags (83%), and on all 15 create tags.

**The plan lags the code.** The mismatch runs the other way. **65.0% [54.2, 76.4] of unchecked
create tasks in archived changes name a file that already existed when the change was archived**
(n = 257, 44 repositories). **14.4% [11.7, 18.1] of 12,237 archived changes keep at least one
open task**; among them a median 18.4% of tasks stay open, and such changes occur in 54% of
repositories (238 of 441). A keyword pass over these open items puts 45% as verification or
testing steps, 40% as other implementation work, and the rest as deployment, documentation or
explicitly deferred work. Conversely, **40.9% [35.6, 46.4] of 2,310 active changes have every
task checked** but were never archived.

**Delete tasks are inconclusive.** A quarter of checked delete tasks name a file that is still
present, and checked and unchecked delete tasks do not differ (p = 0.22, 33 unchecked). Few
cases and suffix matching (another file with the same path ending counts as present) make this
the least reliable cell.

**Sensitivity.** The pattern holds at every star level: checked create tasks have their file
92.1% (≥1 star, 131,522 references in 1,970 repositories), 92.8% (≥10) and 93.2% (≥100, 11,680
references in 132 repositories) of the time; archived changes with open tasks are 17.4%, 14.4%
and 17.3%.

### 4.3 RQ3: How common are unfinished specs once tool text is removed?

**Most "unfinished" text is the tool's.** Raw, 7.3% [5.7, 9.1] of the 52,697 specs carry an
unfinished marker; after removing tool-written lines, **0.6% [0.4, 0.8]** do (Table 5). Raw counts
overstate human-left unfinished text about twelve-fold.

**Table 5. Share of specs with an unfinished marker, raw and after removing tool text (95%
repository-bootstrap CI).** 52,697 specs, 1,340 repositories, ≥10 stars, strict flag. Source:
`out/rq3_full_main.csv`.

| tool / role | specs (repos) | raw | after removing tool text |
|---|---|---|---|
| OpenSpec / living | 9,779 (465) | 34.0% [27.4, 40.6] | 0.4% [0.2, 0.7] |
| OpenSpec / archived | 25,209 (448) | 0.3% [0.0, 0.6] | 0.0% [0.0, 0.1] |
| OpenSpec / change proposal | 4,774 (355) | 0.0% [0.0, 0.1] | 0.0% [0.0, 0.1] |
| Spec Kit / feature | 3,481 (353) | 4.9% [3.1, 6.9] | 3.1% [1.7, 4.8] |
| generic `specs/` | 3,600 (241) | 4.3% [2.3, 7.1] | 1.5% [0.6, 2.4] |
| Claude Code / config | 112 (78) | 6.2% [1.7, 12.5] | 5.4% [1.0, 11.2] |
| all SDD specs | 52,697 (1,340) | 7.3% [5.7, 9.1] | 0.6% [0.4, 0.8] |

![Figure 3](../out/figures/rq3_raw_vs_stripped.png)
**Figure 3.** *Removing tool-written text collapses the OpenSpec rate but not the Spec Kit rate.*
Share of flagged specs, raw and after removal, for groups with at least 20 repositories.

**OpenSpec: the signal is the tool.** One third of living specs (34.0%) carry the `TBD` Purpose
line that OpenSpec writes when a change is archived; removing it leaves 0.4%
(33.5 points [27.0, 39.5]; 3,280 specs lose their flag and none gain one). Archived changes and
change proposals are essentially clean.

**Spec Kit: the signal is human.** Removing template text only moves Spec Kit features from 4.9%
to 3.1% (1.8 points [0.8, 3.3]). The residual is mostly open `[NEEDS CLARIFICATION]` items that
nobody closed (63% of flagged features; 2.0% of all feature specs). After removal, Spec Kit
features carry more markers than OpenSpec living specs (3.1% vs 0.4%, difference −2.7 points
[−4.3, −1.3], permutation p = 10⁻⁴, h = −0.22). Kiro, measured on the sample only, is at 0.0–0.4%
per artefact kind.

**Validation and sensitivity.** In round 2, on held-out repositories with the final rules, 76%
[63, 86] of residual flags were truly human-left unfinished text, 25 of 25 stripped lines were
truly tool text, and 23 of 25 lines dropped by the strict rules were correctly dropped (round 1,
used for tuning, had 42% residual precision). The residual 0.6% thus overstates human-left
markers by about a quarter. One repository writes its own variant of the Purpose line in 268
living specs; counting it as human would raise OpenSpec living to 3.2% [0.3, 8.8], without
changing the conclusion. The ordering of tools holds at ≥0, ≥1 and ≥100 stars (OpenSpec living
0.9%, 1.1%, 0.2%; Spec Kit feature 2.9%, 2.7%, 3.9%).

## 5 Discussion and Threats to Validity

### 5.1 What the results mean

The three RQs give a consistent picture. When teams keep using SDD, their specs are reliable in
the strong sense: a checked task almost always names code that exists (RQ2), and specs are
almost never left with human placeholders (RQ3). What lags is maintenance. Over a quarter of repositories stop updating tracked spec files within three months while their code keeps changing, though some plan elsewhere and many return (RQ1), and within the specs that are kept, the bookkeeping trails the code: boxes stay unchecked
after the file exists, changes are archived with their test tasks still open, and fully done
changes are never archived (RQ2). This matches the practitioners' account that specs are checked
against code when a change completes, not over time [SpecMine]: at the moment of completion the
spec is honest, and afterwards it drifts or is dropped.

The title therefore holds in a narrower sense than "specs lie". Plans lag code by being left
behind, not by claiming work that was never done. Much of the apparent unfinished state is also
the tools' own doing: OpenSpec writes a `TBD` line into a third of living specs, and any study
that counts markers without removing tool text will overstate unfinished work by an order of
magnitude.

**Implications for tool builders.** Prompt to check a box when its named file appears; warn
before archiving a change with open tasks, especially testing tasks; prompt to archive changes
whose tasks are all checked; and do not write placeholder text into living specs. **For
researchers**, raw SDD artefacts mix tool and human text, and automatic spec–code signals need
manual validation: RQ2's raw false-tick rate fell by two thirds once validated.

### 5.2 Threats to validity

**Construct validity.** File existence does not show that a task was implemented correctly,
particularly for update tasks; we treat it as a necessary condition. A marker line is a proxy for
unfinished text (24% of RQ3's residual flags are sentences about markers, so rates are upper
bounds). Dropout is defined by thresholds (G, K); the rate changes little with G but ranges from 30% to 55% as K goes from 10 to 1. RQ2's lagging-box
rate and the open-item categories are not manually validated, and suffix path matching makes
"exists" generous for short paths, so delete results are inconclusive. The RQ1 detector misses planning outside tool folders, which overstates how many teams stop planning (6 of 20 sampled dropouts), and counts some tool scaffolding as spec work; ignoring commits that touch only scaffolding leaves 180-day dropout at 37.8%.

**Internal validity.** In RQ2 the checked state comes from the July crawl while existence comes
from the anchor commit; for active changes this misclassifies code that arrived later, which
validation confirms (21 of 24 active cases were not real false ticks). We therefore lean on
archived changes. RQ3's rules were tuned on round 1 and evaluated on held-out repositories in
round 2. Bot commits are removed by name patterns, but agent-authored commits count as
development (RQ1) and agent-written specs count as human text (RQ3).

**Conclusion validity.** Counts cluster in large repositories, so all intervals resample
repositories and validation samples cap cases per repository. Many labels were assigned by AI assistants and may share systematic errors that agreement between them cannot reveal. RQ2 has a blind human second rater (κ = 0.93), RQ3 has only a same-labeller spot check, and RQ1 has two AI raters, no human one, and low agreement on dropouts (κ = 0.25). χ² and McNemar p-values assume
independent observations and are optimistic; the bootstrap intervals are the primary evidence.
Tool contrasts compare different repositories and are descriptive, not causal. Groups with
fewer than about 20 repositories are not interpreted.

**External validity.** SpecMine only holds specs present at crawl time: repositories that deleted
their specs before July 2026 are missing, which pushes RQ1 dropout down, and RQ3 rates
describe surviving specs. Most adoption happened in 2026, so follow-up is short; RQ1 uses
censoring and extends follow-up to December 2026. The main cohort is popular repositories
(≥10 stars); sensitivity runs at other thresholds give the same conclusions. RQ2 covers OpenSpec
only, and Kiro appears in RQ3 on the sample only and not in RQ1.

### 5.3 Ethics

All data comes from public repositories in the published SpecMine dataset. We report aggregates
only and name no individual developer. Per-commit author names and e-mail addresses from the RQ1
clones are never committed to the replication package, and the validation sheets list public
repository paths without author identities.

## 6 Conclusion

We measured three ways in which spec-driven plans can lag code, on SpecMine v1.0 extended with
git history to December 2026. Updates to tracked specs often stop early (27.9% of repositories within 90 days while code continues), but the specs that remain are honest: checked tasks name existing
code (92.8% vs 47.1%), validated false ticks are about 1.5%, and human-left unfinished markers
are rare (0.6% once tool text is removed). The lag is in maintenance and bookkeeping: unchecked
boxes for finished work, archived changes with open tasks, and abandoned specs. Our replication
package pins the data versions and contains the scripts for every table and figure and all
validation sheets.

**Future work.** Have people label the RQ1 samples and the lagging-box signal; track planning files outside tool folders; check update
tasks against diffs rather than file existence; link task checks to the commits and pull requests
that change the named files; extend RQ1 and RQ2 to Kiro once full-corpus text and metadata are available.

## References

- [Aghajani19] E. Aghajani, C. Nagy, O. L. Vega-Márquez, M. Linares-Vásquez, L. Moreno, G. Bavota,
  M. Lanza. Software documentation issues unveiled. In *Proc. ICSE*, pp. 1199–1210, 2019.
- [Cohen60] J. Cohen. A coefficient of agreement for nominal scales. *Educational and
  Psychological Measurement* 20(1):37–46, 1960.
- [Efron93] B. Efron, R. J. Tibshirani. *An Introduction to the Bootstrap.* Chapman & Hall, 1993.
- [Kalliamvakou14] E. Kalliamvakou, G. Gousios, K. Blincoe, L. Singer, D. M. German, D. Damian.
  The promises and perils of mining GitHub. In *Proc. MSR*, 2014.
- [Landis77] J. R. Landis, G. G. Koch. The measurement of observer agreement for categorical data.
  *Biometrics* 33(1):159–174, 1977.
- [Miller19] C. Miller, D. G. Widder, C. Kästner, B. Vasilescu. Why do people give up FLOSSing? A
  study of contributor disengagement in open source. In *Proc. OSS*, 2019.
- [Potdar14] A. Potdar, E. Shihab. An exploratory study on self-admitted technical debt. In
  *Proc. ICSME*, pp. 91–100, 2014.
- [SpecMine] S. Agarwal, A. Singhal, T. Breaux, B. Vasilescu. SpecMine: A large-scale corpus of
  spec-driven development artifacts. In *Proc. MSR*, 2027, to appear. arXiv:2608.25202.
- [Tan24] W. S. Tan, M. Wagner, C. Treude. Detecting outdated code element references in software
  repository documentation. *Empirical Software Engineering*, 2024. doi:10.1007/s10664-023-10397-6.
- [Widder18] D. G. Widder, M. Hilton, C. Kästner, B. Vasilescu. I'm leaving you, Travis: A
  continuous integration breakup story. In *Proc. MSR*, 2018.
- [Wen19] F. Wen, C. Nagy, G. Bavota, M. Lanza. A large-scale empirical study on code-comment
  inconsistencies. In *Proc. ICPC*, 2019.
- [Wilson27] E. B. Wilson. Probable inference, the law of succession, and statistical inference.
  *J. American Statistical Association* 22(158):209–212, 1927.
- [Aalen78] O. O. Aalen, S. Johansen. An empirical transition matrix for non-homogeneous Markov
  chains based on censored observations. *Scandinavian J. of Statistics* 5(3):141–150, 1978.
- [Cox72] D. R. Cox. Regression models and life-tables. *J. Royal Statistical Society B*
  34(2):187–220, 1972.
- [Mantel66] N. Mantel. Evaluation of survival data and two new rank order statistics arising in
  its consideration. *Cancer Chemotherapy Reports* 50(3):163–170, 1966.
- Tools: OpenSpec (github.com/Fission-AI/OpenSpec), GitHub Spec Kit (github.com/github/spec-kit),
  AWS Kiro (kiro.dev).

## Appendix A: Contributions Statement

All team members agreed on this statement. [TODO: team: confirm]

- **Prajwal Arage**
  - Obtained the SpecMine data for RQ2 (full Parquet tables at a pinned revision) and recorded the
    dataset versions used by the team.
  - Designed RQ2 and directed its implementation in `rq2/`: the `tasks.md` parser and action
    tagger, the reference–task join and filters, the cross-tab with repository-bootstrap
    intervals, the significance tests and the star sensitivity; produced Table 4 and Figure 2.
  - Built the RQ2 validation (sample draws, git evidence from 66 repositories, labelling guide)
    and was the blind second rater on 20 cases.
  - Wrote the shared report material and the RQ2 material; presents the introduction, design and
    RQ2 slides. [TODO: Prajwal: confirm sections]
- **Pranav Kumaar Sridhar**
  - Designed RQ1 and directed its implementation in `rq1/`: the cohort, the git mining of 1,204
    repositories past the snapshot, the competing-risks survival analysis, the Cox models and the
    sensitivity runs; produced Table 3 and Figure 1.
  - Directed the RQ1 validation; its labels were assigned by AI assistants. Presents the RQ1
    slides. [TODO: Pranav: confirm]
- **Nitish Rathore**
  - Designed RQ3 and implemented it in `rq3/`: the unfinished-marker flags, the tool-text catalogue
    and stripping, repository-bootstrap rates by tool and role, star sensitivity and the
    significance tests; produced Table 5 and Figure 3.
  - Built the RQ3 validation: two rounds of 100 specs (the second on held-out repositories) and a
    28-label spot check.
  - Report lead; presents the RQ3 and conclusion slides. [TODO: Nitish: confirm sections]

**Use of AI assistants.** The RQ2 code was written with the AI coding assistant Kiro, directed by
P. Arage; Kiro also assigned the first-round RQ2 validation labels (100 cases, 60 tags), which a
human re-labelled in part (20 cases, blind). RQ3 validation labels were assigned by Claude and
spot-checked by the same labeller. The RQ1 code was written with the AI coding assistant Claude, directed by P. K. Sridhar; a second assistant, Codex, audited it and found an error in how the spot-check sample was drawn, since fixed. All RQ1 validation labels (90 commits, 40 repositories) were assigned by Claude (reported) and Codex (agreement only); no person labelled any RQ1 case. This report and the slides were drafted
by an AI agent from the team's notes in `report/` and then reviewed and edited by the team.

---

### Open items before submission (remove this list from the PDF)

1. **Pranav:** confirm the contributions entry and the AI-use statement for RQ1.
2. **Prajwal, Nitish:** confirm the report sections and slides each of you writes or presents.
3. **Team:** agree on the contributions statement; render to PDF (11 pt, 1-inch margins, letter)
   and check the 10-page limit. The draft is about 6,300 words including tables, plus 3 figures, which
   may run slightly over 10 pages; if it is over, cut §2 first, then the RQ3 Spec Kit paragraph.
