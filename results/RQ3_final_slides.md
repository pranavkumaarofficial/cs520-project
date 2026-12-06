# RQ3 final slides (paste into team deck; replaces RQ3_midpoint_slides.md)

## Slide 1 – RQ3: how much "unfinished" text is the tool's, not the human's?
- Flag unfinished markers (TBD/TBA, TODO/FIXME markers, NEEDS CLARIFICATION, template tokens) outside code fences.
- Remove tool-generated lines: OpenSpec's auto-written Purpose line + marker lines repeated in ≥5 specs across ≥3 repos.
- Full SpecMine (470,795 specs); SDD tools, no archived/template/tiny, ≥10 stars: 52,697 specs, 1,340 repos. 95% CIs by repo bootstrap.

## Slide 2 – Result
| Tool / role | Specs (repos) | Raw flagged | After removing tool text |
|---|---|---|---|
| OpenSpec / living | 9,779 (465) | 34.0% [27.4, 40.6] | 0.4% [0.2, 0.7] |
| OpenSpec / archived | 25,209 (448) | 0.3% | 0.0% |
| Spec Kit / feature | 3,481 (353) | 4.9% [3.1, 6.9] | 3.1% [1.7, 4.8] |
| Generic specs/ | 3,600 (241) | 4.3% | 1.5% |
| All | 52,697 (1,340) | 7.3% | 0.6% |
- OpenSpec: the signal is the tool. Spec Kit: the signal is human (open `[NEEDS CLARIFICATION CL-00N]` items).
- Chart: results/rq3_v2_raw_vs_stripped.png

## Slide 3 – Validation and limits
- Two rounds of 100 manual labels (round 2 from repos outside the 500-repo sample): stripped lines are tool text 25/25; residual flags truly human-left 38/50 = 76% [63, 86].
- Labels by Claude; 28 re-checked against full spec text, 1 corrected (same labeler: consistency check, not inter-rater).
- One repo's custom Purpose boilerplate (268 specs) is stripped; counting it as human would put OpenSpec living at 3.2%.
- Kiro on the 500-repo sample only (0.0–0.4%); survivorship bias; tiny groups have no usable CIs.
