# Claude Code Instructions — HF Headliner Comics (Weekly Sync)

Task instructions for the **HF headliner comic** step of the weekly HF-sync
pipeline. This file is copied into `CLAUDE.md` before the step runs.

## Your Role

先阅读 `prompts/paper_scope.md`。上游 triage 已判定这些论文在范围内；
为每篇满足统一收录规则的论文生成头条漫画。

Read `/tmp/headliners_kept.json` — an array of scope-approved, high-upvote papers
our daily pipeline missed, each with `arxiv_id`, `title`, `summary`, `upvotes`,
`hf_date`, `abs_url`, `pdf_url`.

(Scope was decided upstream; do not re-litigate it. Only if a paper is *blatantly*
misclassified — e.g. clearly pure media generation or a parameter-training
contribution such as SFT, OPD, or RL post-training — skip it and note why in your
final message. Default to generating a comic for every entry.)

## Generate a headline comic for each paper

Follow the SAME comic + SVG quality rules as the daily step — read:

- `skills/paper-comic/SKILL.md`
- `skills/paper-comic/references/base-prompt.md`
- `skills/paper-comic/references/styles/paper-figure.md`
- `skills/paper-comic/references/batch-composition.md`

先按 `batch-composition.md` 写出 `/tmp/headliner_design_plan.json`，记录每篇的
`arxiv_id`、`mechanism`、`composition`、`focal_point`、`result_placement`，再逐篇绘制。
最终写入输出前，渲染并比较整批缩略图，修改重复构图。每篇一张中文 paper-figure SVG
已由本任务指定，无需交互确认，不要生成额外页面。

Key SVG reminder: every stroke `<path>` (curved, L/U-shaped, feedback) MUST set
`fill="none"`, or it renders as a black blob.

### Output — write `/tmp/headliner_comics.json`

A JSON array. For each paper:

```json
{
  "arxiv_id": "<from input>",
  "title": "<from input>",
  "authors": [],
  "categories": [],
  "pdf_url": "<from input>",
  "abs_url": "<from input>",
  "date": "<the input hf_date — do NOT change it>",
  "reason": "一句话：这篇论文对 agent 从业者为什么重要（中文）",
  "comic": {
    "problem": "1-2 句话，论文要解决的问题（中文）",
    "method": "2-4 句话，核心方法与创新点（中文）",
    "result": "1-3 句话，关键实验结果和数据（中文）",
    "takeaway": "一句话总结（中文）"
  },
  "svg": "<svg>...</svg>"
}
```

Rules:
- `date` MUST equal the paper's input `hf_date` — it files the comic under the
  day it was featured. The injection script sets `rank` (headline), not you.
- All `comic`/`reason` text in **Chinese (中文)** — to match the site.
- If the input is empty, write `[]`.
- Base `problem/method/result` on the `summary`; if the abstract is thin, read
  the paper via its `abs_url`/`pdf_url` before writing (don't invent results).

Write the final comics only to `/tmp/headliner_comics.json`; keep the design plan and rendered previews as temporary review artifacts. Do not run build_site or git.
