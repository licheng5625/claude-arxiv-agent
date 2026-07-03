#!/usr/bin/env python3
"""
构建静态站点：将 Claude Code 生成的 paper-comic JSON 合并到 site/papers/index.json
供 GitHub Pages 使用。
"""

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SITE_DIR = BASE_DIR / "site"
PAPERS_OUT = SITE_DIR / "papers" / "index.json"
COMIC_FILE = DATA_DIR / "papers_comic.json"
HISTORY_FILE = DATA_DIR / "papers_history.json"


def load_existing_index() -> list[dict]:
    if PAPERS_OUT.exists():
        return json.loads(PAPERS_OUT.read_text(encoding="utf-8"))
    return []


def load_comic_data() -> list[dict]:
    if COMIC_FILE.exists():
        return json.loads(COMIC_FILE.read_text(encoding="utf-8"))
    return []


def merge_papers(existing: list[dict], new_comics: list[dict]) -> list[dict]:
    index_map = {p["arxiv_id"]: p for p in existing}
    for paper in new_comics:
        index_map[paper["arxiv_id"]] = paper
    all_papers = sorted(index_map.values(), key=lambda p: p.get("date", ""), reverse=True)
    # Keep last 30 days max
    return all_papers[:200]


def main():
    existing = load_existing_index()
    new_comics = load_comic_data()

    if not new_comics:
        print("[INFO] No comic data to merge. Keeping existing index.")
        if not PAPERS_OUT.exists():
            PAPERS_OUT.parent.mkdir(parents=True, exist_ok=True)
            PAPERS_OUT.write_text("[]", encoding="utf-8")
        return

    merged = merge_papers(existing, new_comics)
    PAPERS_OUT.parent.mkdir(parents=True, exist_ok=True)
    PAPERS_OUT.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[INFO] Site index updated: {len(merged)} papers total, {len(new_comics)} new today")


if __name__ == "__main__":
    main()
