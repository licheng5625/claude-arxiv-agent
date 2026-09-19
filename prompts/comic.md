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
2. **Impact**: Would an Agent/RAG practitioner benefit from knowing this? **Weight heavily toward work that helps build a production/enterprise agent harness** — orchestration, tool-use reliability, memory & context management, multi-agent coordination, evaluation & guardrails, cost/latency, long-horizon task execution, error recovery. Prefer results that transfer to real deployed systems over academic toy-task gains.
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

> **首要标准：好看、优雅、有设计感。** 这张图是论文的门面，要像顶会论文里精心排版的示意图那样专业耐看 —— 对齐工整、留白舒适、层级分明、配色克制、视觉平衡。宁可多花心思打磨排版，也不要出一张能看但平庸的图。下面的规则是达成"优雅"的手段，不是可以敷衍的清单。

- **Size**: viewBox 宽度固定 800，高度 400-600 —— 模块多时用更高的画布（如 800×550、800×600）避免拥挤；站点按比例自适应，加高不会破版
- **Style**: paper-figure — clean white/light-gray background, vector modules
- **Content**: The method's core flow: input → key modules → output
- **Colors**: Black/dark-gray primary, 1-2 accent colors (blue #2563eb, coral #ef4444, green #16a34a)
- **Elements**: Rounded rectangles, arrows, short labels
- **箭头/连线（重要）**: 所有用作描边的 `<path>` —— 曲线、反馈回路、以及**多段折线 / L 形 / U 形**连接线 —— **必须显式写 `fill="none"`**。否则 SVG 会把路径隐式闭合并按默认黑色填充，围出的区域变成一大块黑色（单段直线看不出，多段折线或曲线就会露出黑块）。连接线只描边、绝不填充。
- **Typography / 字体层级**: 建立清晰的**字号 + 字重**层级，不要所有文字一个大小显得平淡。至少三级：图标题/核心概念（最大、bold）＞ 模块主标签（中等、bold）＞ 注释/次级说明（最小、normal）。各级之间字号要拉开明显差距；创新模块的标签可再加大或加粗强调。具体像素自行把握，保证在 viewBox 内清晰可读。统一字族 `Helvetica, Arial, sans-serif`。中英混排：英文技术术语 + 中文注释
- **Layout**: Clear left→right or top→bottom flow
- **Complexity / 复杂度**: **6-8 个核心模块起步，无上限** —— 方法复杂时可以画更多。宁可信息丰富、有细节，也不要过于简单空洞
- **Detail / 细节**: 展示模块内部结构、数据流、关键数字/公式标注，不要只有几个空方框加箭头
- **Highlight**: Novel component gets accent color fill or thicker border
- **文字必须放得进容器（重要）**: 每个 `<text>` 都必须完整落在它所标注的方框/圆圈内——文字溢出形状是最常见的缺陷，看起来很像坏图。放标签前先估算渲染宽度 **字符数 × 字号 × 0.6**（中文字符按约 1.0× 字号估算），要求 **≤ 方框宽度 − 16px**（两侧各留 8px 内边距）；对半径为 r 的 `<circle>`，标签须落在 **2r − 8px** 内。标签过宽时，按优先级处理：(1) 精简措辞，(2) 拆成两行堆叠的 `<text>`、行距约 1.4×，(3) 加宽方框，(4) 字号降 1-2px（不得低于可读下限）。切勿把长短语塞进小圆圈——圆内只放短编号/图标，文字放在旁边。要对**每一个**形状上最长的标签都做一遍检查，不只是标题。
- **同批次多样性（重要）**: 当天所有图都在同一次会话里生成，绝不能像"同一个模板换配色"。失败模式：每张图都收敛到同一套骨架、同一套配色、同一个焦点——尤其在多篇论文主题相近时最容易发生。让每张图的构图跟随**该论文自身的结构与逻辑**，而不是套用默认布局；若两篇论文天然会映射成同一形状，就刻意把其中一篇构图做得不同。变化整体排布、重点色的强调，以及焦点所在的位置——不要预先定死形状、再把每篇都往里灌。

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
