"""Build the RQ2 task-reference table from SpecMine's OpenSpec layer.

SpecMine's openspec_code_refs has one row per (tasks.md, code path) with a checked
flag and whether the path existed in the git tree at the anchoring commit (the last
commit of the change's spec files; for archived changes, the archive commit). It does
not keep the task text, so we re-parse every tasks.md into checkbox items, find the
item(s) that name each path, and tag what each task does to the file.

Outputs (out/, regenerate with this script):
  rq2_items_<name>.parquet   one row per checkbox item of every kept tasks.md
  rq2_refs_<name>.parquet    one row per (code ref, task item naming it); refs that no
                             item names keep one row with item_idx = -1
  rq2_build_<name>.json      row counts per exclusion reason

Usage: python -m rq2.build --name sample|full [--data DIR]
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict

import duckdb
import pandas as pd

from .common import OUT, data_dir, location
from .tasks import find_path, parse_items, path_kind, tag_action


def repo_meta(con, p) -> pd.DataFrame:
    """Repository filters from the broad census (every OpenSpec repo has spec.md files there)."""
    return con.sql(f"""
        SELECT repo_name, max(repo_stars) AS stars, bool_or(repo_fork = 1) AS fork,
               bool_or(repo_archived = 1) AS archived_repo, bool_or(repo_is_template = 1) AS template,
               bool_or(spec_tool = 'caffeine') AS app_generator
        FROM {p('spec_files')} GROUP BY repo_name
    """).df()


def build(d, name: str) -> dict:
    con = duckdb.connect()
    p = lambda t: f"'{(d / f'{t}.parquet').as_posix()}'"
    meta = repo_meta(con, p).set_index("repo_name")

    refs = con.sql(f"""
        SELECT id AS ref_id, repo_name, artifact_path, code_path, task_done, anchor_sha,
               exists_at_anchor, resolved_path FROM {p('openspec_code_refs')}
    """).df()
    by_art = defaultdict(list)
    for r in refs.itertuples(index=False):
        by_art[(r.repo_name, r.artifact_path)].append(r)

    # Same tasks.md content in several repos = copied project; keep the most-starred copy.
    # Same content twice in one repo (change kept in changes/ and changes/archive/) = keep archived.
    arts = con.sql(f"""
        SELECT repo_name, file_path, content_sha, n_tasks, n_tasks_done FROM {p('openspec_artifact_files')}
        WHERE kind = 'tasks.md'
    """).df()
    arts["stars"] = arts.repo_name.map(meta.stars).fillna(0)
    arts["loc"] = arts.file_path.map(location)
    has = arts.content_sha.notna()
    arts["dup"] = False
    ranked = arts[has].sort_values(["content_sha", "stars", "repo_name"], ascending=[True, False, True])
    first_repo = ranked.groupby("content_sha").repo_name.first()
    arts.loc[has, "dup"] = arts.loc[has, "repo_name"].values != arts.loc[has, "content_sha"].map(first_repo).values
    ranked = arts[has & ~arts.dup].assign(arch=lambda x: x["loc"] != "archived") \
        .sort_values(["repo_name", "content_sha", "arch", "file_path"])
    keep_path = set(ranked.drop_duplicates(["repo_name", "content_sha"]).file_path + "\0" +
                    ranked.drop_duplicates(["repo_name", "content_sha"]).repo_name)
    arts.loc[has & ~arts.dup, "dup"] = ~(arts.loc[has & ~arts.dup, "file_path"] + "\0" +
                                         arts.loc[has & ~arts.dup, "repo_name"]).isin(keep_path)
    dup = set(zip(arts.repo_name[arts.dup], arts.file_path[arts.dup]))

    items_rows, ref_rows = [], []
    seen_art = set()
    reader = con.execute(f"""
        SELECT repo_name, file_path, content FROM {p('openspec_artifact_files')}
        WHERE kind = 'tasks.md' AND content IS NOT NULL
    """).fetch_record_batch(5000)
    for batch in reader:
        for repo, path, content in zip(*(batch.column(i).to_pylist() for i in range(3))):
            key = (repo, path)
            if key in dup or key in seen_art:
                continue
            seen_art.add(key)
            items = parse_items(content)
            loc = location(path)
            for it in items:   # text kept for open items only (to describe what stays open)
                items_rows.append((repo, path, loc, it.idx, it.line, it.checked, it.struck,
                                   None if it.checked else it.text[:300]))
            for r in by_art.get(key, ()):
                kind = path_kind(r.code_path)
                hits = [(it, find_path(it.text, r.code_path)) for it in items] if kind == "path" else []
                hits = [(it, pos) for it, pos in hits if pos >= 0]
                base = (r.ref_id, repo, path, loc, r.code_path, kind, r.task_done, r.anchor_sha,
                        r.exists_at_anchor, r.resolved_path, len(hits))
                if not hits:
                    ref_rows.append(base + (-1, None, None, None, None))
                for it, pos in hits:
                    ref_rows.append(base + (it.idx, it.checked, it.struck,
                                            tag_action(it.text, pos, r.code_path), it.text[:400]))

    items = pd.DataFrame(items_rows, columns=["repo_name", "artifact_path", "loc", "item_idx", "line",
                                              "checked", "struck", "open_text"])
    out = pd.DataFrame(ref_rows, columns=[
        "ref_id", "repo_name", "artifact_path", "loc", "code_path", "path_kind", "task_done_specmine",
        "anchor_sha", "exists_at_anchor", "resolved_path", "n_items_naming", "item_idx", "checked",
        "struck", "action", "task_text"])
    for df in (items, out):
        for c, col in [("stars", "stars"), ("template", "template"), ("fork", "fork"),
                       ("archived_repo", "archived_repo"), ("app_generator", "app_generator")]:
            df[c] = df.repo_name.map(meta[col])

    # artifact-level counts from SpecMine, for checking our parser
    agree = items[~items.struck].groupby(["repo_name", "artifact_path"]).agg(
        n_items=("checked", "size"), n_done=("checked", "sum")).reset_index()
    agree = agree.merge(arts[["repo_name", "file_path", "n_tasks", "n_tasks_done"]],
                        left_on=["repo_name", "artifact_path"], right_on=["repo_name", "file_path"])

    items.to_parquet(OUT / f"rq2_items_{name}.parquet", index=False)
    out.to_parquet(OUT / f"rq2_refs_{name}.parquet", index=False)

    refs_dup = refs.set_index(["repo_name", "artifact_path"]).index.isin(list(dup))
    refs_parsed = refs.set_index(["repo_name", "artifact_path"]).index.isin(list(seen_art))
    one = out.drop_duplicates("ref_id")
    single = out[(out.n_items_naming == 1) & out.checked.notna()]
    stats = {
        "refs_total": len(refs),
        "refs_dropped_duplicate_copy": int(refs_dup.sum()),
        "refs_without_tasks_content": int((~refs_dup & ~refs_parsed).sum()),
        "refs_parsed": int(refs_parsed.sum()),
        "refs_by_path_kind": one.path_kind.value_counts().to_dict(),
        "path_refs_not_in_checkbox_item": int(((one.path_kind == "path") & (one.n_items_naming == 0)).sum()),
        "path_refs_in_checkbox_item": int(((one.path_kind == "path") & (one.n_items_naming > 0)).sum()),
        "ref_item_rows": int((out.item_idx >= 0).sum()),
        "tasks_md_total": len(arts),
        "tasks_md_duplicate_copies": int(arts.dup.sum()),
        "tasks_md_parsed": len(seen_art),
        "items": len(items),
        "parser_check": {
            "artifacts_compared": len(agree),
            "same_n_tasks": round(float((agree.n_items == agree.n_tasks).mean()), 4),
            "same_n_done": round(float((agree.n_done == agree.n_tasks_done).mean()), 4),
            "checked_agrees_with_specmine_task_done (refs named by one item)":
                round(float((single.checked.astype(int) == single.task_done_specmine).mean()), 4),
            "refs_named_by_one_item": len(single),
        },
    }
    (OUT / f"rq2_build_{name}.json").write_text(json.dumps(stats, indent=2))
    return stats


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="sample")
    ap.add_argument("--data", default=None)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    print(json.dumps(build(data_dir(a.name, a.data), a.name), indent=2))


if __name__ == "__main__":
    main()
