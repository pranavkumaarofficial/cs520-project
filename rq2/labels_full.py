"""Labels for the 100 "checked but missing" validation cases (out/rq2_validation_full.csv).

Labelled by the AI assistant (Kiro) on 2026-11-13 from git evidence gathered by
rq2.evidence (tree at the anchor commit, first-add and delete history of each path,
tree at HEAD) plus the task text. Not yet reviewed by a person: see README, Validation.

Every case is missing at the anchor commit, both at the exact path and under any
directory with the same file name (ev_anchor_tree = absent), unless noted.
Run: python -m rq2.labels_full  (writes the label/notes columns, keeps evidence columns)
"""
from __future__ import annotations

import pandas as pd

from .common import OUT

C = "confirmed"
NEVER = "file never existed in any branch; no same-name file at anchor"
L = {
    "V001": ("other", "task allows delete ('Delete or gut'); file was deleted in the archive commit: check is honest, tag error"),
    "V002": ("other", "file existed (added 03-28) and was removed on the anchor day: work was done, file later removed"),
    "V003": (C, NEVER),
    "V004": ("other", "alternative path ('tests/test_kmz.py (or ...)'): the other option was meant"),
    "V005": (C, NEVER),
    "V006": ("other", "file existed (added 04-10) and was removed 05-12, before the anchor"),
    "V007": ("not_a_file", "path under repos/: a separate nested repository"),
    "V008": (C, NEVER),
    "V009": (C, NEVER + " (tagged update, is a create)"),
    "V010": ("not_a_file", "relative import specifier './flow-reducer.js', not a repo path"),
    "V011": ("other", "repository could not be cloned (deleted or private)"),
    "V012": (C, NEVER),
    "V013": ("other", "file added and removed on 03-08, before the anchor"),
    "V014": ("created_later", "active change; file first added 05-06, after the anchor (05-03)"),
    "V015": ("other", "file exists only on a non-default branch (added 04-19), never on the anchor branch"),
    "V016": ("created_later", "active change; file added on another branch the same day, merged after the anchor"),
    "V017": ("other", "alternative path ('internal_test.go (or helpers_test.go)')"),
    "V018": ("other", "legacy source file to port from ('reproducing lib/...js'), not a target"),
    "V019": ("created_later", "created 03-21 (after anchor 03-16) under the renamed modules/web/set_project_web/"),
    "V020": ("other", "file existed (added 2025-12-19) and was removed 01-20, before the anchor"),
    "V021": (C, NEVER),
    "V022": ("not_a_file", "parsing artifact from a glob of .txt scenarios ('Beghein14OceanicCooling*')"),
    "V023": ("created_later", "test created under memos_flutter_app/ on the anchor day, after the anchor commit"),
    "V024": ("other", "source file to port from ('port ... from SelfHealing/utils.py'), not a target"),
    "V025": ("created_later", "active change; file first added 02-19, after the anchor (02-17)"),
    "V026": (C, NEVER),
    "V027": ("created_later", "change archived 03-03, file first added 03-28: box checked before the code existed"),
    "V028": (C, NEVER),
    "V029": ("other", "file existed (added 2025-08) and was deleted in the archive commit"),
    "V030": (C, NEVER),
    "V031": ("created_later", "active change; file first added 01-18, after the anchor (01-17)"),
    "V032": (C, NEVER),
    "V033": ("untracked", "generated file ('generated Views.cs'), never committed"),
    "V034": ("created_later", "active change; file first added 05-28, after the anchor (05-25)"),
    "V035": (C, NEVER),
    "V036": (C, NEVER),
    "V037": ("not_a_file", "engine header include (Misc/AutomationTest.h from Unreal), not in this repo"),
    "V038": (C, NEVER),
    "V039": (C, NEVER),
    "V040": (C, NEVER),
    "V041": ("not_a_file", "path under repos/: a separate nested repository"),
    "V042": ("created_later", "active change; file added after the anchor"),
    "V043": ("created_later", "active change; file added after the anchor"),
    "V044": ("moved", "task note says WebLinkEditorSheet.swift was created instead (LaunchX/Views/ToolsSettings/)"),
    "V045": ("created_later", "active change; file first added 05-04, after the anchor (05-03)"),
    "V046": ("other", "file existed (added 03-07) and was removed 03-14, before the anchor"),
    "V047": (C, NEVER + " (Dump/ relative path; no AngelscriptStateDump.cpp anywhere)"),
    "V048": (C, NEVER),
    "V049": ("other", "legacy source file to port from ('reproducing lib/...js'), not a target"),
    "V050": (C, NEVER),
    "V051": ("other", "task deletes the file and it is deleted: check is honest, tag error (missed 'delete the unwired ...')"),
    "V052": (C, NEVER),
    "V053": ("created_later", "active change; file first added 02-19, after the anchor (02-17)"),
    "V054": ("other", "file existed (added 03-18) and was deleted in the archive commit"),
    "V055": ("other", "file existed (added 03-01) and was removed 03-03, before the anchor"),
    "V056": ("other", "conditional path ('add paths.go only if ...')"),
    "V057": ("other", "repository could not be cloned (deleted or private)"),
    "V058": ("other", "legacy source file to port from, not a target"),
    "V059": ("other", "anchor commit no longer in the repository (history rewritten)"),
    "V060": (C, NEVER),
    "V061": ("other", "file named as a structure to mirror, not a target"),
    "V062": ("created_later", "active change; file first added 01-18, after the anchor (01-17)"),
    "V063": ("not_a_file", "path under repos/: a separate nested repository"),
    "V064": ("moved", "task note says ToolItemComponents.swift was created instead (LaunchX/Views/ToolsSettings/)"),
    "V065": (C, NEVER),
    "V066": ("other", "alternative paths ('src/logs.rs / src/l...')"),
    "V067": ("other", "file exists only on a non-default branch (added 04-19)"),
    "V068": (C, NEVER + "; the task itself says 'deferred' yet is checked"),
    "V069": ("other", "rename task: target rpc_provider.go was added on the anchor day, old name never committed"),
    "V070": ("other", "alternative paths ('or add an equivalent src/logs.rs / src/log_viewer.rs')"),
    "V071": ("other", "task rewrites path descriptions in text (rename of a mentioned path), not a code file to create"),
    "V072": (C, NEVER),
    "V073": (C, NEVER),
    "V074": ("created_later", "active change; file on another branch at anchor time, merged later"),
    "V075": (C, NEVER),
    "V076": ("other", "alternative path ('or a single test_rdf_formats.py')"),
    "V077": (C, NEVER),
    "V078": ("other", "old file name being replaced in a Doxyfile entry, not a target"),
    "V079": (C, NEVER),
    "V080": ("other", "source file to copy from; it was removed in the archive commit (moved as the task says)"),
    "V081": (C, NEVER),
    "V082": ("created_later", "active change; file first added 04-27, after the anchor (04-24)"),
    "V083": ("other", "list of candidate files ('whatever SSE handler registry exists (...)')"),
    "V084": ("other", "repository could not be cloned (deleted or private)"),
    "V085": ("other", "file existed (added 05-03) and was deleted in the archive commit"),
    "V086": ("created_later", "active change; file first added 05-28, after the anchor (05-25)"),
    "V087": ("other", "anchor commit no longer in the repository (history rewritten)"),
    "V088": ("created_later", "active change; file on another branch at anchor time, merged later"),
    "V089": ("moved", "task note says the implementation went into src/cli/commands/index.ts instead"),
    "V090": (C, NEVER),
    "V091": (C, NEVER),
    "V092": ("not_a_file", "path in user projects described by a docs/skill file, not this repo"),
    "V093": (C, NEVER),
    "V094": ("untracked", "task removes the path from .gitignore; build output, not committed"),
    "V095": (C, NEVER),
    "V096": ("created_later", "file first added the same day, after the archive commit"),
    "V097": (C, NEVER),
    "V098": ("other", "file existed (added 03-06) and was deleted in the archive commit"),
    "V099": ("other", "file named inside a test assertion being deleted, not a target"),
    "V100": ("other", "file existed (added 2025-12-29) and was removed 01-22, before the anchor"),
}


# Action-tag check (out/rq2_actioncheck_full.csv): wrong tags and the right one; all others correct.
WRONG_TAG = {
    "A016": "mention",   # "Remove `PBRMaterial.cpp` from CMakeLists.txt": the edit is in CMakeLists
    "A026": "mention",   # script is the subject of new tests, not edited
    "A039": "update",    # "In `x.ts` deleted the local isProcessAlive": edits the file
    "A042": "mention",   # list of uncommitted files in a status note
    "A046": "update",    # "`X.tsx` - extract strings"
    "A047": "update",    # "`x.test.ts` - 2 tests"
    "A050": "update",    # "Change ... in (`plan.go`) and/or (`planview.go`)"
    "A051": "update",    # "Regenerate `docs/demo.html`"
    "A053": "create",    # "E2E tests (`tests/e2e/...py`)"
    "A056": "update",    # "Refactor FontFeaturesButton. File: `...cs`"
}


def main() -> None:
    a_path = OUT / "rq2_actioncheck_full.csv"
    a = pd.read_csv(a_path, dtype=str, keep_default_na=False)
    a["tag_ok"] = a.case_id.map(lambda c: "n" if c in WRONG_TAG else "y")
    a["correct_action"] = a.case_id.map(lambda c: WRONG_TAG.get(c, ""))
    a["labelled_by"] = "kiro (AI), not human-reviewed"
    a.to_csv(a_path, index=False)

    path = OUT / "rq2_validation_full.csv"
    v = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = set(v.case_id) - set(L)
    assert not missing, missing
    v["label"] = v.case_id.map(lambda c: L[c][0])
    v["notes"] = v.case_id.map(lambda c: L[c][1])
    v["labelled_by"] = "kiro (AI), not human-reviewed"
    v.to_csv(path, index=False)
    print(v.label.value_counts().to_string())


if __name__ == "__main__":
    main()
