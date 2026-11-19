# Shortlist Task — Runners-Up

A lightweight "also worth a glance" list, built in its own CI step **after** the comic step.
This is separate from the main curation in `CLAUDE.md` — do NOT generate comics or SVGs here.

## Your Role

From the candidates, pick the next ~10 most notable papers that were **NOT** selected for the
full comic treatment, and give each a one-line summary + one-line reason.

## Instructions

1. Read `data/papers_raw.json` — all candidates.
2. Read `data/papers_comic.json` — the papers already given the full comic treatment. **Exclude these by `arxiv_id`.**
3. From the remaining candidates, select the **~10 most important/innovative** ones (aim for 10; fewer is fine on a thin day, never pad).
4. Rank by importance, most impactful first.

Use the same judgment as the main curation (innovation > impact > substance; reject
incremental/narrow/obvious-from-title papers). These are runners-up — genuinely interesting but
not top-tier enough for a full comic.

## Output Format

Write a ranked array to `data/papers_shortlist.json`:

```json
[
  {
    "arxiv_id": "2608.xxxxx",
    "title": "Paper Title",
    "abs_url": "https://arxiv.org/abs/...",
    "pdf_url": "https://arxiv.org/pdf/...",
    "date": "2026-08-04",
    "rank": 1,
    "summary": "One very short sentence — what the paper does.",
    "reason": "One short sentence — why it made the shortlist."
  }
]
```

- `summary`: ONE very short sentence (what it is / does).
- `reason`: ONE short sentence (why it's worth a glance).
- `date`: the paper's published date (`YYYY-MM-DD`), same value used for the comic papers that day.
- Do NOT include `comic` or `svg` — this is a lightweight list.

If there are no good runners-up, write `[]`. After writing, run `python3 build_site.py`.
