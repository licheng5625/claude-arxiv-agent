#!/usr/bin/env python3
"""
Enrich the published site index with Hugging Face community upvotes.

For every paper in site/papers/index.json we look up its HF Daily Papers upvote
count (via https://huggingface.co/api/papers/{arxiv_id}) and write it onto the
entry as `hf_upvotes`. Papers HF has never seen return 404 → we store null in the
cache and leave `hf_upvotes` unset, so the frontend simply hides the badge for
them (only papers HF actually indexed show the 🔥 count).

A persistent cache (data/hf_upvotes.json: {arxiv_id: upvotes|null}) keeps this
cheap: each run re-fetches only the most-recent HF_UPVOTES_REFRESH_RECENT papers
(their upvotes are still climbing) plus any id we've never seen; older papers
keep their cached count — they've stabilized, so there's no point re-fetching.

After updating the index we regenerate the per-day shards so the frontend, which
reads the shards, picks up the counts.

Env:
  HF_UPVOTES_REFRESH_RECENT  how many of the newest papers (by date) to re-fetch
                             each run. Default: 200. Older cached papers are left
                             as-is; papers not yet in the cache are always fetched.
"""

import json
import os
import re
import socket
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SITE_INDEX = BASE_DIR / "site" / "papers" / "index.json"
SHORTLIST_SITE = BASE_DIR / "site" / "papers" / "shortlist.json"
CACHE_FILE = BASE_DIR / "data" / "hf_upvotes.json"

HF_PAPER_API = "https://huggingface.co/api/papers/{aid}"


def clean_id(aid: str) -> str:
    return re.sub(r"v\d+$", "", (aid or "").strip())


def load_list(path: Path) -> list:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, ValueError):
        return []
    if isinstance(data, dict):
        data = data.get("papers", [])
    return data if isinstance(data, list) else []


def fetch_upvotes(aid: str):
    """Return the HF upvote count for a paper, or None if HF has no record."""
    req = urllib.request.Request(
        HF_PAPER_API.format(aid=aid),
        headers={"Accept": "application/json", "User-Agent": "claude-arxiv-agent/1.0"},
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read())
            return int(data.get("upvotes", 0) or 0)
        except urllib.error.HTTPError as e:
            if e.code in (404, 400):
                return None  # HF never indexed this paper
            if e.code == 429 and attempt < 3:
                time.sleep(5 * (attempt + 1))
                continue
            print(f"[WARN] HF {aid}: HTTP {e.code}")
            return None
        except (urllib.error.URLError, TimeoutError, socket.timeout, OSError) as e:
            if attempt < 3:
                time.sleep(3 * (attempt + 1))
                continue
            print(f"[WARN] HF {aid}: {type(e).__name__}: {e}")
            return None
    return None


def main():
    index = load_list(SITE_INDEX)
    if not index:
        print("[INFO] Empty site index; nothing to enrich.")
        return

    cache = {}
    if CACHE_FILE.exists():
        try:
            cache = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, ValueError):
            cache = {}

    refresh_recent = int(os.environ.get("HF_UPVOTES_REFRESH_RECENT", "200"))

    # Newest-first unique ids. Only the most-recent `refresh_recent` papers are
    # re-fetched each run (their upvotes are still climbing); older papers keep
    # their cached value, and we still fetch any id we've never seen.
    ids = []
    seen = set()
    for p in sorted(index, key=lambda x: x.get("date", ""), reverse=True):
        aid = clean_id(p.get("arxiv_id", ""))
        if aid and aid not in seen:
            seen.add(aid)
            ids.append(aid)

    recent = set(ids[:refresh_recent])
    to_fetch = [a for a in ids if a in recent or a not in cache]
    print(f"[INFO] {len(ids)} unique ids, fetching {len(to_fetch)} (recent {refresh_recent} + uncached)")

    fetched = 0
    for i, aid in enumerate(to_fetch):
        cache[aid] = fetch_upvotes(aid)
        fetched += 1
        if i % 25 == 24:
            print(f"[INFO] fetched {i + 1}/{len(to_fetch)}")
        time.sleep(0.25)  # be polite

    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")

    # Write hf_upvotes onto index entries HF knows; drop the field otherwise so
    # the frontend hides the badge for papers HF never indexed.
    tagged = 0
    for p in index:
        aid = clean_id(p.get("arxiv_id", ""))
        up = cache.get(aid)
        if isinstance(up, int):
            p["hf_upvotes"] = up
            tagged += 1
        elif "hf_upvotes" in p:
            del p["hf_upvotes"]
    SITE_INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[INFO] Fetched {fetched}, tagged {tagged}/{len(index)} entries with hf_upvotes")

    # Frontend reads per-day shards, so regenerate them from the enriched index.
    from build_site import write_shards
    write_shards(index, load_list(SHORTLIST_SITE))
    print("[INFO] Re-sharded.")


if __name__ == "__main__":
    main()
