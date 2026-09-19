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
    """渲染"保留但未新增关键词"的论文及原因,让 PR 交代每篇 KEEP 论文的去向。"""
    if not SKIPS.exists():
        return ""
    try:
        items = json.loads(SKIPS.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, ValueError):
        return ""
    rows = [it for it in items if isinstance(it, dict) and str(it.get("reason", "")).strip()]
    if not rows:
        return ""
    out = ["", "### 保留但未新增关键词的论文", "",
           "_下列范围内 KEEP 论文为何没有新增关键词:_", "",
           "| 论文 | 未新增关键词的原因 |", "|---|---|"]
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
        CHANGES_MD.write_text("_本周无关键词变更。_\n" + skips_md(), encoding="utf-8")
        return

    try:
        proposed = json.loads(ADDITIONS.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, ValueError):
        print("[WARN] keyword_additions.json is not valid JSON; skipping.")
        CHANGES_MD.write_text("_关键词提议格式错误,未应用任何变更。_\n" + skips_md(), encoding="utf-8")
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
        "### 建议新增关键词",
        "",
        "_每个关键词都链接到该短语的 arXiv 搜索——点开可预览它会匹配到什么;"
        "合并前在本 PR 里删掉 `search_keywords.txt` 中不想要的行即可拒绝。_",
        "",
    ]
    if added_rows:
        lines += ["| 新关键词(→ arXiv 搜索) | 命中论文 | 噪音风险 |", "|---|---|---|"]
        for kw, catches, ids, noise in added_rows:
            kw_cell = f"[`{kw}`]({arxiv_search_url(kw)})"
            noise = str(noise).replace("|", "\\|")
            lines.append(f"| {kw_cell} | {catches_cell(catches, ids)} | {noise} |")
    else:
        lines.append("_本周无(非重复的)新关键词提议。_")
    CHANGES_MD.write_text("\n".join(lines) + "\n" + skips_md(), encoding="utf-8")

    print(f"[INFO] Added {len(to_append)} keyword(s): {to_append}")


if __name__ == "__main__":
    main()
