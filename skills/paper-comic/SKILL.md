---
name: paper-comic
description: |
  Paper method illustration — visually explain what a paper does and how it works.
  Automatically analyzes the core method of a paper, recommends cover/overview/mechanism diagrams,
  and generates after user confirms scope, count, language, and style.
  Supports sketchnote and paper-figure styles.
---

# Paper Method Illustrated

Visually explain a paper's core method with clear diagrams.

## Key Differentiators

| | Traditional paper-comic | baoyu-article-illustrator | **Us: Method Illustrated** |
|---|---|---|---|
| Focus | Covers everything lightly | Decorative images for articles | **Only method details** |
| Depth | One page covers many topics → shallow | One image per paragraph → medium | **One image explains one mechanism → deep** |
| Pages | Fixed 10 pages | 5-20 based on density | **Recommend cover/overview/detail combo, user confirms, generate 1-10** |
| Priority | Background + storytelling | Beautify article layout | **Visualize "how it works"** |

## Quick Start

```bash
/paper-comic /path/to/paper.pdf
/paper-comic https://arxiv.org/abs/2512.xxxxx
/paper-comic /path/to/paper.pdf --style sketchnote
/paper-comic /path/to/paper.pdf --style paper-figure --language English --pages 1
```

---

## Image Generation: Auto-Detection

No hardcoded APIs. Auto-detects at runtime:

| Environment | Auto-uses |
|------|---------|
| **Codex** | Built-in `imagegen` skill |
| **Claude Code** | Installed image-gen skill (e.g., baoyu-image-gen) |
| **Cursor/Other** | Auto-detect → prompts to install if missing |

**Never hardcode any API key, token, or endpoint in SKILL.md.**

---

## Core Philosophy

### We Only Draw Three Things

1. **Method Flow** — Input → Processing → Output, how the method actually works
2. **Core Mechanism** — The most innovative part, opened up to show internal structure
3. **Key Results** — Only the most important experimental results, no filler data

### We Don't Draw

- Related work/background (that's for text analysis)
- Abstract "inspiration sources" (zero-information images = waste)
- Things text can explain clearly (one sentence is enough, no need to draw)
- The Nth ablation study bar chart

### Standard for Every Diagram

> Can someone who has never read the paper understand this mechanism just by looking at this diagram + its annotations?

Yes → Pass. No → Split into two diagrams, or add more annotations.

---

## Pre-Generation Confirmation Required

**Do not generate images directly by default.** Read the paper first, provide recommendations, then confirm with user.

Skip confirmation only when the user has already given a sufficiently complete intent, e.g.:
- "Generate one English paper-figure method overview"
- "Generate 4: cover, overview, two mechanism details, English paper-figure"
- "Generate all your recommendations, English, sketchnote"

If the user only provided a paper link, only mentioned a style (like "sketchnote"), or only said "generate illustrations", confirmation is still required because **style ≠ scope/count authorization**.

Confirmation must cover:

1. **Language**: English / Chinese / Bilingual
2. **Scope**: Cover only, method overview only, or overview + mechanism details + results
3. **Recommended count**: Based on paper complexity with reasoning, e.g., "I recommend 6 because this paper has an overall architecture, two core attention mechanisms, encoder/decoder structure, and key experimental results"
4. **Visual style**: `sketchnote` or `paper-figure`
5. **Use case**: README/article cover/presentation/paper reading notes (determines aspect ratio and text density)

Confirmation example:

> After reading, I recommend 6 diagrams: 1 cover, 1 method overview, 3 mechanism details, 1 key results. Alternatively: just 1 overview, or expand to 8 for finer detail. Which scope do you prefer? Language: English/Chinese/bilingual? Style: sketchnote or paper-figure?

If the user doesn't respond, do not proceed with generation.

---

## Two Visual Styles

| Style | Visual Effect | Best For | Characteristics |
|------|---------|----------|------|
| **sketchnote** (default) | Warm research-note style | Explaining what a paper does, video promotion, knowledge sharing | Neat but human, allows small symbols, metaphors, visual anchors for instant understanding |
| **paper-figure** | Academic figure style | README hero image, paper analysis articles, method overview, technical showcase | Like a top-venue paper's overview figure, but more complete, more polished, better for communication |

Default recommendation: **sketchnote**. When the user wants "professional like a paper Figure", "method framework diagram", "technical architecture", or "impressive README hero image", recommend **paper-figure**.

### sketchnote Style Specification

- Bright warm light cream background (approx #FFF8EA / #FAF4E6), like clean handwritten notes or lecture handouts
- No kraft paper, old parchment, vignettes, stains, yellowed edges, or aging textures
- Primary: black hand-drawn lines + text with ink thickness variation
- Emphasis on key concepts with fresh colored-pencil/marker feel (deep blue/coral red/olive green/soft yellow), light and clear but not oversaturated
- Arrows and connectors have hand-drawn imperfection
- Text is handwritten style (English: sketch/casual font; keep readable)
- Overall: bright, warm, information-rich research handout — not vintage notes, not childish comics
- May include small comprehension aids: magnifying glass, asterisk, sticky note, circle annotation, hand-drawn lightbulb, simplified icons
- Fun elements must serve understanding, never overshadow the method diagram
- Main diagram should occupy 75%-85% of the canvas; avoid large empty areas; if whitespace is obvious, prioritize adding detail insets, small examples, dimension annotations, or comparison notes
- Each page has "handwritten" page number in bottom-right

### paper-figure Style Specification

- White or very light gray background, like NeurIPS / Nature / Science paper method overview figures
- Clean vector-feel modules: rounded rectangles, matrix cells, flow arrows, grouping boxes, numbered steps
- Restrained but modern palette: black/dark-gray primary, 1-2 accent colors (blue, teal, orange, or purple — pick one to two)
- Structure clearer than the original paper figure: preserve core mechanism, reorganize layout, avoid copying the original
- May include small result indicators, matrix heatmaps, token sequences, module stacking, comparison paths
- Annotations like short labels in paper figure captions: precise, short, professional
- Landscape 16:9, 4:3 or portrait 2:3; README hero image prefers landscape/wide

---

## Workflow

### Step 1: Analyze Paper → Extract "Illustratable Content"

After reading the paper, list all content points, then **keep only what needs illustration**:

**Must illustrate (1-2 pages each):**
- Overall method flow/architecture (input → modules → output)
- Each core innovative mechanism (opened up to show internals)
- Most compelling experimental result

**Optional illustration (add only if method is complex):**
- Method variants/extensions
- Key data processing pipeline
- Visual comparison with baselines

**Don't illustrate:**
- Related work (mention in one sentence of text)
- Multiple similar ablation experiments
- Background knowledge introduction

### Step 2: Provide Recommendation and Confirm

Output a brief recommendation first, do not generate immediately:

```markdown
I recommend generating 6 diagrams:
1. Cover: one-sentence contribution + visual anchor
2. Method overview: explain overall input, core modules, output
3. Core mechanism A: open up the most important innovation
4. Core mechanism B: explain key aspect of training/inference/data flow
5. Core mechanism C: clarify easily misunderstood internal details
6. Key results: one diagram showing why it works

Alternatives:
- Just 1 overview diagram
- 3 diagrams: overview + 2 core mechanisms
- Expand to 8-10 for finer detail on each mechanism

Please confirm:
- Language: English / Chinese / Bilingual
- Style: sketchnote / paper-figure
- Scope: cover/overview only, or all recommended diagrams?
```

If the user doesn't respond, do not proceed with generation.

### Step 3: Determine Page Count

Based on paper complexity, AI **recommends** only — user makes final decision:

| Paper Complexity | Recommended Pages | Content Allocation |
|-----------|---------|---------|
| Cover/promotional | 1 page | One cover or high-level overview explaining what the paper does |
| Quick understanding | 2-3 pages | Overview + core mechanism + results |
| Medium (2 core methods) | 4-6 pages | Cover/overview + 2-3 mechanisms + key results |
| Complex (3+ core methods) | 6-10 pages | Cover/overview + one page per mechanism + comparison/results |

**Rule**: Minimum 1 page, maximum 10 pages. Less is more — 1 clear overview diagram beats 10 confusing ones.

### Step 4: Write Detailed Content Description for Each Page

Not "generation prompts" — first describe in natural language **what exactly this page needs to convey**:

```
Page 3: Internal Structure of Multi-Head Attention

This page must explain: how Q, K, V are computed and how they interact.

Layout (left to right):
- Left: input x, a vector representation
- Upper middle: three lines to three boxes (Linear_Q, Linear_K, Linear_V)
- Three boxes produce Q, K, V matrices respectively
- Central area: Q and K dot product → divide by √dk → softmax → attention weights
- Weights multiply V → output
- Right: multiple such "heads" in parallel, concatenated at the end

Key annotations:
- Each box labeled with operation and dimensions (e.g., "Linear_Q: x→Q(d×dk)")
- Q×K^T computation shown as visual matrix multiplication (small grid)
- Post-softmax weights shown with color intensity (darker = more attention)
```

**Requirement**: Description must be specific enough to say "this arrow goes from here to there, this box contains this text."

Also check information density per page:
- If only a title + few isolated modules → too sparse, must add mechanism examples, detail insets, I/O dimensions, or key comparisons
- If content exceeds one page's readable capacity → split into two pages
- Cover may be more conceptual; mechanism detail pages must prioritize explaining "how it works"

### Step 5: Generate Images

Auto-select image generation backend based on current environment. Create prompt file for each page → generate with structured prompt.

**Structured prompt format** (reference, not copy from baoyu):
```
[Type] Flow decomposition diagram
[Style] sketchnote
[Language] English
[Topic] Internal structure of multi-head attention
[Visual Structure]
- Horizontal layout, 5 regions left to right
- Each region separated by dashed border
- Key paths connected with bold arrows

[Text Annotations]
1. Input: x ∈ R^(n×d)
2. Q = xW_Q ... (complete annotations)
...

[Color Constraints]
- Background: bright light cream, no yellowing
- Primary: black hand-drawn lines
- Accent: deep blue/coral red/olive green/soft yellow, used sparingly
- Other: keep fresh handout feel, avoid dark vintage tones

[Forbidden]
- No code blocks
- No photorealistic rendering
- No 3D effects
- Do not generate pages the user hasn't confirmed
- No old parchment, vignettes, stains, heavy paper texture, yellow-brown vintage tone
- No large empty areas; main diagram occupies 75%-85% of canvas
```

### Step 6: Output

Generate `[topic]-illustrated.md`:

```markdown
# [Paper Title] — Illustrated

## Paper Info
- Paper: [link]
- Style: sketchnote
- Pages: 6

## Cover
![Cover](00-cover.png)
**One-liner**: [What the paper does, why it matters]

## Page 1: Method Overview
![Method Flow](01-method-overview.png)
**Explanation**: Complete flow from input to output. Key insight at step X — this is the paper's innovation.

## Page 2: Core Mechanism A — [Name]
![Core Mechanism A](02-mechanism-a.png)
**Explanation**: This mechanism solves XX problem. Specifically... The key design choice is...

[Repeat...]

## Summary: 3 Core Takeaways
1. [Takeaway 1]
2. [Takeaway 2]
3. [Takeaway 3]
```

---

## Quality Standards

### Good Illustrations
- One glance tells you what the diagram is about
- Annotations are precise, concise, not verbose
- Flow arrows are clear with definite "from here to there"
- Key parts visually emphasized with color/size
- Understandable without reading the original paper

### Bad Illustrations
- Information overload, trying to draw everything
- Too much text, diagram becomes decoration
- Unclear flow, don't know where to look first
- Drew something but didn't explain it — architecture diagram without key annotations
- Identical to paper's Figure 1 — what's the point then

---

## Reference Files

- `references/base-prompt.md` — Base specification for illustration generation (structure, text, color)
- `references/styles/sketchnote.md` — Warm research-note style
- `references/styles/paper-figure.md` — Academic figure style
