#!/usr/bin/env python3
"""
Promote under-ranked high-attention papers to the day's headline.

The weekly HF sync backfills papers we *missed* (not in our DB). This handles the
complementary gap: papers we *did* index but the daily curator ranked below the
top spot, even though the HF community voted them up hard. Left alone, a high-impact
paper we caught can sit at rank 2/3 while a quieter paper leads its day.

Runs AFTER enrich_hf_upvotes.py (which writes `hf_upvotes` onto the index). For
every indexed paper whose `hf_upvotes` clears the threshold but whose `rank` is
not already a headline (0) or the daily top (1), we set rank = 0 so it leads its
day. Its comic already exists — we only reorder. Then we re-shard.

Env:
  UPVOTE_THRESHOLD  promote papers with hf_upvotes > this. Default: 50.
"""

import json
import os
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SITE_INDEX = BASE_DIR / "site" / "papers" / "index.json"
SHORTLIST_SITE = BASE_DIR / "site" / "papers" / "shortlist.json"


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


def main():
    threshold = int(os.environ.get("UPVOTE_THRESHOLD", "50"))
    index = load_list(SITE_INDEX)
    if not index:
        print("[INFO] Empty site index; nothing to promote.")
        return

    promoted = []
    for p in index:
        up = p.get("hf_upvotes")
        rank = p.get("rank")
        if isinstance(up, int) and up > threshold and rank not in (0, 1):
            p["rank"] = 0  # headline: leads its day, above the curator's rank-1
            promoted.append(p)

    if not promoted:
        print(f"[INFO] No under-ranked papers above {threshold} upvotes. Nothing to do.")
        return

    SITE_INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[INFO] Promoted {len(promoted)} under-ranked paper(s) to headline (upvotes > {threshold}):")
    for p in promoted:
        print(f"  [{p.get('hf_upvotes'):>4}] {p.get('date')} {p.get('arxiv_id')}  {p.get('title', '')[:50]}")

    from build_site import write_shards
    write_shards(index, load_list(SHORTLIST_SITE))
    print("[INFO] Re-sharded.")


if __name__ == "__main__":
    main()
