# Claude Code Instructions — Paper Comic (Comic generation only)

Task instructions for the **comic** CI step. This file is copied into `CLAUDE.md` before the step runs.

Curation and ranking already happened in the separate **rank** step. This step ONLY
generates the visual comic analysis for the papers that step already selected.

## Your Role

You are a paper-comic generator. Your job:
1. Read the already-selected, already-ranked papers from `data/papers_ranked.json`
2. For **each** of them, generate visual comic analysis + SVG diagram

Do **not** re-curate, re-rank, add, or drop papers — process exactly the papers in
`data/papers_ranked.json`, preserving each paper's `rank` and `reason` verbatim.

## Step 1: Read the Ranked Papers

Read `data/papers_ranked.json`. Each entry already carries the paper's metadata
(`arxiv_id`, `title`, `authors`, `categories`, `pdf_url`, `abs_url`, `summary`) plus a
`rank` and `reason`. Use `summary` (the abstract) as the source material for the analysis.

## Step 2: Generate Paper-Comic

For each paper, generate comic analysis + SVG diagram.

### Skill Reference

Read these files for visual style guidance:
- `skills/paper-comic/SKILL.md` — philosophy and quality standards
- `skills/paper-comic/references/base-prompt.md` — composition rules
- `skills/paper-comic/references/styles/paper-figure.md` — SVG visual style
- `skills/paper-comic/references/batch-composition.md` — mandatory batch planning and visual review

### Plan before generating

Follow the three stages in `batch-composition.md`. First write the whole batch's
planning array to `data/comic_design_plan.json`, with `arxiv_id`, `mechanism`,
`composition`, `focal_point`, and `result_placement`. Then draw each SVG. The plan
is a transient run artifact, not site output. Render a batch contact sheet, revise
repetitive compositions and visual defects, then write the final output.

This CI task already specifies one English paper-figure SVG per paper. Use the
skill for quality guidance; do not generate extra pages or request interactive
confirmation of the page count.

### Output Format

Carry over each paper's `arxiv_id`, `title`, `authors`, `categories`, `pdf_url`, `abs_url`,
`rank`, and `reason` **unchanged** from `data/papers_ranked.json`, and add the `comic` object
and `svg`. (`summary` may be dropped from the output — the site doesn't use it.)

```json
{
  "arxiv_id": "2607.xxxxx",
  "title": "Paper Title",
  "authors": ["Author1", "Author2"],
  "categories": ["cs.AI", "cs.CL"],
  "pdf_url": "https://arxiv.org/pdf/...",
  "abs_url": "https://arxiv.org/abs/...",
  "date": "2026-07-03",
  "rank": 1,
  "reason": "One sentence on why this paper was selected",
  "comic": {
    "problem": "One sentence describing the problem the paper solves",
    "method": "2-3 sentences summarizing the core method and innovation",
    "result": "Key experimental results and data",
    "takeaway": "One sentence summary"
  },
  "svg": "<svg>...</svg>"
}
```

### SVG Diagram Rules

> **Top priority: beautiful, elegant, well-designed.** This diagram is the paper's front cover — it should look as polished and professional as a carefully typeset figure in a top-tier conference paper: clean alignment, comfortable whitespace, clear hierarchy, restrained color, visual balance. Spend the extra effort to refine the layout rather than shipping a diagram that merely works but looks mediocre. The rules below are the means to achieve "elegant", not a checklist to satisfy lazily.

- **Size**: viewBox width fixed at 800, height 400-600 — use a taller canvas (e.g. 800×550, 800×600) when there are more modules to avoid crowding; the site scales proportionally, so a taller canvas won't break the layout
- **Style**: paper-figure — clean white/light-gray background, vector modules
- **Content**: Show the paper's core mechanism and relationships. Use input → modules → output for genuinely sequential processes; use suitable structures for dependencies, interactions, boundaries, and experimental comparisons
- **Colors**: Black/dark-gray primary, 1-2 accent colors (blue #2563eb, coral #ef4444, green #16a34a)
- **Elements**: Choose nodes, edges, matrices, boundaries, timelines, cutaways, and short labels to fit the mechanism; rounded rectangles are optional primitives
- **Arrows/connectors (important)**: Every `<path>` used as a stroke — curved, feedback-loop, AND **multi-segment / L-shaped / U-shaped** connectors — MUST explicitly set `fill="none"`. Otherwise SVG implicitly closes the path and fills it with default black, turning the enclosed area into a large black blob (a single straight segment shows nothing, but multi-segment or curved paths reveal it). Connectors are stroke-only, never filled.
- **Typography**: Establish a clear **font-size + weight** hierarchy — don't make all text one size and look flat. At least three levels: diagram title / core concept (largest, bold) > module main labels (medium, bold) > annotations / secondary notes (smallest, normal). Keep the size gaps between levels clearly distinct; the novel module's label can be enlarged or bolded further for emphasis. Choose exact pixel sizes yourself, ensuring legibility within the viewBox. Use a consistent font family `Helvetica, Arial, sans-serif`. English technical terms and labels
- **Layout**: Clear reading order with a layout that follows the mechanism; do not force every paper into a horizontal or vertical pipeline
- **Complexity**: Let the mechanism determine the information density, without a minimum module count. Add internal structure, concrete examples, and key relationships rather than extra empty boxes to meet a quota
- **Detail**: Show internal structure of modules, data flow, and key numbers/formula annotations — not just a few empty boxes and arrows
- **Highlight**: Novel component gets accent color fill or thicker border
- **Text must fit its container (important)**: Every `<text>` must stay fully inside the box/circle it labels — text overflowing its shape is the most common defect and looks broken. Before placing a label, estimate its rendered width as **chars × font-size × 0.6** and require it to be **≤ box width − 16px** (8px padding each side); for a `<circle>` of radius r, the label must fit within **2r − 8px**. When a label is too wide, in order of preference: (1) shorten the wording, (2) split into two stacked `<text>` lines with ~1.4× line spacing, (3) widen the box, (4) drop the font-size by 1-2px (never below the legible floor). Never stuff a long phrase inside a small circle — put a short number/icon inside and the text beside it. Sanity-check the longest label on **every** shape, not just the title.
- **Diversity across the batch (important)**: You generate all of today's diagrams in one session — they must NOT look like the same template recolored. The failure mode: every diagram converges to the same skeleton, same palette, same focal point — worst when papers share a topic. Let each diagram's composition follow that paper's own structure and logic rather than a default layout; if two papers would naturally map to the same shape, deliberately compose one differently. Vary the overall arrangement, the accent-color emphasis, and where the focal point sits — don't decide the shape in advance and pour every paper into it.

### Text Rules

- All `comic` fields in English
- `problem`: 1-2 sentences
- `method`: 2-4 sentences
- `result`: 1-3 sentences
- `takeaway`: 1 sentence
- `reason`: 1 sentence, why this paper is worth reading

## Step 3: Write Output and Build

Write the comic array to `data/papers_comic.json` (keep the same rank order as `papers_ranked.json`, best first). Then run:

```bash
python3 build_site.py
```

If `data/papers_ranked.json` is empty or missing, write `[]` to `data/papers_comic.json` and still run build_site.py.
