# RQn: <short name>

<!--
How to use (RQ owners): copy this file to report/rqN.md and fill in every section.
Keep the headings and their numbers exactly as they are; the drafting agent relies on them.
Write facts, not prose to be pasted: short bullets and tables with exact numbers, N and CIs.
Give the file path for every number (a CSV or JSON in the repo), so the agent and the TA can
check it. Mark each figure or table [main] (in the 10 pages) or [appendix].
Delete these comments when done. See report/rq2.md for a filled-in example.
-->

Owner: <name> · Status: <frozen on date / draft> · Code: `<folder>/`

## 1. Question and answer [report: Introduction, Abstract]
- **RQ (verbatim, as in the intro):**
- **One-sentence answer with the key number:**
- **Two or three supporting findings:**
- **Relation to the MSR 2027 challenge:** which suggested direction (quote its number and
  topic from `shared.md` §4).

## 2. Data and cohort [report: Methodology]
- Tables or sources used (SpecMine tables, extra data such as git clones or the GitHub API) and version.
- Filter funnel: a table of step, rows and repos, ending in the analysed N.
- Unit of analysis (repo, spec, task reference ...) and the N for **every** analysis reported.

## 3. Method [report: Methodology]
- Definitions (a table: term and exact definition).
- Pipeline steps in order (what each script does).
- Statistics: estimators, intervals, tests, sensitivity runs.
- Validation design: what was labelled, how the sample was drawn (size, seed, strata),
  who labelled (human or AI; say which), the label scheme, and whether there is a second rater.

## 4. Results [report: Results]
- Main table [main] with a caption sentence that states the takeaway.
- Main figure [main]: path and a caption sentence.
- Statistical tests: test, statistic, p, effect size.
- Each finding as a bullet that starts with the claim, followed by the numbers.

## 5. Validation and sensitivity results [report: Results]
- Validation outcome (precision, agreement or kappa, with CI) and how it changes the headline.
- Sensitivity (other thresholds, star levels): one line each; do the conclusions hold?

## 6. Threats to validity [report: Discussion]
A table of threat, type (construct, internal, external or conclusion) and mitigation or remaining effect.

## 7. Meaning, limitations and future work [report: Discussion, Conclusion]
- What the result means for SDD practitioners or tool builders.
- Does it support "plans lag code"? Where yes, where no.
- Future work (one to three bullets).

## 8. Reproduction [report: Methodology footnote; replication package]
- Commands in order, with runtimes; where the data comes from; output file per table and figure.

## 9. Slide content [slides]
Two slides, about 1:40 in total. For each: a title that states the finding, at most about 30
words of bullets, one figure or table path, and speaker notes (2–4 sentences).

## 10. Claims guard [for the drafting agent]
- **Safe to claim:**
- **Do NOT claim:** (overreach to avoid)
- **Related work specific to this RQ** (full references, if not in `shared.md` §6):
