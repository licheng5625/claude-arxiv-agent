#!/usr/bin/env python3
"""
Apply the triage step's proposed keyword additions to search_keywords.txt.

The triage step (prompts/scope_triage.md) writes keyword_additions.json as:
  [{"keyword": "...", "rationale": "...", "catches": "...",
    "catches_ids": ["2609.13356"], "noise_risk": "..."}]

We append only keywords not already present (case-insensitive), preserving the
existing file order, and emit a markdown table of what changed for the PR body.
Each proposed keyword is rendered as a link to an arXiv phrase search (so a
reviewer can click through and see what it would match before merging), and its
justifying papers link to their arXiv abstract pages. Keeping the apply step in
code (not in the LLM) guarantees dedup, review links, and an auditable diff.
"""

import json
import os
import urllib.parse
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
KEYWORDS_FILE = BASE_DIR / "search_keywords.txt"

OUT_DIR = Path(os.environ.get("WEEKLY_OUT_DIR", "/tmp"))
ADDITIONS = OUT_DIR / "keyword_additions.json"
CHANGES_MD = OUT_DIR / "keyword_changes.md"
SKIPS = OUT_DIR / "keyword_skips.json"


def arxiv_search_url(phrase: str) -> str:
    """arXiv all-fields search for the exact phrase — the reviewer's noise preview."""
    q = urllib.parse.quote(f'"{phrase}"')
    return f"https://arxiv.org/search/?searchtype=all&query={q}"


def catches_cell(text: str, ids) -> str:
    """Render the justifying paper(s) as links to their arXiv abstract pages."""
    text = str(text or "").replace("|", "\\|").strip()
    ids = [str(i).strip() for i in (ids or []) if str(i).strip()]
    if not ids:
        return text or "—"
    links = ", ".join(f"[{i}](https://arxiv.org/abs/{i})" for i in ids)
    return f"{text} ({links})" if text else links


def skips_md() -> str:
    """Render the KEEP papers that intentionally yielded no keyword, with why.

    The triage step writes keyword_skips.json so the PR can show that every
    in-scope KEEP paper was accounted for — either it added a keyword, or here is
    the reason it didn't (already covered, idiosyncratic name, too noisy).
    """
    if not SKIPS.exists():
        return ""
    try:
        items = json.loads(SKIPS.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, ValueError):
        return ""
    rows = [it for it in items if isinstance(it, dict) and str(it.get("reason", "")).strip()]
    if not rows:
        return ""
    out = ["", "### Kept papers with no new keyword", "",
           "_Why each in-scope KEEP paper below didn't add a keyword:_", "",
           "| paper | why no new keyword |", "|---|---|"]
    for it in rows:
        aid = str(it.get("arxiv_id", "")).strip()
        title = str(it.get("title", "") or aid).replace("|", "\\|")
        cell = f"[{title}](https://arxiv.org/abs/{aid})" if aid else title
        reason = str(it.get("reason", "")).replace("|", "\\|")
        out.append(f"| {cell} | {reason} |")
    return "\n".join(out) + "\n"


def main():
    if not ADDITIONS.exists():
        print("[INFO] No keyword additions proposed.")
        CHANGES_MD.write_text("_No keyword changes proposed this week._\n" + skips_md(), encoding="utf-8")
        return

    try:
        proposed = json.loads(ADDITIONS.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, ValueError):
        print("[WARN] keyword_additions.json is not valid JSON; skipping.")
        CHANGES_MD.write_text("_Keyword proposal was malformed; no changes applied._\n" + skips_md(), encoding="utf-8")
        return
    if not isinstance(proposed, list):
        proposed = []

    existing = [l.strip() for l in KEYWORDS_FILE.read_text(encoding="utf-8").splitlines() if l.strip()] if KEYWORDS_FILE.exists() else []
    existing_lc = {k.lower() for k in existing}

    added_rows = []
    to_append = []
    for item in proposed:
        if not isinstance(item, dict):
            continue
        kw = (item.get("keyword") or "").strip()
        if not kw or kw.lower() in existing_lc:
            continue
        existing_lc.add(kw.lower())
        to_append.append(kw)
        added_rows.append((kw, item.get("catches", ""), item.get("catches_ids", []), item.get("noise_risk", "")))

    if to_append:
        new_content = "\n".join(existing + to_append) + "\n"
        KEYWORDS_FILE.write_text(new_content, encoding="utf-8")

    lines = [
        "### Proposed keyword additions",
        "",
        "_Each keyword links to an arXiv search for that phrase — click to preview "
        "what it matches, then remove any line from `search_keywords.txt` in this PR "
        "before merging to reject it._",
        "",
    ]
    if added_rows:
        lines += ["| new keyword (→ arXiv search) | catches | noise risk |", "|---|---|---|"]
        for kw, catches, ids, noise in added_rows:
            kw_cell = f"[`{kw}`]({arxiv_search_url(kw)})"
            noise = str(noise).replace("|", "\\|")
            lines.append(f"| {kw_cell} | {catches_cell(catches, ids)} | {noise} |")
    else:
        lines.append("_No new (non-duplicate) keywords proposed._")
    CHANGES_MD.write_text("\n".join(lines) + "\n" + skips_md(), encoding="utf-8")

    print(f"[INFO] Added {len(to_append)} keyword(s): {to_append}")


if __name__ == "__main__":
    main()
