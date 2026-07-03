#!/usr/bin/env python3
"""
arXiv 论文搜索脚本
按关键词搜索最近 24 小时内更新的论文，输出结构化 JSON 供后续处理。
"""

import json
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

ARXIV_API = "https://export.arxiv.org/api/query"
MAX_RESULTS = 80


def load_keywords() -> list[str]:
    if not KEYWORDS_FILE.exists():
        return ["LLM agent", "agent orchestration"]
    return [line.strip() for line in KEYWORDS_FILE.read_text().splitlines() if line.strip()]


def build_query(keywords: list[str]) -> str:
    parts = [f'all:"{kw}"' for kw in keywords]
    return " OR ".join(parts)


def search_arxiv(query: str, max_results: int = MAX_RESULTS) -> list[dict]:
    encoded = urllib.parse.quote(query)
    url = f"{ARXIV_API}?search_query={encoded}&max_results={max_results}&sortBy=lastUpdatedDate&sortOrder=descending"

    print(f"[INFO] Querying arXiv: {query[:80]}...")
    req = urllib.request.Request(url, headers={"User-Agent": "claude-arxiv-agent/1.0"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:
                wait = 5 * (attempt + 1)
                print(f"[WARN] Rate limited, retrying in {wait}s...")
                time.sleep(wait)
            else:
                raise

    ns = {"a": "http://www.w3.org/2005/Atom"}
    root = ET.fromstring(data)

    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    papers = []

    for entry in root.findall("a:entry", ns):
        try:
            updated = entry.find("a:updated", ns).text.strip()
            updated_dt = datetime.fromisoformat(updated.replace("Z", "+00:00"))
            if updated_dt < cutoff:
                continue

            arxiv_id_full = entry.find("a:id", ns).text.strip().split("/abs/")[-1]
            arxiv_id = arxiv_id_full.split("v")[0]
            title = entry.find("a:title", ns).text.strip().replace("\n", " ")
            authors = [a.find("a:name", ns).text for a in entry.findall("a:author", ns)]
            summary = entry.find("a:summary", ns).text.strip().replace("\n", " ")
            published = entry.find("a:published", ns).text[:10]
            updated_str = updated[:10]
            categories = [c.get("term") for c in entry.findall("a:category", ns)]
            pdf_url = f"https://arxiv.org/pdf/{arxiv_id_full}"
            abs_url = f"https://arxiv.org/abs/{arxiv_id_full}"

            papers.append({
                "arxiv_id": arxiv_id,
                "title": title,
                "authors": authors,
                "summary": summary,
                "published": published,
                "updated": updated_str,
                "categories": categories,
                "pdf_url": pdf_url,
                "abs_url": abs_url,
            })
        except Exception as e:
            print(f"[WARN] Failed to parse entry: {e}")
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
    query = build_query(keywords)
    papers = search_arxiv(query)

    print(f"[INFO] Found {len(papers)} papers updated in last 24h")

    history = load_history()
    new_papers = deduplicate(papers, history)
    print(f"[INFO] {len(new_papers)} new papers after dedup")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(json.dumps(new_papers, ensure_ascii=False, indent=2), encoding="utf-8")

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    history["papers"].extend(new_papers)
    if today not in history.get("dates", []):
        history.setdefault("dates", []).append(today)
    save_history(history)

    print(f"[INFO] Output written to {OUTPUT_FILE}")
    return new_papers


if __name__ == "__main__":
    papers = main()
    if not papers:
        print("[INFO] No new papers today.")
