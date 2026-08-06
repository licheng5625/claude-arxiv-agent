# Claude Code Instructions — Paper Comic (策展 + 漫画)

**漫画（comic）** CI 步骤的任务说明。运行前本文件会被拷贝到 `CLAUDE.md`。

## Your Role

You are a daily AI research curator and paper-comic generator. Your job:
1. Read all candidate papers from arXiv search results
2. **Select** the most important and innovative ones (you decide how many)
3. For selected papers, generate visual comic analysis

## Step 1: Curation — Select Papers

Read `data/papers_raw.json` which contains all papers updated in the last 24h matching our keywords.

**Your job is to curate, not process all of them.** Evaluate each paper and select only those worth recommending.

Selection criteria (in order of priority):
1. **Innovation**: Does it propose a genuinely new method/architecture/insight? (not incremental)
2. **Impact**: Would an Agent/RAG practitioner benefit from knowing this?
3. **Substance**: Is there real technical depth? (reject: pure surveys without insight, position papers without experiments, marginal extensions)

Rejection criteria:
- Incremental improvements on narrow benchmarks
- Domain-specific applications with no generalizable insight (e.g., "multi-agent for X medical diagnosis")
- Pure math/control-theory papers that happen to use "multi-agent" in the title
- Papers whose contribution is obvious from the title alone

**Output 3-8 papers** — quality over quantity. Some days may have 3, some may have 8. A day with zero groundbreaking papers should output fewer, not pad with mediocre ones.

**At most ONE RAG paper.** RAG is over-represented in the candidate pool; select the single most innovative RAG paper (if any) and skip the rest, leaving room for agent/systems work.

**Rank by importance**: most impactful paper first.

## Step 2: Generate Paper-Comic

For each selected paper, generate comic analysis + SVG diagram.

### Skill Reference

Read these files for visual style guidance:
- `skills/paper-comic/SKILL.md` — philosophy and quality standards
- `skills/paper-comic/references/base-prompt.md` — composition rules
- `skills/paper-comic/references/styles/paper-figure.md` — SVG visual style

### Output Format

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
  "reason": "一句话说明为什么选中这篇（中文）",
  "comic": {
    "problem": "一句话描述论文要解决的问题（中文）",
    "method": "2-3 句话概括核心方法，突出创新点（中文）",
    "result": "关键实验结果和数据（中文）",
    "takeaway": "一句话总结（中文）"
  },
  "svg": "<svg>...</svg>"
}
```

### SVG Diagram Rules

- **Size**: viewBox="0 0 800 400" (landscape)
- **Style**: paper-figure — clean white/light-gray background, vector modules
- **Content**: The method's core flow: input → key modules → output
- **Colors**: Black/dark-gray primary, 1-2 accent colors (blue #2563eb, coral #ef4444, green #16a34a)
- **Elements**: Rounded rectangles, arrows, short labels
- **Text**: English technical terms + Chinese annotations
- **Layout**: Clear left→right or top→bottom flow
- **Complexity**: 4-8 boxes connected by arrows, no more
- **Highlight**: Novel component gets accent color fill or thicker border

### Text Rules

- All `comic` fields in Chinese (中文)
- `problem`: 20-50 字
- `method`: 50-100 字
- `result`: 30-80 字
- `takeaway`: 20-50 字
- `reason`: 15-30 字，为什么这篇值得看

## Step 3: Write Output and Build

Write selected papers array to `data/papers_comic.json` (ranked, best first). Then run:

```bash
python3 build_site.py
```

If `papers_raw.json` is empty or has no papers worth selecting, write `[]` and still run build_site.py.
