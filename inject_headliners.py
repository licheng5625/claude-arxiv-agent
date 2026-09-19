#!/usr/bin/env python3
"""
Inject HF headliner comics into the published site index (non-destructively)
and record them in the persistent paper DB (history).

Claude A (prompts/hf_headline_comic.md) writes full comic entries to
HEADLINER_COMICS (one per surviving headliner, `date` = its HF-featured day).
This script:
  1. Sets rank = 0 on each so it leads that day's list ("headline"), without
     touching the day's existing comics.  NOTE: build_site.merge_papers replaces
     a whole date and would wipe the day's other entries — that's why injection
     is done here, additively, and NOT via build_site.
  2. Merges into site/papers/index.json by arxiv_id (add or replace).
  3. Appends the paper to papers_history.json so future weekly diffs stop
     re-flagging it as missing (this is the "add to that day's DB / raw" step;
     papers_raw.json itself is transient and regenerated daily, so history is
     the durable home).
"""

import json
import os
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SITE_INDEX = DATA_DIR.parent / "site" / "papers" / "index.json"
HISTORY_FILE = DATA_DIR / "papers_history.json"

OUT_DIR = Path(os.environ.get("WEEKLY_OUT_DIR", "/tmp"))
HEADLINER_COMICS = OUT_DIR / "headliner_comics.json"
HEADLINERS_META = OUT_DIR / "weekly_hf_headliners.json"

REQUIRED = ["arxiv_id", "title", "date", "reason", "comic", "svg"]


def load_list(path: Path) -> list:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, ValueError):
        return []
    return data if isinstance(data, list) else []


def clean_id(aid: str) -> str:
    return re.sub(r"v\d+$", "", (aid or "").strip())


def main():
    comics = load_list(HEADLINER_COMICS)
    if not comics:
        print("[INFO] No headliner comics to inject. Nothing to do.")
        return

    meta = {clean_id(m.get("arxiv_id", "")): m for m in load_list(HEADLINERS_META)}

    valid = []
    for c in comics:
        missing = [f for f in REQUIRED if not c.get(f)]
        if missing:
            print(f"[WARN] skip {c.get('arxiv_id', '?')}: missing {missing}")
            continue
        c["arxiv_id"] = clean_id(c["arxiv_id"])
        c["rank"] = 0  # headline: sorts above the day's regular rank-1..n comics
        valid.append(c)
    if not valid:
        print("[INFO] No valid headliner comics after validation.")
        return

    # 1) Merge into the site index, additively (never drop other papers/dates).
    #    No cap: index.json is the canonical full store (matches build_site.merge_papers,
    #    which dropped the old 200-cap for lazy-load). rank-aware sort so a rank-0
    #    headliner leads its day; the frontend reads per-day shards, not this file.
    index = load_list(SITE_INDEX)
    index_map = {p["arxiv_id"]: p for p in index if p.get("arxiv_id")}
    for c in valid:
        index_map[c["arxiv_id"]] = c
    merged = sorted(
        index_map.values(),
        key=lambda p: (p.get("date", ""), -(0 if p.get("rank") is None else p["rank"])),
        reverse=True,
    )
    SITE_INDEX.parent.mkdir(parents=True, exist_ok=True)
    SITE_INDEX.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[INFO] Injected {len(valid)} headliner(s) into {SITE_INDEX.name} ({len(merged)} total)")

    # The frontend reads per-day shards + manifest, not index.json directly, so
    # regenerate them from the updated index. Reuse build_site's sharding to stay
    # in sync with the daily pipeline. Shortlist is untouched by the weekly sync,
    # so re-shard it as-is from the published file.
    from build_site import write_shards
    shortlist = load_list(SITE_INDEX.parent / "shortlist.json")
    write_shards(merged, shortlist)

    # 2) Record in the persistent DB so we don't re-flag it next week.
    history = json.loads(HISTORY_FILE.read_text(encoding="utf-8")) if HISTORY_FILE.exists() else {"papers": [], "dates": []}
    have = {clean_id(p.get("arxiv_id", "")) for p in history.get("papers", [])}
    added = 0
    for c in valid:
        if c["arxiv_id"] in have:
            continue
        m = meta.get(c["arxiv_id"], {})
        history["papers"].append({
            "arxiv_id": c["arxiv_id"],
            "title": c["title"],
            "authors": c.get("authors", []),
            "summary": m.get("summary", ""),
            "published": c["date"],
            "updated": c["date"],
            "categories": c.get("categories", []),
            "pdf_url": c.get("pdf_url") or m.get("pdf_url", ""),
            "abs_url": c.get("abs_url") or m.get("abs_url", ""),
            "source": "hf-weekly-sync",
        })
        added += 1
    HISTORY_FILE.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[INFO] Recorded {added} paper(s) in {HISTORY_FILE.name}")

    for c in valid:
        print(f"  headline {c['date']} {c['arxiv_id']}  {c['title']}")


if __name__ == "__main__":
    main()
