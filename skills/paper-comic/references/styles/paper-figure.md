# paper-figure — Academic Figure Style

Like a redesigned top-venue paper Figure: professional, clear, high information density, but better suited for communication than the original.

## Mood

- Like method overview figures in NeurIPS / ICLR / Nature / Science papers
- Not a blueprint, not a poster, not a comic
- Goal: reader understands the core method within 30 seconds

## Visual Specification

### Canvas
- White or very light gray background
- README hero image prefers landscape 16:9 or 4:3
- Mechanism detail diagrams may use portrait 2:3

### Elements
- Clean vector-feel modules: rounded rectangles, matrix cells, token sequences, grouping boxes, numbered steps
- Arrows precise and directional; main path thicker than auxiliary paths
- May include small heatmaps, curves, result thumbnails, module stacking, comparison paths

### Text
- Sans-serif font, like short labels in paper figures
- Annotations must be short: module names, variable names, key operations, 1-line explanation
- Language follows user confirmation: English / Chinese / Bilingual

### Color
- Black/dark-gray primary
- Only 1-2 accent colors, e.g., blue + orange, teal + purple
- Accent color for core contributions, key paths, or comparisons — not decoration

## Generation Principles

- May reference the original paper's framework figure concept, but must reorganize information — never replicate the original
- Overview diagrams must cover input, core modules, output, and key contributions
- Detail diagrams must clearly decompose one mechanism — don't cram everything into one page
- Results diagrams show only the most compelling single result, not a full experiment table

## Forbidden

- No blue-background white-line engineering blueprint style
- No 3D rendering
- No long text paragraphs for explanation
- No copying the original paper figure layout
- No PPT cover or marketing poster aesthetic
