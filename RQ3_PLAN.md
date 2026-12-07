# RQ3 – Unfinished specs (midpoint scope)

**RQ3:** After removing text the tools generate themselves, how common are unfilled placeholders, TODOs and open clarification markers, by tool and lifecycle role?

Assumption to confirm: "role" = lifecycle role (living spec / change proposal / tasks / design), read from the file path.

## Midpoint scope (half)

**Do**
1. Define flag families: placeholders (TBD, TODO, FIXME, template tokens such as `[FEATURE NAME]`), open clarification markers (`[NEEDS CLARIFICATION]`, "Open Questions"), empty or stub sections.
2. Compute raw flag rates on the 500-repo SpecMine sample, per tool (OpenSpec, Spec Kit) and per lifecycle role.
3. Catalogue tool-generated boilerplate (e.g. OpenSpec's auto-written "Purpose: TBD" line), strip it, recompute flags.
4. Manually label 30 flagged specs as tool-generated vs human-left; report stripping precision.
5. Wilson 95% CIs on every rate.

**Defer to final report**
- Kiro (unless it appears in the sample at no extra cost)
- Full 470k-file dataset
- 100-spec manual validation
- Sensitivity runs and role breakdowns beyond 2-3 path-based categories

## Midpoint slides
1. Flag definitions + strip-and-recompute method.
2. Raw vs stripped rate table with CIs + n=30 validation precision.
3. (Optional) One tool-generated and one human-left example.

Hypothesis (unverified): much of the "unfinished" signal is tool boilerplate. Early signal: 1,532 of 4,985 OpenSpec living specs carry the tool's own TBD line.

## Order of work
1. Inspect the 500-sample schema; confirm with Prajwal that the filtered/frozen version exists. Write flag definitions.
2. Raw flag rates, first table (safety net).
3. Pull 30 flagged specs, hand-label, build boilerplate catalogue, strip, recompute.
4. Wilson CIs, clean table, slides. Stop adding features.

Fallback if short on time: skip Spec Kit stripping; present OpenSpec as the worked example with Spec Kit raw rates only.

## Status (Dec 6, 2026)
All RQ3 scope done on the full SpecMine release; see `RQ3_REPORT_SECTION.md` for method, results, validation and limitations.
- [x] Flag definitions (broad + strict), strip-and-recompute, repo-bootstrap CIs
- [x] Full corpus (470,795 specs), filters, sensitivity at >=0/1/10/100 stars
- [x] Kiro (sample only: full release has no Kiro text)
- [x] Manual validation: 2 rounds of 100 (labels by Claude)
- [x] Spot-check: 28 labels re-read against full spec text, 27 agree, 1 corrected (`results/rq3_v2_spotcheck.csv`)
- [ ] Optional: a teammate labels ~20 for inter-rater agreement
- [ ] Paste table and figure into the final report (`results/rq3_v2_raw_vs_stripped.png`)
