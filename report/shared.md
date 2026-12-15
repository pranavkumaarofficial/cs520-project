# Shared content (all RQs)

Owner: Prajwal Arage (data). Items marked `[TODO: <owner>]` need the named teammate to confirm
or fill them in. Per-RQ facts live in `rq1.md`, `rq2.md` and `rq3.md`. If a number here
disagrees with an RQ file, the RQ file wins.

## 0. Title, authors, summary [report: title, abstract; slides: 1]

- **Title:** Plans Lag Code: Does Spec-Driven Development Stick?
- **Authors:** Prajwal Arage, Pranav Kumaar Sridhar, Nitish Rathore. CS 520 Fall 2026, Team
  Claude Belters (MSR 2027 Mining Challenge track).
- **One-sentence summary (draft; finalise once all RQ files are in):** Mining SpecMine
  (470,795 specs in 73,030 repositories), we find that many teams stop updating the spec files we track while code work continues (27.9% of repositories within 90 days, RQ1). Specs that are kept
  are mostly honest about code that exists (RQ2), and few carry unfinished markers once
  tool-written text is removed (0.6% [0.4, 0.8] of 52,697 specs, against 7.3% raw, RQ3). The
  lag is in bookkeeping such as open checkboxes and unclosed changes, not in placeholders.

## 1. Motivation [report: Introduction]

- Spec-driven development (SDD) tools (GitHub Spec Kit, OpenSpec, AWS Kiro and others,
  mostly released in 2025) have developers or agents write a natural-language
  specification that an AI coding agent implements. The tools treat the spec as the source
  of truth.
- If the spec is the source of truth, it matters whether teams keep it up to date. A stale
  spec misleads the agent and the reviewers who rely on it. Prior work shows that
  documentation and comments drift from code (Aghajani et al. 2019; Wen et al. 2019; Tan et
  al. 2024) and that teams abandon tooling they adopted (Widder et al. 2018). Nobody has
  measured either for SDD.
- The SpecMine authors list spec–code sync and spec abandonment as open questions. Their
  practitioner interviews report that spec–code checks happen mainly when a change is
  completed rather than over time (Agarwal et al. 2027).
- **Three RQs**, each looking at a different way plans can lag code:
  - **RQ1 (dropout):** How often do repositories stop updating their specs while development
    continues, how quickly, and does it differ by SDD tool or by how the tool was adopted?
  - **RQ2 (checkbox honesty):** In OpenSpec task lists, do checked-off tasks point to code
    that exists, and how often do unchecked tasks or finished changes lag behind work
    already done?
  - **RQ3 (unfinished specs):** After removing text the tools generate themselves, how
    common are unfilled placeholders, TODOs and open clarification markers, by tool and
    lifecycle role?
  
- **Contributions:**
  1. The first measurement of spec dropout in SDD (RQ1).
  2. A task-level check of OpenSpec checklists against the git tree, with validated
     precision (RQ2).
  3. A separation of tool-written from human-left unfinished text (RQ3).
  4. A replication package with pinned data versions and manual validation sheets.

## 2. Data [report: Methodology 3.1]

- **Dataset:** SpecMine (MSR 2027 Mining Challenge; Agarwal, Singhal, Breaux, Vasilescu,
  MSR 2027). Snapshot v1.0, collected July 2026 (broad census cutoff July 11, 2026).
  - 470,795 spec files in 73,030 repositories, attributed to 17 named SDD tools plus path buckets;
  - a Kiro census of 98,574 artefacts in 12,910 repositories;
  - 780,335 spec-file commits;
  - 266,230 OpenSpec change artefacts and 435,401 OpenSpec task-to-code references;
  - 5,992 spec-touching PRs.

  We do not use GitSkills.
- **Versions used per RQ** (state them in the paper; the challenge asks for exact versions):

| RQ | source | version |
|---|---|---|
| RQ1 | Hugging Face Parquet mirror `ShyAgarwal/specmine` (`spec_files`, `spec_file_commits`) plus blobless git clones of every cohort repo (mined Dec 2026) | same revision as RQ2, checked by SHA-256 |
| RQ2 | Hugging Face Parquet mirror `ShyAgarwal/specmine` | revision `ca682c69725fd476cd8a44bf39f1a4ba6969e67c` (Aug 25, 2026) |
| RQ3 | Zenodo archive (DOI 10.5281/zenodo.22102779), v1.0 | `spec_files`, `spec_content_features`, `specs.jsonl.gz` |
| prototyping (all) | 500-repo sample, GitHub `shyamagarwal13/specmine-official` | commit `da606c8` (Nov 9, 2026); star-curated, not used for reported numbers |

- **Extra data (bring your own data):**
  - RQ1: blobless clones of the cohort repos give the spec and development commits after the
    July cutoff, up to December 2026.
  - RQ2: blobless clones of the 66 validation repos (Nov 13, 2026).
  - No personal data is published (see §5, ethics).

## 3. Shared filters and statistics [report: Methodology 3.1–3.2]

- **Shared filters** (each RQ applies them to its own unit; the numbers are in the RQ files):
  - no forks, templates or archived repositories;
  - no auto-generated app repositories (the caffeine.ai app generator);
  - SDD tools only (path buckets such as `adhoc_other`, `docs_embedded` and `root_bare` are dropped);
  - de-duplication where copies occur (RQ2: copied `tasks.md`);
  - main analysis on repositories with **≥10 stars**, with sensitivity runs at ≥1 and ≥100
    (RQ3 also ≥0).
- **Funnel table [main]:** one table with a column per RQ showing the unit and N at each step.
  RQ2 rows: `rq2.md` §2. RQ3 rows (unit: spec files; repos where known): `rq3.md` §2 (470,795
  all specs; 466,270 specs in 72,507 repos after fork, archived, template and tiny filters;
  392,855 in 38,705 repos with an SDD tool; **52,697 in 1,340 repos with ≥10 stars**).
  RQ1 rows (unit: repositories): `rq1.md` §2.
- **Shared statistics:** specs and references cluster within repositories, so every RQ
  reports 95% intervals from a **cluster bootstrap that resamples repositories** (2,000
  draws). The exception is RQ1, whose unit is the repository: it uses Aalen–Johansen cumulative incidence with 95% CIs, cause-specific log-rank tests and cause-specific Cox models.
- **Label validation in every RQ:**
  - RQ1: 90 commits and 40 repositories (20 of them dropouts), labelled by two AI assistants; no human rater.
  - RQ2: 100 checked-but-missing cases, a 60-case tag check and a blind second rater on 20.
  - RQ3: two rounds of 100 specs plus a 28-label spot check.

## 4. Fit to the MSR 2027 challenge [report: Introduction and Results]

The challenge call (https://2027.msrconf.org/track/msr-2027-mining-challenge) lists example
SpecMine directions. Our RQs map to them as follows:

| RQ | challenge direction (quoted topic) |
|---|---|
| RQ1 | **5. Lifecycle, evolution, and abandonment**: "What are the churn and half-life of a spec, how often are specs abandoned …, and what predicts abandonment?" |
| RQ2 | **3. The spec–code relationship**: "A spec names the files it expects to change. How often does that code actually exist …?"; and **5**: "open tasks that never close" |
| RQ3 | **2. Anatomy and quality of specifications**: "unfilled placeholders" and "How much of a spec is reused template boilerplate …"; and **5**: "placeholders never filled" |

The challenge asks authors to state the dataset version, which §2 provides.

## 5. Cross-RQ threats and ethics [report: Discussion]

| threat | applies to | mitigation |
|---|---|---|
| Survivorship: SpecMine only holds specs present at the July 2026 crawl; repos that deleted specs are missing | all | dropout and unfinished rates are read as lower or upper bounds as appropriate; stated per RQ |
| Short follow-up: about 92% of specs were first committed in 2026 | RQ1, RQ2 | censoring in RQ1; RQ1 extends follow-up to December 2026 with git clones |
| Popular-repo cohort (≥10 stars) | all | sensitivity at ≥1 and ≥100 stars; conclusions checked at each level |
| A few large repos dominate counts | all | repo-cluster bootstrap; macro means; per-repo caps in validation samples |
| Noisy automatic signals (parsing, tool boilerplate, path resolution) | all | manual validation per RQ with precision or agreement reported |
| AI-assisted labelling | all | stated openly; RQ1 has two AI raters and no human one (κ = 0.79 on commits, 0.25 on dropouts); RQ2 has a blind human second rater (κ = 0.93); RQ3 has a same-labeler spot check |
| Agent-authored commits and specs | RQ1, RQ3 | counted as development or human text; stated as a limitation |
| Small tools | RQ1, RQ3 | per-tool intervals; tools with few repos flagged and not interpreted |

**Ethics** (MSR asks for a short section; put it in the Discussion):
- All data comes from public repositories in the published SpecMine dataset.
- We report aggregates only.
- Per-commit author names and emails from the RQ1 clones are never committed (`.gitignore`).
- The validation sheets list public repository paths but no author identities.
- No individual developer is named or judged in the paper.

## 6. Related work with full references [report: Background and related work, References]

Use one or two sentences per paper, each ending with how this project relates to it.

**Spec-driven development and the dataset**
- [SpecMine] S. Agarwal, A. Singhal, T. Breaux, B. Vasilescu. "SpecMine: A Large-Scale Corpus
  of Spec-Driven Development Artifacts." Proc. 24th Int. Conf. on Mining Software
  Repositories (MSR 2027), to appear. arXiv:2608.25202, doi:10.48550/arXiv.2608.25202.
  (This is the challenge's required citation. The arXiv version is now titled "Spec-Driven
  Development as Prescribed and as Practiced".)
  - *Relation:* provides the corpus. Its interviews report that practitioners check specs
    against code mainly when a change is completed, which RQ2 measures at the archive
    commit. Its open questions on sync and abandonment motivate RQ1 and RQ2.

**Documentation and comment drift (RQ2, RQ3)**
- [Aghajani19] E. Aghajani, C. Nagy, O. L. Vega-Márquez, M. Linares-Vásquez, L. Moreno,
  G. Bavota, M. Lanza. "Software Documentation Issues Unveiled." ICSE 2019, pp. 1199–1210.
  - *Relation:* a taxonomy of documentation issues, including outdated content. We study a
    new documentation type, specs, that agents execute.
- [Wen19] F. Wen, C. Nagy, G. Bavota, M. Lanza. "A Large-Scale Empirical Study on
  Code-Comment Inconsistencies." ICPC 2019.
  - *Relation:* code changes often leave comments inconsistent. RQ2 checks the analogous
    spec-to-code link at task level.
- [Tan24] W. S. Tan, M. Wagner, C. Treude. "Detecting outdated code element references in
  software repository documentation." Empirical Software Engineering, 2024,
  doi:10.1007/s10664-023-10397-6.
  - *Relation:* detects references in docs to code that no longer exists. RQ2 applies the
    same idea, a named file checked against the tree, to OpenSpec task lists, and adds the
    checkbox as a claim of completion.

**Abandonment and disengagement (RQ1)**
- [Widder18] D. G. Widder, M. Hilton, C. Kästner, B. Vasilescu. "I'm Leaving You, Travis: A
  Continuous Integration Breakup Story." MSR 2018.
  - *Relation:* studies abandonment of an adopted development practice (Travis CI). RQ1
    asks the same question for SDD, and separates dropping specs from going inactive.
- [Miller19] C. Miller, D. G. Widder, C. Kästner, B. Vasilescu. "Why Do People Give Up
  FLOSSing? A Study of Contributor Disengagement in Open Source." OSS 2019.
  - *Relation:* disengagement at the person level. RQ1 distinguishes the whole project going
    quiet from the spec practice alone stopping. 

**Unfinished work markers (RQ3)**
- [Potdar14] A. Potdar, E. Shihab. "An Exploratory Study on Self-Admitted Technical Debt."
  ICSME 2014, pp. 91–100.
  - *Relation:* TODO-style comments as admitted unfinished work in code. RQ3 studies the
    same markers in specs and separates tool-generated ones from human ones.

**Mining GitHub (all)**
- [Kalliamvakou14] E. Kalliamvakou, G. Gousios, K. Blincoe, L. Singer, D. M. German,
  D. Damian. "The Promises and Perils of Mining GitHub." MSR 2014.
  - *Relation:* most repos are personal or inactive and forks distort samples, which
    motivates our fork, template and star filters.

**Statistics**
- [Wilson27] E. B. Wilson. "Probable inference, the law of succession, and statistical
  inference." J. American Statistical Association 22(158), 1927, pp. 209–212.
- [Cohen60] J. Cohen. "A coefficient of agreement for nominal scales." Educational and
  Psychological Measurement 20(1), 1960, pp. 37–46.
- [Landis77] J. R. Landis, G. G. Koch. "The measurement of observer agreement for
  categorical data." Biometrics 33(1), 1977, pp. 159–174.
- [Efron93] B. Efron, R. J. Tibshirani. *An Introduction to the Bootstrap.* Chapman &
  Hall, 1993.
- [Kaplan58] E. L. Kaplan, P. Meier. "Nonparametric estimation from incomplete observations."
  J. American Statistical Association 53(282), 1958, pp. 457–481.
- [Mantel66] N. Mantel. "Evaluation of survival data and two new rank order statistics arising
  in its consideration." Cancer Chemotherapy Reports 50(3), 1966, pp. 163–170.
- [Cox72] D. R. Cox. "Regression models and life-tables." J. Royal Statistical Society B 34(2),
  1972, pp. 187–220.
- [Aalen78] O. O. Aalen, S. Johansen. "An empirical transition matrix for non-homogeneous Markov
  chains based on censored observations." Scandinavian J. of Statistics 5(3), 1978, pp. 141–150.

**Tools (web references; not related work)**
- OpenSpec: https://github.com/Fission-AI/OpenSpec
- GitHub Spec Kit: https://github.com/github/spec-kit
- AWS Kiro: https://kiro.dev
- B. Böckeler, "Understanding spec-driven development: Kiro, spec-kit, and Tessl,"
  martinfowler.com, 2025 (practitioner overview, cite as background only).

## 7. Glossary (use these terms in every section) [report: all]

| term | meaning |
|---|---|
| spec | a specification file written for an SDD tool (`spec.md`, Kiro `requirements.md`/`design.md`/`tasks.md`, OpenSpec change files) |
| SDD tool | OpenSpec, Spec Kit, Kiro and the smaller named tools in SpecMine |
| change (OpenSpec) | a folder `openspec/changes/<name>/` with proposal, design and `tasks.md` |
| active change | a change still under `openspec/changes/` |
| archived change | a change moved to `openspec/changes/archive/`, i.e. declared finished |
| living spec | OpenSpec capability spec under `openspec/specs/` |
| task item, task reference, anchor commit | see `rq2.md` §3 |
| spec dropout, dormant, censored | see `rq1.md` §3 |
| tool text, strict flag | see `rq3.md` §3 |
| main cohort | repositories with ≥10 stars after the shared filters |

## 8. Contributions statement [report: Appendix A]

All members must agree on the final text. The plan assigned: Prajwal Arage (data and RQ2),
Pranav Kumaar Sridhar (RQ1 and the GitHub/git mining script), Nitish Rathore (RQ3 and report lead).

- **Prajwal Arage**
  - Obtained the SpecMine data for RQ2 (full Parquet tables, pinned revision) and recorded
    the dataset versions used.
  - Designed RQ2 and directed its implementation in `rq2/`: the `tasks.md` parser and action
    tagger, the reference–item join and filters, the cross-tab and rate analysis with
    repo-bootstrap intervals, significance tests and star sensitivity. Produced the RQ2
    table, figure and tests (`out/rq2_*`).
  - Built the RQ2 validation (sample draws, git-evidence collection over 66 repos, labelling
    guide) and was the blind second rater on 20 cases (κ = 0.93).
  - Wrote the RQ2 material and this shared report material (`report/`).
  - `[TODO: Prajwal, add which report sections and slides you write or present]`
- **Pranav Kumaar Sridhar**
  - Designed RQ1 and directed its implementation in `rq1/`: the cohort and filters, git mining of
    1,204 repositories past the SpecMine cutoff, the competing-risks survival analysis, Cox
    models and sensitivity runs. Produced the RQ1 table and figure.
  - Directed the RQ1 validation (detector recall, 90 commits, 40 repositories). The labels
    themselves were assigned by AI assistants.
  - RQ1 report section and slides.
- **Nitish Rathore**
  - Designed RQ3 and implemented it in `rq3/`: the unfinished-marker flags (broad and strict),
    the tool-text catalogue and stripping, repo-bootstrap rates by tool and role, star
    sensitivity, and the significance tests (raw vs stripped, tool contrasts).
  - Built the RQ3 validation: two rounds of 100 labelled specs (the second on held-out
    repositories) and a 28-label spot check; produced the RQ3 table and figure (`out/rq3_*`).
  - Report lead. `[TODO: Nitish, add which report sections and slides you write or present]`

**Use of AI assistants** (state this in the appendix, and briefly in Methodology):
- RQ2: the code in `rq2/` was written with the AI coding assistant Kiro, directed by
  Prajwal. Kiro also produced the first-round validation labels (100 cases and 60 tags); a
  human second rater (Prajwal) re-labelled 20 cases blind.
- RQ3: validation labels were assigned by Claude and spot-checked (`rq3/README.md`, `report/rq3.md`).
- RQ1: the code in `rq1/` was written with the AI coding assistant Claude, directed by Pranav. A second assistant, Codex, audited it and found an error in how the spot-check sample was drawn, since fixed. All validation labels (90 commits, 40 repositories) were assigned by these two assistants: Claude as first rater, Codex as second. No person labelled any RQ1 case.
- Report and slides: drafted with an AI agent from the files in `report/`, then reviewed and
  edited by the team. `[TODO: team, confirm]`
