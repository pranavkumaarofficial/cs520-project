# RQ2 labelling guide (second rater)

About 45 minutes for 20 cases. You need a browser and a spreadsheet program. No setup, Python
or RQ2 background is needed.

## What RQ2 is about, in one paragraph

OpenSpec projects keep a `tasks.md` checklist for each change, for example
`- [x] 2.1 Create src/auth/login.ts`. When a change is finished, it is archived. Our script
flagged tasks that are **ticked `[x]`** but whose named file **was not in the repo when the
change was finished**. That looks like a false tick. Many flags are false alarms, though:
the file came later, or it was renamed, or it isn't a real file. Your job is to decide,
for 20 flagged cases, which ones are real. We use your labels to check the labels already
in the dataset.

**Do not look at `out/rq2_validation_full.csv` or `rq2/labels_full.py` before you finish.**
They hold the first rater's answers, and your labels must be independent.

## The sheet

Open `out/rq2_rerate_full.csv` in Excel or Google Sheets. Each row is one case:

| column | what it is |
|---|---|
| `code_path` | the file the task names |
| `task_text` | the ticked task (may be in Chinese or Japanese; use a translator if needed) |
| `anchor_date` | when the change was finished. "The anchor" below means this moment. |
| `link_task_list` | the `tasks.md` as it was at the anchor |
| `link_repo_at_anchor` | the whole repo as it was at the anchor |
| `link_file_at_anchor` | the file at the anchor (will show 404: that is why it was flagged) |
| `link_file_history` | every commit that touched this path |
| `link_file_today` | the file in the repo today |

Fill in three columns: `label`, `notes` (one short sentence), `rater` (your name).

## Steps for each case

Work through the questions in order and stop at the first "yes".

1. **Can you open the repo at all?** If `link_repo_at_anchor` shows "page not found" or the
   repo is private/deleted → `other`, note "repo unavailable".

2. **Is `code_path` a real file of this repo?** Read `task_text`. If the path is
   - inside `repos/` or another project the task says is separate,
   - an import name such as `./flow-reducer.js`,
   - a header from an external library or engine, or
   - a pattern that does not look like one file,

   → `not_a_file`.

3. **Is it a generated or ignored file?** The task says it is generated or build output, or
   it is listed in `.gitignore` → `untracked`.

4. **Does the task really ask for this file to exist?** Read `task_text` carefully. Answer
   `other` if the file is only
   - one option among several ("`a.py` (or `b.py`)", "if needed"),
   - a source to copy or port *from* ("reproducing `lib/x.js`", "mirror `x`"),
   - a file the task says to **delete**, rename away from, or replace, or
   - named in passing (inside a test assertion, a list of "whatever exists").

   Write which one in `notes`.

5. **Was the file created after the anchor?** Open `link_file_history`. If the oldest commit
   (at the bottom, on the last page) is dated **after** `anchor_date` → `created_later`.
   Also use this label if `link_file_today` works and the history shows the file arrived after
   the anchor under another folder.

6. **Did the file exist before the anchor, then disappear?** If `link_file_history` shows the
   file was added **before** `anchor_date` and then deleted (the last commit removes it),
   the work was done and then removed → `other`, note "existed, removed before anchor".

7. **Was it created under a different name or folder?** Open `link_repo_at_anchor`, press
   `t` (GitHub's file finder) and type the file name without its folder. Also read the task
   text: notes like "created `X.swift` instead" count. If the work is there under another
   path or name → `moved`, and write the real path in `notes`.

8. **None of the above.** The file is not at the anchor, was never created under any path,
   and the task clearly asked for it → `confirmed`. This is a real false tick.

If you are unsure, pick the closest label and write why in `notes`. Don't leave it blank.

## Examples (not in your 20)

| case | task | what the links show | label |
|---|---|---|---|
| V003 | "Create `apps/mobile/src/components/home/continue-cooking-section.tsx`" | history is empty, no file of that name anywhere | `confirmed` |
| V014 | "Create `lib/services/link_routing_service.dart`" (anchor 05-03) | history: first commit 05-06 | `created_later` |
| V044 | "创建 `Views/Settings/ToolEditorView.swift` — 已创建 WebLinkEditorSheet.swift" ("created WebLinkEditorSheet.swift") | `LaunchX/Views/ToolsSettings/WebLinkEditorSheet.swift` exists | `moved` |
| V007 | "更新 `repos/dapr-docs-copilot/scripts/...tsx`" | `repos/` holds separate projects | `not_a_file` |
| V004 | "Add tests in `tests/test_kmz.py` (or `tests/test_geospatial_formats.py`)" | the flagged path is the alternative | `other` |
| V002 | "Add `multiselect` ... in `.pi/extensions/ask-user.ts`" | added 03-28, deleted 03-30 (anchor day) | `other` |

## When you're done

Save as CSV (same file name), then either send the file to Prajwal or run:

```bash
python -m rq2.validate --name full --agreement
```

This compares your labels with the first rater's and writes
`out/rq2_rerate_summary_full.json`. It reports percent agreement and Cohen's kappa, for all
six labels and for "confirmed vs not" (the one that matters for precision). It also lists
every disagreement, so the two raters can discuss them.
