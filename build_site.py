#!/usr/bin/env python3
"""
构建静态站点：将 Claude Code 生成的 paper-comic JSON 合并到 site/papers/index.json
供 GitHub Pages 使用。
"""

import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SITE_DIR = BASE_DIR / "site"
PAPERS_OUT = SITE_DIR / "papers" / "index.json"
SHORTLIST_OUT = SITE_DIR / "papers" / "shortlist.json"
COMIC_FILE = DATA_DIR / "papers_comic.json"
SHORTLIST_FILE = DATA_DIR / "papers_shortlist.json"
HISTORY_FILE = DATA_DIR / "papers_history.json"


def load_json_list(path: Path) -> list[dict]:
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, ValueError):
            return []
    return []


def load_existing_index() -> list[dict]:
    return load_json_list(PAPERS_OUT)


def load_comic_data() -> list[dict]:
    return load_json_list(COMIC_FILE)


def resolve_target_date() -> str:
    """Date this run's papers are filed under.

    Honors ARXIV_DATE (set when re-running a past day) so the date label always
    matches the day being processed, never the run day. This is authoritative:
    it overwrites whatever `date` the LLM wrote into the comic/shortlist, which
    prevents a re-run from mislabeling papers onto the current day and clobbering
    that day's real entries. Falls back to today (UTC) for normal daily runs.
    """
    d = os.environ.get("ARXIV_DATE", "").strip()
    return d or datetime.now(timezone.utc).strftime("%Y-%m-%d")


def merge_papers(existing: list[dict], new_comics: list[dict]) -> list[dict]:
    # Any date present in this run's output fully replaces that date in the index,
    # so re-triggering the same day overwrites rather than stacks onto prior results.
    new_dates = {p.get("date") for p in new_comics if p.get("date")}
    index_map = {
        p["arxiv_id"]: p
        for p in existing
        if p.get("date") not in new_dates
    }
    for paper in new_comics:
        index_map[paper["arxiv_id"]] = paper
    all_papers = sorted(index_map.values(), key=lambda p: p.get("date", ""), reverse=True)
    # Keep last 30 days max
    return all_papers[:200]


def merge_shortlist(existing: list[dict], new_items: list[dict]) -> list[dict]:
    """Merge shortlist entries by arxiv_id, newest date first, preserving per-day rank order.

    Any date present in this run's output fully replaces that date, so re-triggering
    the same day overwrites the day's shortlist rather than stacking onto it.
    """
    new_dates = {p.get("date") for p in new_items if p.get("date")}
    index_map = {
        p["arxiv_id"]: p
        for p in existing
        if p.get("date") not in new_dates
    }
    for item in new_items:
        index_map[item["arxiv_id"]] = item
    all_items = sorted(
        index_map.values(),
        key=lambda p: (p.get("date", ""), -p.get("rank", 999)),
        reverse=True,
    )
    return all_items[:400]


def build_shortlist():
    new_items = load_json_list(SHORTLIST_FILE)
    if not new_items:
        print("[INFO] No shortlist data to merge. Keeping existing shortlist.")
        if not SHORTLIST_OUT.exists():
            SHORTLIST_OUT.parent.mkdir(parents=True, exist_ok=True)
            SHORTLIST_OUT.write_text("[]", encoding="utf-8")
        return
    target_date = resolve_target_date()
    for item in new_items:
        item["date"] = target_date
    existing = load_json_list(SHORTLIST_OUT)
    merged = merge_shortlist(existing, new_items)
    SHORTLIST_OUT.parent.mkdir(parents=True, exist_ok=True)
    SHORTLIST_OUT.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[INFO] Shortlist updated: {len(merged)} items total, {len(new_items)} new today")


def main():
    existing = load_existing_index()
    new_comics = load_comic_data()
    target_date = resolve_target_date()
    for paper in new_comics:
        paper["date"] = target_date

    if not new_comics:
        print("[INFO] No comic data to merge. Keeping existing index.")
        if not PAPERS_OUT.exists():
            PAPERS_OUT.parent.mkdir(parents=True, exist_ok=True)
            PAPERS_OUT.write_text("[]", encoding="utf-8")
    else:
        merged = merge_papers(existing, new_comics)
        PAPERS_OUT.parent.mkdir(parents=True, exist_ok=True)
        PAPERS_OUT.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[INFO] Site index updated: {len(merged)} papers total, {len(new_comics)} new today")

    build_shortlist()


if __name__ == "__main__":
    main()
