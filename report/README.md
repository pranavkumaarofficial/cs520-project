# Report and slides: instructions for the drafting agent

This folder holds everything needed to write the **final report** and the **presentation
slides** for *Plans Lag Code: Does Spec-Driven Development Stick?* (CS 520, Fall 2026, MSR
2027 Mining Challenge track). The team is Prajwal Arage, Pranav Kumaar Sridhar and Nitish Rathore.

You, the agent, produce two things from these files:
1. `report.md` (or LaTeX), a short SE research paper covering **all three RQs in one paper**.
2. `slides.md`, a deck for a **strict 7-minute talk** covering all three RQs.

Use only facts and numbers that appear in these files. If something you need is missing,
write `[TODO: owner, what is missing]` in your draft. Do not invent or round numbers
differently from the source. Do not look up new numbers.

## Input files

| file | owner | content |
|---|---|---|
| `shared.md` | Prajwal | title, motivation, dataset and versions, shared filters and statistics, MSR challenge mapping, related work with full references, ethics, contributions, AI-use statement |
| `rq1.md` | Pranav | RQ1, spec dropout (survival analysis) |
| `rq2.md` | Prajwal | RQ2, checkbox honesty (OpenSpec task lists vs code) |
| `rq3.md` | Nitish | RQ3, unfinished specs (placeholders after removing tool text) |
| `TEMPLATE_rq.md` | n/a | the fixed headings every `rqN.md` uses |

Every `rqN.md` has the same headings (see `TEMPLATE_rq.md`), so section *k* of one RQ file
always holds the same kind of content as section *k* of another. Each section is tagged
with where it goes: **[report: Methodology]**, **[slides]**, and so on.

If `rq1.md` or `rq3.md` is missing, older material exists: `README.md` (RQ1 section, top of
the file) and `RQ3_REPORT_SECTION.md` and `results/RQ3_final_slides.md` (RQ3). Use these
only as a fallback, and flag it in your draft.

## Hard constraints (from the course instructions)

- **Format:** main text in 11-point font, 1-inch margins on all sides, US letter paper.
  Figures, tables, captions, footnotes and references may be smaller.
- **Length:** at most **10 pages**, not counting references and appendices. Shorter is fine
  if complete; padding does not help. The course staff may skip appendices, so everything
  needed to evaluate the work must be in the 10 pages. The contributions appendix is read.
- **Required sections:** 1 Introduction, 2 Background and related work, 3 Methodology,
  4 Results, 5 Discussion and threats to validity, 6 Conclusion, then References and
  Appendix A Contributions statement.
- **MSR track must state:** which dataset (SpecMine, not GitSkills) and which version; how
  data was selected, filtered and processed; **how many data points each analysis is based
  on**; and how the RQs relate to the challenge description.
- **Presentation:** 7 minutes, strict (stopped at 8, no credit for slides not reached),
  then TA questions. Cover: the problem (RQs, dataset, a one-sentence summary on the
  slide), the design, the results (**the bulk of the talk**) and the conclusions (meaning,
  threats, lessons). All three members speak.
- **Deliverables (Dec 15, 11:55 PM EST, Canvas):** report PDF with the contributions
  appendix, slides PDF, and a link to the repository
  (https://github.com/pranavkumaarofficial/cs520-project).

## Grading rubric and where the points come from

| criterion | pts | what earns it | source |
|---|---|---|---|
| Presentation | 10 | within 7 min, clear slides, focused on results, more than one speaker | the `[slides]` sections, timing plan below |
| Format and clarity | 10 | 11 pt, margins, ≤10 pages; legible labelled figures and tables; **states what was found, not only what was done** | style rules below |
| Introduction and related work | 10 | problem, why it matters, RQs stated, **answers summarised in the intro**; related work cites published papers and relates them to this project | `shared.md` §1, §6; each `rqN.md` §1 |
| Methodology | 15 | data, pipeline, design per RQ, repeatable; dataset named; selection, filters and **N per analysis** | `shared.md` §2–3; each `rqN.md` §2–3 |
| Results | 25 | every RQ answered, statistical tests where relevant, results make sense, RQs tied to the challenge | each `rqN.md` §4–5; `shared.md` §4 |
| Discussion, threats, conclusion | 10 | what results mean, credible threats and mitigations, future work | each `rqN.md` §6–7; `shared.md` §5 |
| Replication package | 15 | README explains install, data and how to reproduce every table and figure | each `rqN.md` §8 (cite these in the paper) |
| Slides and contributions | 5 | slides submitted; contributions list specific work per member | `shared.md` §8 |

Negative or modest results lose no points if they are reported honestly and explained.
Each RQ has corrections that came out of validation (for example, RQ2's automatic "false
tick" rate fell from 4.9% to about 1.5% after manual checking). **Report the validated
numbers as the headline and the raw ones as context.** Reviewers reward this.

## Report outline and page budget (10 pages)

| section | pages | content | sources |
|---|---|---|---|
| Title, authors, abstract | 0.3 | abstract of 150–200 words: problem, data, the three answers with one number each | `shared.md` §0, each `rqN.md` §1 |
| 1 Introduction | 1.0 | motivation; the three RQs as a numbered list; **one paragraph or bullet with the answer and key number for each RQ**; contributions; challenge fit | `shared.md` §1, §4; `rqN.md` §1 |
| 2 Background and related work | 1.0 | SDD tools and their artefacts; doc and code drift; abandonment; TODO and SATD; one sentence per paper on how this project relates | `shared.md` §6 |
| 3 Methodology | 3.0 | 3.1 data and shared filters (one funnel table for all RQs if possible); 3.2 shared statistics; 3.3 to 3.5, one subsection per RQ (definitions, pipeline, validation design, N) | `shared.md` §2–3; `rqN.md` §2–3 |
| 4 Results | 3.3 | 4.1 to 4.3, one per RQ: main table or figure, tests, validation results, sensitivity in one sentence | `rqN.md` §4–5 |
| 5 Discussion and threats | 1.0 | 5.1 what the three results mean together ("plans lag code"?); 5.2 threats grouped as construct, internal, external and conclusion validity, each with its mitigation | `shared.md` §5; `rqN.md` §6 |
| 6 Conclusion | 0.4 | contributions, findings, future work | `rqN.md` §7 |
| References | n/a | full entries from `shared.md` §6 and each `rqN.md` | |
| Appendix A Contributions | n/a | per member, specific | `shared.md` §8 |

**Budget for figures and tables:** at most one figure and one table per RQ in the main text,
plus the funnel table. Each `rqN.md` marks which ones are **[main]** and which are
**[appendix]**.

## Merge rules

- **One methodology for the shared parts.** Data source, star filters (main ≥10, sensitivity
  ≥1 and ≥100), the repository-cluster bootstrap and the privacy rule are described once
  in 3.1 and 3.2, and each RQ subsection refers back to them.
- **Same terms everywhere.** Use the glossary in `shared.md` §7. Example: "archived change",
  never "closed change" in one place and "finished change" in another.
- **Numbers:** keep the precision given in the source (percent with one decimal, CIs in
  brackets `[lo, hi]`). Always give N (references, specs or repos) next to a rate the first
  time it appears.
- **Validation by AI:** some manual labels were made by AI assistants (stated in each RQ
  file). Say this plainly in Methodology and in the threats. Never describe AI labels as
  human labels.
- **Tie it together.** The title is a claim: plans lag code. Each RQ file's §7 says whether
  its RQ supports it. The Discussion must say honestly where the claim holds and where it
  does not.

## Style rules

- Results sections lead with the finding: "Checked tasks almost always point to existing
  code (92.8% vs 47.1%)", not "We computed the existence rate".
- Short sentences, active voice, no filler. Define every term before use.
- Every figure and table has a caption that states the takeaway and the N.
- Cite published papers for claims about prior work; websites only for tools.

## Slides plan (7 minutes, about 11 slides)

| # | slide | time | speaker |
|---|---|---|---|
| 1 | Title plus one-sentence summary of the whole project | 0:20 | Prajwal |
| 2 | Problem: SDD and why "does it stick?" matters; the three RQs; dataset in one line | 0:40 | Prajwal |
| 3 | Design: SpecMine v1.0, filters, funnel, what each RQ measures | 0:40 | Prajwal |
| 4–5 | RQ1 results (from `rq1.md` §9) | 1:40 | Pranav |
| 6–7 | RQ2 results (from `rq2.md` §9) | 1:40 | Prajwal |
| 8–9 | RQ3 results (from `rq3.md` §9) | 1:40 | Nitish |
| 10 | Conclusions: what it means together, threats, lessons | 0:40 | Nitish |
| 11 | Backup only: validation details and sensitivity tables for questions (not presented) | n/a | all |

Results get about 5 of the 7 minutes, as the rubric asks. One idea per slide, at most
about 30 words of text plus one figure or table. Put speaker notes under each slide.

## Done checklist for the drafting agent

- [ ] Each RQ is stated in the intro and answered there with a number.
- [ ] Dataset name and version, filters, and N for every analysis are in Methodology.
- [ ] Every result has an uncertainty measure; tests are reported where the RQ file gives them.
- [ ] Validation precision or agreement is reported for every RQ, including who labelled.
- [ ] Threats include survivorship, measurement error, AI labelling and short follow-up.
- [ ] Every figure and table referenced in the text exists at the path given.
- [ ] The repository URL and how to reproduce are mentioned (Methodology or the end of the intro).
- [ ] The contributions appendix is filled in for all three members.
- [ ] Main text ≤10 pages at 11 pt with 1-inch margins; slides fit 7 minutes.
- [ ] Every `[TODO]` is listed at the end of the draft so the team can resolve it.
