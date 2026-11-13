"""Shared paths and file classification for RQ1."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SAMPLE = DATA / "specmine-official" / "data"
OUT = ROOT / "out"
CLONES = OUT / "clones"

# SpecMine's broad census stops here; Kiro commit histories are capped at the same date.
SPECMINE_CUTOFF = "2026-07-11"

# A file counts as SDD spec activity if it matches any of these, regardless of tool.
# Matching every tool at once means a switch from one tool to another is not dropout.
SPEC_PATTERNS = [
    r"(^|/)\.specify/",                 # Spec Kit scaffolding
    r"(^|/)openspec/",                  # OpenSpec changes, archive, living specs
    r"(^|/)\.kiro/specs/",              # Kiro
    r"(^|/)specs?/.*\.md$",             # Spec Kit feature folders and similar
    r"(^|/)(\.moai/specs|\.specweave/|kitty-specs/|\.trae/specs/|\.codex-tasks/"
    r"|conductor/|agent-os/specs/|\.specs/|\.zenflow/tasks/)",  # smaller named tools
]

# SpecMine's spec_tool values that are real SDD workflows. The rest are path buckets
# (adhoc_other, docs_embedded, root_bare) or agent command files that happen to be
# called spec.md (editor and agent command folders, templates): not SDD.
SDD_TOOLS = {
    "openspec": "openspec", "speckit": "speckit", "kiro": "kiro",
    "specs_generic": "generic_specs_dir",
    **{t: "other_named" for t in ("conductor", "moai", "kitty_specs", "specweave",
                                   "agent_os", "dot_specs", "codex", "trae", "zenflow")},
}
SPEC_RE = re.compile("|".join(SPEC_PATTERNS), re.IGNORECASE)

DOC_RE = re.compile(
    r"(\.(md|mdx|txt|rst|adoc)$)|(^|/)(docs?|LICENSE|CHANGELOG)(/|$|\.)"
    r"|(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|poetry\.lock|Cargo\.lock|uv\.lock)$",
    re.IGNORECASE,
)

BOT_RE = re.compile(
    r"\[bot\]|dependabot|renovate|github-actions|greenkeeper|snyk-bot|semantic-release"
    r"|pre-commit-ci|allcontributors|imgbot|mergify|codecov",
    re.IGNORECASE,
)


def is_spec(path: str, extra_prefixes: tuple[str, ...] = ()) -> bool:
    return bool(SPEC_RE.search(path)) or any(path.startswith(p) for p in extra_prefixes)


def is_code(path: str, extra_prefixes: tuple[str, ...] = ()) -> bool:
    """Non-spec, non-doc, non-lockfile: a change that is real development work."""
    return not is_spec(path, extra_prefixes) and not DOC_RE.search(path)


def is_bot(name: str, email: str) -> bool:
    return bool(BOT_RE.search(name or "")) or bool(BOT_RE.search(email or ""))
