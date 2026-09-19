#!/usr/bin/env python3
"""
Weekly Hugging Face Daily Papers sync.

Cross-checks the past week of HF Daily Papers against our own paper database
(papers_history.json + the published site index) and surfaces what we missed.
HF community upvotes are an *orthogonal* signal to our keyword prefilter — they
catch high-attention papers regardless of arXiv category or exact wording, so
they don't reinforce our existing selection bias (no echo-chamber narrowing).

Outputs (all under OUT_DIR, transient — consumed by the CI steps, not committed):
  - weekly_hf_missed.json      all in-DB-missing HF papers this week, with upvotes
  - weekly_hf_headliners.json  the subset with upvotes > UPVOTE_THRESHOLD
  - weekly_hf_report.md        human-readable summary for the PR body

Nothing here decides scope or edits the keyword list — those are LLM steps.
This script only does the mechanical fetch + diff.

Env:
  WEEK_END          end date (YYYY-MM-DD), inclusive. Default: today (UTC) minus
                    WEEK_END_OFFSET days.
  WEEK_END_OFFSET   days before today to end the window, giving HF upvotes time to
                    accumulate before we judge them. Default: 4. Ignored if
                    WEEK_END is set explicitly.
  WEEK_DAYS         days to look back from the end. Default: 8 (so the default
                    window is 4..11 days ago).
  UPVOTE_THRESHOLD  headliner cutoff. Default: 50.
"""

import json
import os
import re
import socket
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SITE_INDEX = BASE_DIR / "site" / "papers" / "index.json"
HISTORY_FILE = DATA_DIR / "papers_history.json"
SHORTLIST_SITE = BASE_DIR / "site" / "papers" / "shortlist.json"

OUT_DIR = Path(os.environ.get("WEEKLY_OUT_DIR", "/tmp"))
MISSED_OUT = OUT_DIR / "weekly_hf_missed.json"
HEADLINERS_OUT = OUT_DIR / "weekly_hf_headliners.json"
REPORT_OUT = OUT_DIR / "weekly_hf_report.md"

HF_API = "https://huggingface.co/api/daily_papers?date={date}"


def norm_title(t: str) -> str:
    """Normalize a title for fuzzy matching: lowercase, alnum-only, single-spaced."""
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).split())


def arxiv_yymm(aid: str) -> str | None:
    """The YYMM prefix of a modern arXiv id (e.g. '2606.18051' -> '2606')."""
    m = re.match(r"(\d{4})\.", (aid or "").strip())
    return m.group(1) if m else None


def yymm_int(yymm: str) -> int:
    """Monotonic month index for a YYMM string, for cheap month comparisons."""
    return (2000 + int(yymm[:2])) * 12 + int(yymm[2:])


def load_json_list(path: Path) -> list:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, ValueError):
        return []
    if isinstance(data, dict):
        data = data.get("papers", [])
    return data if isinstance(data, list) else []


def load_known() -> tuple[set[str], set[str]]:
    """Everything already in our DB: arxiv_ids + normalized titles.

    Union of the persistent candidate DB (history) and the published outputs
    (site index, shortlist) so a paper we already featured is never re-flagged.
    """
    ids: set[str] = set()
    titles: set[str] = set()
    for path in (HISTORY_FILE, SITE_INDEX, SHORTLIST_SITE):
        for p in load_json_list(path):
            if not isinstance(p, dict):
                continue
            aid = (p.get("arxiv_id") or "").strip()
            if aid:
                ids.add(re.sub(r"v\d+$", "", aid))
            if p.get("title"):
                titles.add(norm_title(p["title"]))
    return ids, titles


def fetch_hf_day(date: str) -> list[dict]:
    url = HF_API.format(date=date)
    req = urllib.request.Request(
        url, headers={"Accept": "application/json", "User-Agent": "claude-arxiv-agent/1.0"}
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                time.sleep(5 * (attempt + 1))
                continue
            print(f"[WARN] HF {date}: HTTP {e.code}")
            return []
        except (urllib.error.URLError, TimeoutError, socket.timeout, OSError) as e:
            if attempt < 3:
                time.sleep(5 * (attempt + 1))
                continue
            print(f"[WARN] HF {date}: {type(e).__name__}: {e}")
            return []
    return []


def collect_week(dates: list[str]) -> dict[str, dict]:
    """Fetch each day; keep one record per paper, at its highest-upvote appearance."""
    rows: dict[str, dict] = {}
    for date in dates:
        items = fetch_hf_day(date)
        print(f"[INFO] HF {date}: {len(items)} papers")
        for item in items:
            pp = item.get("paper", {}) or {}
            title = pp.get("title") or item.get("title")
            if not title:
                continue
            aid = re.sub(r"v\d+$", "", (pp.get("id") or "").strip())
            up = pp.get("upvotes", item.get("upvotes", 0)) or 0
            key = norm_title(title)
            rec = {
                "arxiv_id": aid,
                "title": title.strip(),
                "summary": (pp.get("summary") or pp.get("abstract") or "").strip(),
                "upvotes": up,
                "hf_date": date,
                "abs_url": f"https://arxiv.org/abs/{aid}" if aid else "",
                "pdf_url": f"https://arxiv.org/pdf/{aid}" if aid else "",
            }
            if key not in rows or up > rows[key]["upvotes"]:
                rows[key] = rec
    return rows


def main():
    threshold = int(os.environ.get("UPVOTE_THRESHOLD", "50"))
    days = int(os.environ.get("WEEK_DAYS", "8"))
    end_offset = int(os.environ.get("WEEK_END_OFFSET", "4"))
    week_end = os.environ.get("WEEK_END", "").strip()
    if week_end:
        end_dt = datetime.strptime(week_end, "%Y-%m-%d")
    else:
        # Shift the window back so HF upvotes have time to accumulate before we
        # judge them (fresh papers are still "cold"). Default: end 4 days ago.
        end_dt = datetime.now(timezone.utc) - timedelta(days=end_offset)
    dates = [(end_dt - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days)]
    print(f"[INFO] Window {dates[-1]} .. {dates[0]} | upvote threshold {threshold}")

    known_ids, known_titles = load_known()
    print(f"[INFO] DB: {len(known_ids)} ids / {len(known_titles)} titles known")

    week = collect_week(dates)
    missed = [
        r for k, r in week.items()
        if r["arxiv_id"] not in known_ids and k not in known_titles
    ]
    missed.sort(key=lambda r: -r["upvotes"])

    # "Miss the date" guard: HF re-announces old papers that go viral again
    # (翻红) — they carry a recent hf_date but a months-old arxiv_id, so injecting
    # them would file a June paper under a September headline. Drop anything whose
    # arxiv month predates the window (1-month slack for month boundaries).
    min_ym = yymm_int(dates[-1][2:4] + dates[-1][5:7]) - 1
    fresh, resurfaced = [], []
    for r in missed:
        yy = arxiv_yymm(r.get("arxiv_id", ""))
        (fresh if (yy is None or yymm_int(yy) >= min_ym) else resurfaced).append(r)
    if resurfaced:
        print(f"[INFO] Dropped {len(resurfaced)} resurfaced old paper(s) (arxiv month before window):")
        for r in resurfaced:
            print(f"  [drop-old] {r['arxiv_id']} up{r['upvotes']}  {r['title'][:50]}")
    missed = fresh

    headliners = [r for r in missed if r["upvotes"] > threshold]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MISSED_OUT.write_text(json.dumps(missed, ensure_ascii=False, indent=2), encoding="utf-8")
    HEADLINERS_OUT.write_text(json.dumps(headliners, ensure_ascii=False, indent=2), encoding="utf-8")

    # Human-readable report for the PR body.
    lines = [
        f"## 每周 HF 对齐 — {dates[-1]} .. {dates[0]}",
        "",
        f"- 本周 HF 论文(去重): **{len(week)}**",
        f"- 我们的 DB 未收录: **{len(missed)}**",
        f"- 头条候选(upvotes > {threshold}): **{len(headliners)}**",
        "",
        f"### 头条候选(scope 过滤前,upvotes > {threshold})",
        "",
    ]
    if headliners:
        for r in headliners:
            lines.append(f"- **[{r['upvotes']}]** [{r['title']}]({r['abs_url']}) `{r['arxiv_id']}` ({r['hf_date']})")
    else:
        lines.append("_本周无。_")
    REPORT_OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"[INFO] missed={len(missed)} headliners={len(headliners)} -> {OUT_DIR}")
    for r in headliners:
        print(f"  [{r['upvotes']:>4}] {r['hf_date']} {r['arxiv_id']}  {r['title']}")
    return headliners


if __name__ == "__main__":
    main()
