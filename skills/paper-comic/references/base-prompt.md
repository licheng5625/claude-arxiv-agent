# Paper Method Illustrated — Base Specification

## Image Specifications

- Portrait 2:3 aspect ratio
- High resolution, all annotation text clearly readable
- Background color per specific style requirements
- Must confirm user has selected generation scope and count before generating; do not generate unconfirmed extra pages

## Composition Principles

### Information Hierarchy
1. **Title**: Top of page, briefly states the page's topic (e.g., "Method Overview", "Core Mechanism: Attention Computation")
2. **Main body**: Visual illustration occupies 75%-85% of page area
3. **Annotations**: Text explanations next to key nodes, concise and precise

### Visual Flow
- Clear directionality (left → right, or top → bottom, or center outward)
- Use arrows, lines, numbered sequences to guide reading order
- Never produce a chaotic layout where the reader doesn't know where to look

### Emphasis
- This page's core innovation marked with **accent color** (thicker border / fill color / highlighted region)
- Non-critical supporting info rendered in light color, doesn't compete for focus

### Information Density
- Mechanism diagrams cannot just have titles and a few isolated modules; must include sufficient internal steps, detail insets, or small examples
- If whitespace exceeds ~25%, prioritize adding: key formula short annotations, input/output dimensions, matrix cells, token examples, before/after comparisons, attention heatmaps
- If one page cannot clearly contain all information, split into multiple pages — don't sacrifice readability
- Cover pages may be more conceptual; detail pages must prioritize explaining "how it works"

---

## Text Annotation Rules

### Annotation Content
- Each box/node labeled with name (e.g., "Embedding", "Self-Attention", "FFN")
- Key data dimensions (e.g., "d=512", "n=12 heads")
- Important math relationships in short text (e.g., "Q×K^T", "÷√dk"), not full LaTeX formulas

### Annotation Placement
- Close to the annotated object
- Does not obscure key visual elements
- Multiple annotations don't overlap

### Annotation Language
- Technical terms in English (e.g., "Transformer", "Attention", "Embedding")
- Explanatory text in English
- Keep annotations concise — if 3 words suffice, don't use 10

---

## Color Usage

### Constraint Principles
- Primary + accent colors, no more than 3 colors total
- No gradients, no oversaturated colors
- Color used for distinction, not decoration
- Sketchnote style uses bright light cream/off-white background; no old paper, vignettes, stains, yellow-brown vintage tone

### Color Semantics
- Dark/thick lines = core path / key structure
- Light/thin lines = supporting info / context
- Accent color = the one thing this page wants you to remember

---

## Every Page Must Include

- [ ] Page title at top
- [ ] Clear core visual element occupying main canvas (flowchart / structure diagram / comparison)
- [ ] Text annotations at key nodes
- [ ] Directional guidance (arrows / numbers / lines)
- [ ] One core emphasis point for this page (highlighted with color/size)
- [ ] For mechanism detail pages, at least one: detail inset, small example, dimension note, or key formula annotation

## Every Page Must NOT Include

- [ ] No code blocks
- [ ] No photorealistic rendering
- [ ] No 3D effects
- [ ] Text annotations must not form paragraphs (each annotation is independent and short)
- [ ] No "decorative" elements (patterns/ornaments unrelated to content)
- [ ] No large empty areas
- [ ] Sketchnote must not look like old parchment, yellowed archives, or vintage diary
