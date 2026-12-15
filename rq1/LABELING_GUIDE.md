# RQ1 labelling guide

Rules for the two RQ1 validation sheets. They were written before the labels.
`labelled_by` records who assigned each label. **The current labels were assigned by an AI
assistant (Claude), not by a person.** A human rater can use the same rules: work from a copy
with the `label`, `is_spec_activity` and `notes` columns cleared.

## Sheet 1: `out/precision_full.csv` (90 commits)

Commits our detector counts as spec commits but SpecMine does not list, up to 15 per path
rule. Open the commit and look at the changes to the files in `spec_paths`.

`is_spec_activity`:

- **y**: the commit writes, edits, completes, archives or removes the project's own spec
  content: requirements, design, plan, research, tasks (ticking boxes counts), checklists,
  living specs, change proposals, tool track or status files for a piece of work, or a
  constitution written for this project.
- **n**: anything else. Typical cases: tool scaffolding (unfilled templates, scripts,
  presets, config), general documentation that only sits in a matched folder, specs that are
  a product, fixture or example and not a plan for this repo, and bulk moves or formatting
  that touch spec files only in passing.

## Sheet 2: `out/spotcheck_full_G90.csv` (40 repositories)

Ten repositories per outcome. Look at all commits in the 90 days after
`last_spec_before_gap`, including files our detector does not count.

| `label` | meaning |
|---|---|
| `true_dropout` | no spec work in the gap while feature work or substantial code changes went on |
| `feature_complete` | no spec work in the gap; the other commits are fixes, dependency updates, releases or chores |
| `moved_or_switched` | planning went on in a place or tool the detector misses |
| `bot_or_noise` | the development commits are generated, vendored or automated |
| `true_dormant` | no spec work in the gap and little or no development |
| `still_spec_driving` | spec work went on with no 90-day break |
| `other` | none of these; explain in `notes` |

The outcome is right when the label is `true_dropout` for a dropout, `true_dormant` for a
dormant repo and `still_spec_driving` for a censored one. `feature_complete` is reported
separately: the rule fired as defined (specs stopped, at least five development commits
landed), but the repo had little new work to specify.
