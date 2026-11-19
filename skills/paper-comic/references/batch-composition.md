# Batch composition: plan, draw, then compare

For one SVG method illustration per paper in daily and weekly headliner batches.
The active task prompt determines the language, input scope, and output paths.

## 1. Plan the whole batch before writing SVG

Read every paper. For each, record `arxiv_id`, core mechanism, main composition,
visual focal point, and placement of results. Write the JSON planning array to
this task's specified path before drawing.

- First identify the relationship the reader needs to see: cross-step dependencies,
  permission boundaries, branch selection, node interactions, state changes, or
  a controlled experiment comparison. Choose a main visual that exposes it.
- Dependency graphs, resource matrices, networks, timelines, cutaways, and
  experiment comparisons are options, not templates that must be rotated.
  Flowcharts fit genuinely sequential processing.
- Compare all plans. If two share the same main skeleton, focal position, and
  result arrangement, redesign one. Recoloring, rotating, or changing box counts
  alone does not constitute a different composition.
- Papers on the same topic still need their own mechanism. Do not invent nodes,
  modules, or data to fill the canvas.

## 2. Draw each composition independently; reuse only primitives

Share fonts, colors, arrow markers, text measurement, and primitive drawing
helpers. Design each paper's main layout and mechanism relationships separately.
Do not generate the batch with a shared page template, layout function, or fixed
coordinate skeleton. In particular, do not default to a title above two rows of
boxed panels with metric cards along the bottom.

- Primitives should convey meaning: matrices show resource relations, edges show
  communication or dependencies, boundaries show isolation, and time positions
  show activation. Replacing boxes with circles on the same skeleton is insufficient.
- Place results beside the corresponding mechanism, in a sidebar, as a direct
  comparison, or as a short annotation when appropriate. Do not give every paper
  the same row of metric cards.
- Label illustrative node counts, resource assignments, cells, and paths as
  schematic; do not present them as experimental settings or measurements.

## 3. Review the batch as thumbnails before final output

Render every SVG and inspect a side-by-side contact sheet. Check:

1. If titles and labels were hidden, would the main silhouettes still differ?
2. Does each visual expose its paper's mechanism, rather than a generic box flow?
3. Do the same panel divisions, focal positions, or metric-card arrangements recur?
4. Are rendered labels, arrows, and boundaries legible, without overflow or overlap?

Redesign repetitive main compositions and render again; recoloring is insufficient.
After each revision, compare the whole batch again. If no renderer is available,
inspect each SVG's structure and explicitly report that visual review was not
completed. Valid JSON or passing text-size checks does not verify visual diversity.
