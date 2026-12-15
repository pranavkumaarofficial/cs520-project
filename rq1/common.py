"""Shared paths and file classification for RQ1."""
from __future__ import annotations

import os
import re
import shutil
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SAMPLE = DATA / "specmine-official" / "data"
FULL = DATA / "full"
OUT = ROOT / "out"
CLONES = OUT / "clones"
COMMITS = OUT / "commits"

# SpecMine's broad census stops here; Kiro commit histories are capped at the same date.
SPECMINE_CUTOFF = "2026-07-11"

# Path rules for SDD spec activity, checked in order; the first match names the rule.
# Matching every tool at once means a switch from one tool to another is not dropout.
RULES = [
    ("speckit_dir", r"(^|/)\.specify/"),                      # Spec Kit scaffolding
    ("openspec", r"(^|/)openspec/"),                          # changes, archive, living specs
    ("kiro", r"(^|/)\.kiro/specs/"),
    ("small_tool", r"(^|/)(\.moai/specs|\.specweave/|kitty-specs/|\.trae/specs/|\.codex-tasks/"
                   r"|conductor/|agent-os/specs/|\.specs/|\.zenflow/tasks/)"),
    ("speckit_feature", r"(^|/)specs/\d{3}-[^/]+/.*\.md$"),  # Spec Kit feature folders
    ("generic_md", r"(^|/)specs?/.*\.md$"),                  # any specs/ or spec/ markdown
]
RULE_RES = [(name, re.compile(rx, re.IGNORECASE)) for name, rx in RULES]
# The strict detector keeps only paths that name an SDD tool or its feature-folder layout.
STRICT_RULES = {"speckit_dir", "openspec", "kiro", "small_tool", "speckit_feature"}
DETECTORS = ("broad", "strict")

# Tool scaffolding that sits in matched folders: scripts, templates, config, agent commands.
# Commits that touch nothing else are ignored in one sensitivity run (survival.Commits).
SCAFFOLD_RE = re.compile(
    r"(^|/)\.specify/(scripts|templates|extensions|integrations|workflows|presets|memory/rulesets)(/|\.|$)"
    r"|(^|/)\.specify/[^/]+\.(json|ya?ml|sha256|lock)$|(^|/)\.specify/\.[^/]+$"
    r"|(^|/)(commands|prompts|skills|agents|rules)/([^/]+/)*openspec/",
    re.IGNORECASE,
)

# SpecMine's spec_tool values that are real SDD workflows. The rest are path buckets
# (adhoc_other, docs_embedded, root_bare) or agent command files that happen to be
# called spec.md (editor and agent command folders, templates): not SDD.
SDD_TOOLS = {
    "openspec": "openspec", "speckit": "speckit", "kiro": "kiro",
    "specs_generic": "generic_specs_dir",
    **{t: "other_named" for t in ("conductor", "moai", "kitty_specs", "specweave",
                                   "agent_os", "dot_specs", "codex", "trae", "zenflow")},
}

# Directories that hold a SpecMine spec file are extra spec locations (broad detector,
# markdown only), except folders where a spec.md is a fixture, template, agent command
# or a general docs folder.
NOISE_DIR_RE = re.compile(
    r"(^|/)(tests?|testdata|fixtures?|examples?|demos?|benchmarks?|templates?|scaffolds?"
    r"|\.claude|\.codex|\.cursor|\.opencode|\.agents?|\.github|commands|skills\w*)(/|$)"
    r"|^(docs?|\.project)/$",
    re.IGNORECASE,
)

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


def clean_spec_dirs(dirs) -> tuple[str, ...]:
    """SpecMine spec directories that are safe to treat as spec locations."""
    return tuple(sorted(d for d in dirs if d and not NOISE_DIR_RE.search(d)))


def spec_rule(path: str, extra_dirs: tuple[str, ...] = ()) -> str | None:
    """Name of the first rule a path matches, or None if it is not a spec path."""
    for name, rx in RULE_RES:
        if rx.search(path):
            return name
    if path.lower().endswith(".md") and any(path.startswith(d) for d in extra_dirs):
        return "extra_dir"
    return None


def is_spec(path: str, extra_dirs: tuple[str, ...] = (), detector: str = "broad") -> bool:
    rule = spec_rule(path, extra_dirs)
    return rule is not None and (detector == "broad" or rule in STRICT_RULES)


def is_code(path: str, extra_dirs: tuple[str, ...] = ()) -> bool:
    """Non-spec, non-doc, non-lockfile: a change that is real development work.

    Every spec path under either detector is markdown or lives in a tool folder that the
    broad rules match, so 'code' does not depend on the detector."""
    return spec_rule(path, extra_dirs) is None and not DOC_RE.search(path)


def is_bot(name: str, email: str) -> bool:
    return bool(BOT_RE.search(name or "")) or bool(BOT_RE.search(email or ""))


def with_detector(c, detector: str):
    """Point n_spec / n_spec_deleted at the chosen detector's columns."""
    if detector == "broad":
        return c
    return c.assign(n_spec=c[f"n_spec_{detector}"], n_spec_deleted=c[f"n_spec_deleted_{detector}"])


def rmtree(path) -> None:
    """shutil.rmtree that also removes read-only files (git packs on Windows)."""
    def force(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    if Path(path).exists():
        shutil.rmtree(path, onerror=force)
