#!/usr/bin/env python3
"""
Build static site: merge Claude Code generated paper-comic JSON into site/papers/index.json
for GitHub Pages consumption.
"""

import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SITE_DIR = BASE_DIR / "site"
PAPERS_OUT = SITE_DIR / "papers" / "index.json"
SHORTLIST_OUT = SITE_DIR / "papers" / "shortlist.json"
DAY_DIR = SITE_DIR / "papers" / "day"
MANIFEST_OUT = SITE_DIR / "papers" / "manifest.json"
COMIC_FILE = DATA_DIR / "papers_comic.json"
SHORTLIST_FILE = DATA_DIR / "papers_shortlist.json"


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


def _read_model_sidecar(label: str) -> str:
    """Model id that won the given run_llm.sh step (`--label`), from data/.model_<label>."""
    sidecar = DATA_DIR / f".model_{label}"
    if sidecar.exists():
        return sidecar.read_text(encoding="utf-8").strip()
    return ""


def resolve_step_models() -> tuple[str, str]:
    """(rank_model, draw_model) for the per-day "rank by" / "draw by" labels.

    run_llm.sh records each step's winning tier to data/.model_<label> (rank / comic).
    Empty strings when a step didn't run or is legacy, so the field is simply omitted.
    """
    rank_model = _read_model_sidecar("rank")
    draw_model = _read_model_sidecar("comic")
    # local.sh combines curate+comic into one step; fall back so rank mirrors draw.
    if not rank_model:
        rank_model = draw_model
    return rank_model, draw_model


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
    # No cap: index.json is the canonical full store for other scripts
    # (inject_headliners.py / weekly_hf_sync.py). The frontend never downloads
    # it whole — it lazy-loads per-date shards written by write_shards().
    return sorted(index_map.values(), key=lambda p: p.get("date", ""), reverse=True)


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


def build_shortlist() -> list[dict]:
    new_items = load_json_list(SHORTLIST_FILE)
    if not new_items:
        print("[INFO] No shortlist data to merge. Keeping existing shortlist.")
        if not SHORTLIST_OUT.exists():
            SHORTLIST_OUT.parent.mkdir(parents=True, exist_ok=True)
            SHORTLIST_OUT.write_text("[]", encoding="utf-8")
        return load_json_list(SHORTLIST_OUT)
    target_date = resolve_target_date()
    for item in new_items:
        item["date"] = target_date
    existing = load_json_list(SHORTLIST_OUT)
    merged = merge_shortlist(existing, new_items)
    SHORTLIST_OUT.parent.mkdir(parents=True, exist_ok=True)
    SHORTLIST_OUT.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[INFO] Shortlist updated: {len(merged)} items total, {len(new_items)} new today")
    return merged


def write_shards(papers: list[dict], shortlist: list[dict]) -> None:
    """Split the full index into per-date shards + a lightweight manifest.

    The frontend fetches manifest.json (dates + counts + an arxiv_id→date map
    for deep links) and then lazy-loads day/<date>.json only when a date is
    viewed, so the browser never downloads the whole corpus.
    """
    # Navigation is driven by comic dates only (mirrors the old frontend, which
    # derived dates from comic papers). A shortlist entry only attaches to a date
    # that already has comics; shortlist-only dates never become blank nav pages.
    by_date: dict[str, dict] = {}
    for p in papers:
        d = p.get("date")
        if not d:
            continue
        bucket = by_date.setdefault(d, {"date": d, "papers": [], "shortlist": []})
        bucket["papers"].append(p)
        # Surface the generating models at the day level (first paper that carries them).
        if p.get("rank_model") and "rank_model" not in bucket:
            bucket["rank_model"] = p["rank_model"]
        if p.get("draw_model") and "draw_model" not in bucket:
            bucket["draw_model"] = p["draw_model"]
    for s in shortlist:
        d = s.get("date")
        if d in by_date:
            by_date[d]["shortlist"].append(s)

    DAY_DIR.mkdir(parents=True, exist_ok=True)
    # Drop stale shards for dates no longer present so the dir mirrors the data.
    for old in DAY_DIR.glob("*.json"):
        if old.stem not in by_date:
            old.unlink()

    for d, payload in by_date.items():
        payload["shortlist"].sort(key=lambda p: p.get("rank", 999))
        (DAY_DIR / f"{d}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    dates = sorted(by_date.keys(), reverse=True)
    manifest = {
        "dates": dates,
        "days": {d: {"papers": len(by_date[d]["papers"]), "shortlist": len(by_date[d]["shortlist"])} for d in dates},
        "locate": {p["arxiv_id"]: p["date"] for p in papers if p.get("arxiv_id") and p.get("date")},
    }
    MANIFEST_OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[INFO] Shards written: {len(dates)} days, {len(papers)} papers total")


def main():
    existing = load_existing_index()
    new_comics = load_comic_data()
    target_date = resolve_target_date()
    rank_model, draw_model = resolve_step_models()
    for paper in new_comics:
        paper["date"] = target_date
        if rank_model:
            paper["rank_model"] = rank_model
        if draw_model:
            paper["draw_model"] = draw_model

    if not new_comics:
        print("[INFO] No comic data to merge. Keeping existing index.")
        if not PAPERS_OUT.exists():
            PAPERS_OUT.parent.mkdir(parents=True, exist_ok=True)
            PAPERS_OUT.write_text("[]", encoding="utf-8")
        merged = existing
    else:
        merged = merge_papers(existing, new_comics)
        PAPERS_OUT.parent.mkdir(parents=True, exist_ok=True)
        PAPERS_OUT.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[INFO] Site index updated: {len(merged)} papers total, {len(new_comics)} new today")

    merged_shortlist = build_shortlist()
    write_shards(merged, merged_shortlist)


def reshard_only():
    """Rebuild shards + manifest from the committed index/shortlist, no merging.

    For flows that mutate site/papers/index.json directly (inject_headliners.py,
    weekly_hf_sync.py) and just need the per-date shards brought back in sync,
    without re-running the date-relabeling merge.
    """
    write_shards(load_existing_index(), load_json_list(SHORTLIST_OUT))


if __name__ == "__main__":
    if "--reshard-only" in sys.argv:
        reshard_only()
    else:
        main()
