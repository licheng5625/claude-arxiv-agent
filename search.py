#!/usr/bin/env python3
"""
Search daily arXiv papers from the cs.AI/LG/MA/CL RSS feeds.
Filter candidates by keywords and support ARXIV_DATE for historical runs.
"""

import json
import os
import re
import socket
import time
import urllib.request
import urllib.error
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
KEYWORDS_FILE = BASE_DIR / "search_keywords.txt"
OUTPUT_FILE = BASE_DIR / "data" / "papers_raw.json"
HISTORY_FILE = BASE_DIR / "data" / "papers_history.json"

# RSS feeds to fetch (covers AI, ML, multi-agent)
RSS_FEEDS = [
    "https://rss.arxiv.org/rss/cs.AI",
    "https://rss.arxiv.org/rss/cs.LG",
    "https://rss.arxiv.org/rss/cs.MA",
    "https://rss.arxiv.org/rss/cs.CL",
]

DC = "http://purl.org/dc/elements/1.1/"
ARXIV_NS = "http://arxiv.org/schemas/atom"


def load_keywords() -> list[str]:
    if not KEYWORDS_FILE.exists():
        return ["LLM agent", "agent orchestration"]
    return [line.strip() for line in KEYWORDS_FILE.read_text().splitlines() if line.strip()]


def keyword_matches(text: str, keywords: list[str]) -> bool:
    """Match keywords with word boundaries to avoid substring false positives."""
    text_lower = text.lower()
    for kw in keywords:
        pattern = r"\b" + re.escape(kw.lower()) + r"\b"
        if re.search(pattern, text_lower):
            return True
    return False


def fetch_feed(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "claude-arxiv-agent/1.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                wait = 5 * (attempt + 1)
                print(f"[WARN] Rate limited {url}, retrying in {wait}s...")
                time.sleep(wait)
            else:
                raise
        except (urllib.error.URLError, TimeoutError, socket.timeout, OSError) as e:
            if attempt < 3:
                wait = 5 * (attempt + 1)
                print(f"[WARN] Network error ({type(e).__name__}: {e}), retrying in {wait}s...")
                time.sleep(wait)
            else:
                raise
    raise RuntimeError(f"Failed to fetch {url}")


def parse_abstract(description: str) -> str:
    """Extract abstract text from RSS description field."""
    text = description or ""
    # Remove 'arXiv:xxxxx Announce Type: xxx\nAbstract:' prefix
    match = re.search(r"Abstract:\s*(.+)", text, re.DOTALL)
    if match:
        return match.group(1).strip().replace("\n", " ")
    return text.strip().replace("\n", " ")


def parse_announce_type(description: str) -> str:
    """Extract the arXiv RSS 'Announce Type' (new / cross / replace / replace-cross)."""
    m = re.search(r"Announce Type:\s*([\w-]+)", description or "", re.IGNORECASE)
    return m.group(1).strip().lower() if m else ""


def parse_feed(data: bytes, keywords: list[str]) -> list[dict]:
    root = ET.fromstring(data)
    papers = []
    seen_ids: set[str] = set()

    for item in root.findall(".//item"):
        try:
            link = item.findtext("link", "").strip()
            if not link or "arxiv.org/abs/" not in link:
                continue

            # arxiv_id from link: https://arxiv.org/abs/2607.21596
            arxiv_id_full = link.split("/abs/")[-1].split("?")[0]
            arxiv_id = re.sub(r"v\d+$", "", arxiv_id_full)

            if arxiv_id in seen_ids:
                continue

            title = item.findtext("title", "").strip()
            desc = item.findtext("description", "")

            # Drop resurfaced old papers at the source: arXiv re-announces replaced
            # (v2) and cross-listed papers with a fresh pubDate, so months-old work
            # leaks in as "today's" and the curator wastes attention on it. Only
            # genuinely new announcements ("new") count.
            if parse_announce_type(desc) in ("replace", "replace-cross", "cross"):
                continue

            abstract = parse_abstract(desc)
            authors_text = item.findtext(f"{{{DC}}}creator", "").strip()
            authors = [a.strip() for a in authors_text.split(",") if a.strip()]
            categories = [c.text.strip() for c in item.findall("category") if c.text]

            pub_date_str = item.findtext("pubDate", "").strip()
            published = ""
            if pub_date_str:
                try:
                    # Format: 'Mon, 27 Jul 2026 00:00:00 -0400'
                    dt = datetime.strptime(pub_date_str, "%a, %d %b %Y %H:%M:%S %z")
                    published = dt.strftime("%Y-%m-%d")
                except ValueError:
                    published = ""

            # Keyword filter: title + abstract must match at least one keyword
            combined = title + " " + abstract
            if not keyword_matches(combined, keywords):
                continue

            seen_ids.add(arxiv_id)
            papers.append({
                "arxiv_id": arxiv_id,
                "title": title,
                "authors": authors,
                "summary": abstract,
                "published": published,
                "updated": published,
                "categories": categories,
                "pdf_url": f"https://arxiv.org/pdf/{arxiv_id_full}",
                "abs_url": f"https://arxiv.org/abs/{arxiv_id_full}",
            })
        except Exception as e:
            print(f"[WARN] Failed to parse item: {e}")
            continue

    return papers


def load_history() -> dict:
    if HISTORY_FILE.exists():
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    return {"papers": [], "dates": []}


def save_history(history: dict):
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")


def deduplicate(papers: list[dict], history: dict) -> list[dict]:
    seen_ids = {p["arxiv_id"] for p in history.get("papers", [])}
    return [p for p in papers if p["arxiv_id"] not in seen_ids]


def main():
    keywords = load_keywords()
    print(f"[INFO] Keywords: {keywords}")

    # Allow manual date override via env var (e.g. for re-running a past date)
    target_date = os.environ.get("ARXIV_DATE", "").strip()
    if target_date:
        print(f"[INFO] ARXIV_DATE override: {target_date}")
    else:
        target_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        print(f"[INFO] Using today's date: {target_date}")

    history = load_history()

    # Re-run mode: if the target date was already processed, re-export ALL of that
    # day's candidates instead of accumulating only the newly-appeared RSS items.
    # This makes re-triggering the same day idempotent — Claude re-curates from the
    # full candidate set rather than a partial delta that stacks on top of prior runs.
    # Triggered either by an explicit ARXIV_DATE override, or by the date already
    # existing in history["dates"] (i.e. a same-day re-trigger).
    historical = [p for p in history.get("papers", []) if p.get("published") == target_date or p.get("updated") == target_date]
    already_processed = target_date in history.get("dates", [])
    if historical and (os.environ.get("ARXIV_DATE", "").strip() or already_processed):
        print(f"[INFO] Re-run mode: found {len(historical)} papers for {target_date} in history, re-exporting.")
        new_papers = historical
        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT_FILE.write_text(json.dumps(new_papers, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[INFO] Output written to {OUTPUT_FILE}")
        return new_papers

    # Normal mode: fetch from RSS feeds
    all_papers: list[dict] = []
    seen_ids: set[str] = set()

    for feed_url in RSS_FEEDS:
        print(f"[INFO] Fetching {feed_url}...")
        try:
            data = fetch_feed(feed_url)
            print(f"[INFO] Response size: {len(data)} bytes")
            papers = parse_feed(data, keywords)
            new = [p for p in papers if p["arxiv_id"] not in seen_ids]
            seen_ids.update(p["arxiv_id"] for p in new)
            all_papers.extend(new)
            print(f"[INFO] Matched {len(new)} papers from this feed")
        except Exception as e:
            print(f"[ERROR] Failed to fetch {feed_url}: {e}")
            continue

    print(f"[INFO] Total matched: {len(all_papers)} papers")

    new_papers = deduplicate(all_papers, history)
    print(f"[INFO] {len(new_papers)} new papers after dedup")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(json.dumps(new_papers, ensure_ascii=False, indent=2), encoding="utf-8")

    # History is only a dedup ledger — search/weekly/inject read just arxiv_id + title.
    # Store nothing else so the file stays small (no summaries/authors/urls).
    history["papers"].extend({"arxiv_id": p["arxiv_id"], "title": p["title"]} for p in new_papers)
    if target_date not in history.get("dates", []):
        history.setdefault("dates", []).append(target_date)
    save_history(history)

    print(f"[INFO] Output written to {OUTPUT_FILE}")
    return new_papers


if __name__ == "__main__":
    papers = main()
    if not papers:
        print("[INFO] No new papers today.")
