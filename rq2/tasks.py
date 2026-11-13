"""Parse OpenSpec tasks.md files into task items and tag what a task does to a file.

A task item is one checkbox list entry plus its continuation lines (wrapped text and
non-checkbox sub-bullets). Nested checkboxes are items of their own.

The action tag says what the task asks for the named file:
  create  the file is the direct object of a create verb ("Create `a/b.ts`"), or is
          marked new ("`a/b.ts` (new)")
  delete  the file is the direct object of a delete verb ("Remove `a/b.ts`")
  move    the file is renamed or moved (source or target of the move)
  update  the file is edited, or is the place where something is added/removed
          ("Add X to `a/b.ts`", "Remove X from `a/b.ts`", "Update `a/b.ts`")
  mention the task names the file without a recognisable action
"""
from __future__ import annotations

import re
from dataclasses import dataclass

CHECKBOX = re.compile(r"^(?P<ind>\s*)(?:[-*+]|\d+[.)])\s+\[(?P<mark>[ xX])\]\s?(?P<text>.*)$")
BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s")
FENCE = re.compile(r"^\s*(```|~~~)")


@dataclass
class Item:
    idx: int          # 0-based order in the file
    line: int         # 1-based line of the checkbox
    checked: bool
    struck: bool      # whole item struck through (~~...~~): withdrawn task
    text: str         # checkbox text plus continuation lines, joined by spaces


def parse_items(content: str) -> list[Item]:
    items: list[Item] = []
    cur: dict | None = None
    in_fence = False

    def close():
        nonlocal cur
        if cur is not None:
            text = " ".join(cur["parts"]).strip()
            struck = bool(re.fullmatch(r"(?:\d+(?:\.\d+)*\.?\s*)?~~.+~~\W*", text))
            items.append(Item(len(items), cur["line"], cur["checked"], struck, text))
            cur = None

    for n, raw in enumerate((content or "").splitlines(), 1):
        line = raw.rstrip()
        if FENCE.match(line):
            in_fence = not in_fence
            if cur is not None:
                cur["parts"].append(line.strip())
            continue
        if not in_fence:
            m = CHECKBOX.match(line)
            if m:
                close()
                cur = {"line": n, "checked": m["mark"] != " ", "ind": len(m["ind"].expandtabs(4)),
                       "parts": [m["text"].strip()]}
                continue
            if HEADING.match(line):
                close()
                continue
        if cur is None:
            continue
        if not line.strip():
            cur["blank"] = True
            continue
        ind = len(line) - len(line.lstrip())
        # continuation: indented deeper than the checkbox, or wrapped text right after it
        if ind > cur["ind"] or (not cur.get("blank") and not BULLET.match(line)):
            cur["parts"].append(line.strip())
            cur["blank"] = False
        else:
            close()
    close()
    return items


# ---------------------------------------------------------------- action tagging

CREATE_V = r"create|creates|created|creating|add|adds|added|adding|scaffold|scaffolded|introduce|introduced" \
           r"|write|wrote|written|generate|generated|new|implement|implemented|bootstrap|stub|stubbed"
DELETE_V = r"delete|deletes|deleted|deleting|remove|removes|removed|removing|drop|dropped|rm" \
           r"|eliminate|eliminated|retire|retired|purge|purged"
MOVE_V = r"rename|renamed|renaming|move|moved|moving|relocate|relocated|git\s+mv|mv"
UPDATE_V = r"update|updates|updated|updating|modify|modified|modifying|edit|edited|change|changed" \
           r"|extend|extended|refactor|refactored|fix|fixed|adjust|adjusted|patch|patched|rewrite" \
           r"|rewrote|rewritten|replace|replaced|wire|wired|register|registered|export|exported" \
           r"|migrate|migrated|convert|converted|tweak|tweaked|amend|amended|enhance|enhanced" \
           r"|harden|hardened|integrate|integrated|hook|hooked|mount|mounted|import|imported" \
           r"|expose|exposed|switch|switched|port|ported|split|wrap|wrapped|inject|injected|bump|bumped"
VERB = re.compile(rf"\b(?:(?P<create>{CREATE_V})|(?P<delete>{DELETE_V})|(?P<move>{MOVE_V})"
                  rf"|(?P<update>{UPDATE_V}))\b", re.IGNORECASE)
# words allowed between a verb and its direct-object file
FILLER = {"the", "a", "an", "new", "file", "files", "module", "modules", "test", "tests", "unit", "spec",
          "script", "component", "page", "class", "empty", "stub", "dedicated", "separate", "single",
          "old", "obsolete", "unused", "legacy", "deprecated", "dead", "existing", "entire", "whole",
          "source", "config", "configuration", "migration", "helper", "service", "hook", "route",
          "at", "as", "called", "named", "and", "or", "also", "then", "it", "fully", "now"}
LOCATIVE = {"in", "into", "to", "from", "within", "inside", "on", "of", "for", "under", "across",
            "via", "through", "with", "by", "onto", "alongside", "beside", "next", "near"}
CLAUSE_SPLIT = re.compile(r"[;:,()\[\]—–，；：。、（）]|\s-\s|\.\s|\bthen\b|\band\b(?=\s+(?:" + "|".join(
    ("create", "add", "update", "remove", "delete", "move", "rename", "modify", "wire", "extend",
     "replace", "register", "write", "implement")) + r")\b)", re.IGNORECASE)
# annotations after the path: "`a/b.ts` (new)", "`a/b.ts` - deleted", "`a/b.ts` (modify)"
NEW_MARK = re.compile(r"^\s*(?:\(\s*(?:new|created?|新規|新增|新建)(?:\W[^)]*)?\)|[:—–-]\s*new(?:\s+file)?\b)",
                      re.IGNORECASE)
DEL_MARK = re.compile(r"^\s*(?:\(\s*(?:deleted?|removed?)\s*\)|[:—–-]\s*(?:deleted|removed)\s*(?:$|[.;,)]))",
                      re.IGNORECASE)
MOD_MARK = re.compile(r"^\s*\(\s*(?:modif(?:y|ied)|extend(?:ed)?|update[ds]?|edit(?:ed)?|changed?)\b", re.IGNORECASE)
# after "Remove/Add `f`": the file is the place, not the object ("Remove `f` import", "移除 `f` 中 X")
CONTAINER_POST = re.compile(r"^\s*(?:中|里|裡|内|內|の|的|(?:import|imports|usage|usages|reference|references|"
                            r"entry|entries|export|exports|call|calls|section|line|lines|dependency|block|code|"
                            r"logic|fixture|fixtures|from|in|inside|within)\b)", re.IGNORECASE)
# Chinese / Japanese verbs (no word boundaries in CJK text)
CJK_VERB = re.compile(r"(?P<create>新增|新建|创建|創建|建立|作成|新規作成)|(?P<delete>删除|刪除|移除|削除)"
                      r"|(?P<move>重命名|移动|移動|リネーム)|(?P<update>更新|修改|修正|调整|調整|改修|変更|扩展|擴充|改为|改為)")
JA_POST = re.compile(r"^\s*を\s*(?:(?P<create>新規作成|作成|新設)|(?P<delete>削除)|(?P<update>更新|修正|変更|改修))")
CJK_LOC = ("在", "于", "於")
WORD = re.compile(r"[A-Za-z]+")
PATHISH = re.compile(r"\S*[/.]\S*")


def _clause(pre: str) -> str:
    """Text from the last clause break before the path. Lists of paths ("Update `a`, `b`")
    do not count as a clause of their own, so the verb before the list still applies."""
    cuts = [0] + [m.end() for m in CLAUSE_SPLIT.finditer(pre)]
    for c in reversed(cuts):
        seg = pre[c:]
        rest = [w for w in WORD.findall(PATHISH.sub(" ", seg)) if w.lower() not in ("and", "or", "x")]
        if rest or re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", PATHISH.sub(" ", seg)) or c == 0:
            return seg
    return pre


def find_path(text: str, path: str) -> int:
    """Position of `path` in text as a whole token (not part of a longer path), or -1."""
    m = re.search(rf"(?<![\w./\\-]){re.escape(path)}(?![\w/\\-]|\.\w)", text)
    return m.start() if m else -1


def tag_action(text: str, pos: int, path: str) -> str:
    plain = text.replace("`", " ").replace("*", " ")
    # backticks and asterisks map to spaces one-for-one, so positions are preserved
    post = plain[pos + len(path):]
    if NEW_MARK.match(post):
        return "create"
    if DEL_MARK.match(post):
        return "delete"
    if MOD_MARK.match(post):
        return "update"
    m = JA_POST.match(post)
    if m:
        return next(k for k in ("create", "delete", "update") if m[k])
    clause = _clause(plain[:pos])
    verbs = list(VERB.finditer(clause))
    cjk = list(CJK_VERB.finditer(clause))
    if cjk and (not verbs or cjk[-1].end() > verbs[-1].end()):
        kind = next(k for k in ("create", "delete", "move", "update") if cjk[-1][k])
        tail = clause[cjk[-1].end():]
        if kind in ("create", "delete") and (re.search(r"[A-Za-z\u4e00-\u9fff]", PATHISH.sub(" ", tail))
                                             or CONTAINER_POST.match(post)):
            return "update"                           # verb acts on something else in the file
        return kind
    if not verbs:
        # "`a/b.ts` - deleted", "`a/b.ts`: new file", "a/b.ts — removed"
        if re.match(r"^\W{0,4}(?:file\s+)?(?:is\s+|was\s+)?(?:deleted|removed)\b", post, re.IGNORECASE):
            return "delete"
        if re.match(r"^\W{0,4}(?:new\s+file|created)\b", post, re.IGNORECASE):
            return "create"
        words = [w.lower() for w in WORD.findall(clause)]
        if (words and words[-1] in LOCATIVE) or clause.rstrip().endswith(CJK_LOC):
            return "update"                           # "In `a/b.ts`, add a guard"
        return "mention"
    v = verbs[-1]
    kind = next(k for k in ("create", "delete", "move", "update") if v[k])
    gap = [w.lower() for w in WORD.findall(PATHISH.sub(" ", clause[v.end():]))]
    if kind == "move":
        return "move"
    if any(w in LOCATIVE for w in gap):
        # "Add X to `f`", "Remove X from `f`", "Create Y in `f`": the file is the container
        if kind == "create" and gap[-1:] in (["at"], ["as"]):
            return "create"
        return "update"
    if all(w in FILLER for w in gap) and len(gap) <= 5:
        if kind in ("create", "delete") and CONTAINER_POST.match(post):
            return "update"
        return kind                                   # direct object
    # verb acts on something else named before the file ("Add foo bar `f`")
    return "update" if kind in ("create", "delete", "update") else "mention"


# ---------------------------------------------------------------- path filter

PLACEHOLDER = re.compile(r"(^|/)(path/to|your[-_]|example[-_/.]|foo|bar|baz|xxx|my[-_]?file)|[<>{}*?$%\[\]|]",
                         re.IGNORECASE)
UNTRACKED = re.compile(r"(^|/)(node_modules|dist|build|out|target|\.next|coverage|__pycache__|\.venv|venv)/")


def path_kind(path: str) -> str:
    """Why a code_path is kept or dropped for RQ2."""
    if "/" not in path:
        return "bare_filename"            # resolved by basename search: too ambiguous
    if "\\" in path or ":" in path or " " in path or path.startswith(("~", "http", "//")):
        return "not_repo_path"
    if PLACEHOLDER.search(path):
        return "placeholder_or_glob"
    if UNTRACKED.search(path):
        return "build_output"
    if not re.search(r"/[^/]*[A-Za-z_][^/]*\.[A-Za-z][A-Za-z0-9]{0,9}$", path):
        return "not_repo_path"
    return "path"
