<!--
DRAFT v1 slide deck, 7 minutes strict (stopped at 8). 10 presented slides + backup.
One idea per slide; speaker notes under each. Figures are repo paths.
Timing: intro 1:40 (Prajwal), RQ1 1:40 (Pranav), RQ2 1:40 (Prajwal), RQ3 1:20 + conclusion 0:40 (Nitish).
RQ1 numbers come from report/rq1.md (frozen Dec 15, 2026).
-->

---

## 1. Plans Lag Code: Does Spec-Driven Development Stick?

Prajwal Arage · Pranav Kumaar Sridhar · Nitish Rathore — CS 520, MSR 2027 Mining Challenge

> **Specs that teams keep are honest, but teams drop them fast and their bookkeeping trails the code.**

*Notes (Prajwal, 0:20):* We mined SpecMine, the MSR 2027 challenge dataset of spec-driven
development, to ask whether teams keep their specs in step with their code. Short answer in the
box: the specs that survive are honest; what lags is whether they are kept at all, and their
bookkeeping.

---

## 2. The problem

- SDD tools (Spec Kit, OpenSpec, Kiro): write a spec, an AI agent implements it; **the spec is the source of truth**
- Stale specs mislead agents; nobody has measured whether teams keep them
- **RQ1** Do repos stop updating specs while code continues?
- **RQ2** Do checked tasks point to code that exists?
- **RQ3** How much "unfinished" text is human, not the tool's?

*Notes (Prajwal, 0:40):* Docs drifting from code is an old problem, and teams abandon tools like
CI. SDD raises the stakes because an agent acts on the spec. The SpecMine authors list spec–code
sync and abandonment as open questions. Our three RQs map to challenge directions 5, 3 and 2.

---

## 3. Design

- **SpecMine v1.0** (July 2026): 470,795 specs, 73,030 repos; + git clones to Dec 2026
- Filters: no forks/templates/archived, SDD tools only, **≥10 stars** (sensitivity ≥1, ≥100)
- N: **RQ1** 1,192 repos · **RQ2** 37,233 task–file refs, 442 repos · **RQ3** 52,697 specs, 1,340 repos
- 95% CIs everywhere; labelled samples in every RQ, **many labelled by AI assistants** (human rater in RQ2 only)

*Notes (Prajwal, 0:40):* RQ1 re-mines every repo's git history so spec and code activity come from
one source past the July snapshot. RQ2 re-parses every OpenSpec task list and checks each named
file against the git tree when the change was closed. RQ3 removes the lines tools write themselves
before counting TBDs and TODOs.

---

## 4. RQ1: Over a quarter of repos stop updating specs within 90 days

- Spec dropout = 90 days without a spec commit while ≥5 code commits land
- **27.9%** drop out by 90 days, **37.7%** [34.7, 40.7] by 180
- **42%** of dropouts later come back to specs
- Figure: `out/figures/cif_tool_full_G90.png`

*Notes (Pranav, 0:50):* We start the clock at each repo's first spec commit and stop at the first
90-day window with no spec activity. If code keeps flowing, that's dropout; if everything stops,
the project went dormant. We model both as competing risks. Left panel: dropout climbs steadily
for every tool. Many of these repos come back later, so this is often a pause.

---

## 5. RQ1: Small tools drop fastest, and some teams just plan elsewhere

| group | repos | dropout by 90 d |
|---|---|---|
| OpenSpec | 587 | 25.2% |
| Spec Kit | 341 | 30.9% |
| other named tools | 85 | **42.4%** |
| native / retrofit | 413 / 779 | 30.0% / 26.8% |

- Tool: p = 3.6×10⁻⁵ · adoption: p = 0.46
- 20 dropouts checked **by AI raters, not people**: 10 real, **6 planned elsewhere**, 4 other (raters agreed on only 11)

*Notes (Pranav, 0:50):* Smaller tools lose specs at about twice OpenSpec's rate. Starting SDD at repo creation or later makes no difference. We had two AI assistants label 20 dropouts; no person did. Six had moved planning to folders we don't track, and the two raters often disagreed. So our number means teams stop updating tracked spec files, not that they stop planning.

---

## 6. RQ2: Checked boxes are backed by code; false ticks are rare

- Checked "create" task → file exists **92.8%**; unchecked **47.1%** (+46 pp [33, 57])
- Automatic "checked but missing": 4.5% → validated precision **33%** → **≈1.5% real**
- Figure: `out/figures/rq2_exists_full.png`

*Notes (Prajwal, 0:50):* We tagged each task as create, update or delete for the file it names. A
checked create task almost always has its file. The raw false-tick signal looked like 5%, but when
we traced 100 cases through git history, two thirds were files created later, removed or renamed,
or paths the task only mentions. A blind second rater agreed on 19 of 20 cases, kappa 0.93.

---

## 7. RQ2: The plan lags the code

- **65%** of unchecked create tasks in archived changes: file already exists
- **14.4%** of archived changes keep open tasks (54% of repos); 45% are testing/verification
- **40.9%** of active changes fully checked, never archived

*Notes (Prajwal, 0:50):* The mismatch runs the other way: code arrives and the box stays empty, or a
change is archived with its test tasks still open. So plans lag code in bookkeeping, not by claiming
code that doesn't exist. Results hold at 1 and 100 stars.

---

## 8. RQ3: Most "unfinished" text is the tool's

- Raw: **7.3%** of specs carry TBD/TODO/NEEDS CLARIFICATION → after removing tool text: **0.6%**
- OpenSpec living specs: 34.0% → **0.4%** (its own auto-written `TBD` Purpose line)
- Figure: `out/figures/rq3_raw_vs_stripped.png`

*Notes (Nitish, 0:40):* We flag marker lines outside code fences, then strip OpenSpec's archive-time
Purpose line and any marker line repeated across many repos. Raw counts overstate human-left
unfinished work about twelve-fold.

---

## 9. RQ3: In Spec Kit the residual is human

- Spec Kit features: 4.9% → **3.1%**; mostly open `[NEEDS CLARIFICATION]` items
- Spec Kit vs OpenSpec living after stripping: 3.1% vs 0.4%, p = 10⁻⁴
- Validation (held-out repos): residual flags 76% truly human; stripped lines 25/25 tool text

*Notes (Nitish, 0:40):* Spec Kit's clarification markers are real and rarely closed. Labels were by
an AI assistant with a same-labeller spot check, so we treat precision as approximate. The tool
ordering holds at every star level.

---

## 10. Conclusions

- **Kept specs are honest** (RQ2, RQ3); **updates to tracked specs often stop early** (RQ1); **bookkeeping trails code** (RQ2)
- Tools: prompt to tick boxes when files appear; warn before archiving with open tasks; no TBD boilerplate
- Threats: AI-assigned labels, planning we don't track, short follow-up, existence ≠ correctness
- Lesson: automatic signals need validation (RQ2 4.5% → 1.5%; RQ1 half of sampled dropouts)

*Notes (Nitish, 0:40):* "Plans lag code" holds as abandonment and stale bookkeeping, not as specs
lying. The biggest lesson for us was how much validation moved the raw numbers. Thanks, happy to
take questions.

---

## Backup A. Funnels (not presented)

| step | RQ1 repos | RQ2 refs / repos | RQ3 specs / repos |
|---|---|---|---|
| all | 73,031 | 435,401 / 7,076 | 470,795 / 73,030 |
| SDD tool, filters | 23,529 | 418,424 / 6,976 | 392,855 / 38,705 |
| ≥10 stars | 1,231 | 52,059 / 511 | 52,697 / 1,340 |
| analysed | 1,192 | 37,233 / 442 | 52,697 / 1,340 |

## Backup B. RQ2 validation (not presented)

confirmed 33 · other 37 (existed then removed 11, alternative path 7, port source 6, repo gone 5, …)
· created later 18 · not a file 7 · moved 3 · untracked 2. Precision archived 39%, active 12.5%.
Second rater 20 cases: 95%, κ = 0.93; tagger 50/60 (create 15/15).

## Backup C. Sensitivity (not presented)

- RQ1 dropout by 180 d: G = 60 → 39.9%, G = 90 → 37.7%, G = 120 → 35.8%; K = 1 → 55.3%, K = 10 → 29.6%; ≥100★ 41.4%
- RQ1 AI raters: commits 95.6%, κ = 0.79; dropouts 11/20, κ = 0.25
- RQ2 checked create exists: ≥1★ 92.1%, ≥10★ 92.8%, ≥100★ 93.2%
- RQ3 OpenSpec living / Spec Kit feature after stripping: ≥0★ 0.9/2.9, ≥1★ 1.1/2.7, ≥10★ 0.4/3.1, ≥100★ 0.2/3.9
