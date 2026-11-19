#!/usr/bin/env python3
"""
Turn the triage step's scope decisions into the headliner work-list + a
KEEP/DROP table for the PR body.

The triage Claude step (prompts/scope_triage.md) is the single scope authority.
This script simply:
  1. Keeps the headliner candidates it marked `keep`, enriched from the sync
     metadata (summary / urls needed for comic generation).
  2. Renders the full KEEP/DROP decision table so the PR shows exactly what was
     picked, what was dropped, and why (transparency).

Reads:  scope_decisions.json (from Claude), weekly_hf_headliners.json (from sync)
Writes: headliners_kept.json (comic work-list), scope_table.md (PR body section)
"""

import json
import os
import re
from pathlib import Path

OUT_DIR = Path(os.environ.get("WEEKLY_OUT_DIR", "/tmp"))
DECISIONS = OUT_DIR / "scope_decisions.json"
HEADLINERS_META = OUT_DIR / "weekly_hf_headliners.json"
KEPT_OUT = OUT_DIR / "headliners_kept.json"
TABLE_OUT = OUT_DIR / "scope_table.md"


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
    decisions = load_list(DECISIONS)
    meta = {clean_id(m.get("arxiv_id", "")): m for m in load_list(HEADLINERS_META)}

    kept = []
    rows = []
    for d in decisions:
        aid = clean_id(d.get("arxiv_id", ""))
        decision = (d.get("decision") or "").strip().lower()
        reason = d.get("reason", "")
        m = meta.get(aid, {})
        title = m.get("title") or d.get("title") or aid
        upvotes = m.get("upvotes", d.get("upvotes", 0))
        abs_url = m.get("abs_url", f"https://arxiv.org/abs/{aid}" if aid else "")
        mark = "✅ KEEP" if decision == "keep" else "❌ DROP"
        rows.append((upvotes, title, abs_url, mark, reason))
        if decision == "keep" and m:
            kept.append({
                "arxiv_id": aid,
                "title": title,
                "summary": m.get("summary", ""),
                "upvotes": upvotes,
                "hf_date": m.get("hf_date", ""),
                "abs_url": abs_url,
                "pdf_url": m.get("pdf_url", f"https://arxiv.org/pdf/{aid}" if aid else ""),
            })

    KEPT_OUT.write_text(json.dumps(kept, ensure_ascii=False, indent=2), encoding="utf-8")

    rows.sort(key=lambda r: -(r[0] or 0))
    lines = ["### Scope decisions (headliner candidates)", "",
             "| paper | upvotes | decision | reason |", "|---|---|---|---|"]
    for up, title, url, mark, reason in rows:
        title_cell = f"[{title}]({url})" if url else title
        title_cell = title_cell.replace("|", "\\|")
        reason = str(reason).replace("|", "\\|")
        lines.append(f"| {title_cell} | {up} | {mark} | {reason} |")
    if not rows:
        lines.append("| _no headliner candidates_ | | | |")
    TABLE_OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"[INFO] kept {len(kept)}/{len(decisions)} headliner candidate(s)")
    for r in rows:
        print(f"  {r[3]} [{r[0]}] {r[1]}")


if __name__ == "__main__":
    main()
