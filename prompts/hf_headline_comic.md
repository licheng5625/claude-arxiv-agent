# Claude Code Instructions — HF Headliner Comics (Weekly Sync)

Task instructions for the **HF headliner comic** step of the weekly HF-sync
pipeline. This file is copied into `CLAUDE.md` before the step runs.

## Your Role

The triage step already ruled these papers **in scope** for our LLM-agent site.
Your job is just to generate a headline paper-comic for each.

Read `/tmp/headliners_kept.json` — an array of scope-approved, high-upvote papers
our daily pipeline missed, each with `arxiv_id`, `title`, `summary`, `upvotes`,
`hf_date`, `abs_url`, `pdf_url`.

(Scope was decided upstream; do not re-litigate it. Only if a paper is *blatantly*
misclassified — e.g. clearly pure media generation — skip it and note why in your
final message. Default to generating a comic for every entry.)

## Generate a headline comic for each paper

Follow the SAME comic + SVG quality rules as the daily step — read:

- `skills/paper-comic/SKILL.md`
- `skills/paper-comic/references/base-prompt.md`
- `skills/paper-comic/references/styles/paper-figure.md`
- `skills/paper-comic/references/batch-composition.md`

Follow `batch-composition.md`: first write `/tmp/headliner_design_plan.json`
with each paper's `arxiv_id`, `mechanism`, `composition`, `focal_point`, and
`result_placement`, then draw each composition independently. Render and compare
batch thumbnails, revising repetitive layouts before final output. This task
specifies one English paper-figure SVG per paper; do not request interactive
confirmation or generate extra pages.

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
  "reason": "One sentence: why this paper matters to an agent practitioner.",
  "comic": {
    "problem": "1-2 sentences",
    "method": "2-4 sentences",
    "result": "1-3 sentences (include key numbers)",
    "takeaway": "1 sentence"
  },
  "svg": "<svg>...</svg>"
}
```

Rules:
- `date` MUST equal the paper's input `hf_date` — it files the comic under the
  day it was featured. The injection script sets `rank` (headline), not you.
- All `comic`/`reason` text in English.
- If the input is empty, write `[]`.
- Base `problem/method/result` on the `summary`; if the abstract is thin, read
  the paper via its `abs_url`/`pdf_url` before writing (don't invent results).

Write the final comics only to `/tmp/headliner_comics.json`; keep the design plan and rendered previews as temporary review artifacts. Do not run build_site or git.
