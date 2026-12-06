# RQ3 midpoint slides (paste into team deck)

## Slide 1 – RQ3: How much "unfinished" text is the tool's, not the human's?
- Question: after removing text the SDD tools generate themselves, how common are TBD/TODO/placeholder/clarification markers, by tool and lifecycle role?
- Method:
  1. Flag specs with unfinished markers (TBD/TBA/TODO/FIXME/XXX, NEEDS CLARIFICATION, Spec Kit template tokens), outside code fences.
  2. Build a catalogue of tool-generated lines: OpenSpec's auto-written Purpose line + marker lines repeated verbatim in >=5 specs across >=3 repos (Spec Kit templates).
  3. Strip them, recompute flags. 95% CIs by repo-level bootstrap (specs cluster in repos).
- Data: SpecMine 500-repo sample (28,583 specs), not representative of the full corpus.

## Slide 2 – Result: for OpenSpec, the "unfinished" signal is almost entirely the tool
| Tool / role | Specs (repos) | Raw flagged | After stripping tool text |
|---|---|---|---|
| OpenSpec / living | 4,985 (130) | 32.3% [23.4, 42.0] | **1.0%** [0.6, 1.8] |
| OpenSpec / archived | 14,708 (126) | 0.6% [0.2, 1.4] | 0.2% [0.1, 0.3] |
| OpenSpec / change proposal | 2,196 (93) | 0.2% [0.0, 0.5] | 0.2% [0.0, 0.5] |
| Spec Kit / feature | 1,781 (81) | 7.1% [4.3, 10.5] | 4.5% [2.7, 6.5] |
- 1,531 of OpenSpec's living-spec flags are one line: "TBD - created by archiving change X. Update Purpose after archive."
- Spec Kit: only ~37% of flags are template text; more of its unfinished markers are left by humans.
- Chart: results/rq3_raw_vs_stripped.png

## Speaker notes / caveats
- Raw rates overstate unfinished specs for OpenSpec by ~30x.
- Stripping rules not yet hand-validated: 30-spec check in progress (results/rq3_validation_sample.csv).
- Sample is deliberately non-representative; final report will rerun on the full corpus with Kiro and the 100-spec validation.
