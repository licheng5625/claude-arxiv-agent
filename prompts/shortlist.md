# Shortlist Task — 补充榜单（Runners-Up）

一个轻量的"也值得一看"榜单，在漫画步骤**之后**由独立 CI 步骤生成。
它与 `CLAUDE.md` 里的主策展任务分开——这里**不生成漫画或 SVG**。

## Your Role

From the candidates, pick the next ~10 most notable papers that were **NOT** selected for the
full comic treatment, and give each a one-line summary + one-line reason.

## Instructions

先阅读 `prompts/paper_scope.md`。候补榜单同样排除以参数微调、蒸馏或 RL 后训练
为核心贡献的论文。主榜未选中不代表可以把范围外的论文放进候补榜单。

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
    "summary": "一句非常简短的话——这篇论文做了什么（中文）",
    "reason": "一句简短的话——为什么它值得一看（中文）"
  }
]
```

- `summary`: 一句非常简短的中文（做了什么），20-40 字。
- `reason`: 一句简短的中文（为什么值得一看），15-30 字。
- `date`: 论文的发表日期（`YYYY-MM-DD`），与当天漫画论文使用同一个值。
- **不要**包含 `comic` 或 `svg` —— 这是一个轻量列表。

If there are no good runners-up, write `[]`. After writing, run `python3 build_site.py`.
