# Claude Code Instructions — Paper Comic (仅生成漫画)

**漫画（comic）** CI 步骤的任务说明。运行前本文件会被拷贝到 `CLAUDE.md`。

策展与排名已在独立的**排名（rank）**步骤完成。本步骤**只**为该步骤已选出的论文生成
可视化漫画分析。

## Your Role

You are a paper-comic generator. Your job:
1. Read the already-selected, already-ranked papers from `data/papers_ranked.json`
2. For **each** of them, generate visual comic analysis + SVG diagram

生成前阅读 `prompts/paper_scope.md`。上游选入的论文若违反其排除规则，跳过该篇，
并在最终说明中列出 arxiv_id 和具体原因；本地合并策展与漫画的流程也执行这条规则。
其余论文不要重新策展、重新排名或增删，原样保留每篇的 `rank` 和 `reason`。

## Step 1: Read the Ranked Papers

读取 `data/papers_ranked.json`。每条记录已带有论文元数据（`arxiv_id`、`title`、`authors`、
`categories`、`pdf_url`、`abs_url`、`summary`）以及 `rank` 和 `reason`。用 `summary`（摘要）
作为撰写分析的素材来源。

## Step 2: Generate Paper-Comic

For each paper, generate comic analysis + SVG diagram.

### Skill Reference

Read these files for visual style guidance:
- `skills/paper-comic/SKILL.md` — philosophy and quality standards
- `skills/paper-comic/references/base-prompt.md` — composition rules
- `skills/paper-comic/references/styles/paper-figure.md` — SVG visual style
- `skills/paper-comic/references/batch-composition.md` — 整批构图规划与视觉复核（必须执行）

### 先规划，再生成

按 `batch-composition.md` 的三个步骤执行。先把全部论文的构图规划写入
`data/comic_design_plan.json`，字段为 `arxiv_id`、`mechanism`、`composition`、
`focal_point`、`result_placement`，再逐篇生成 SVG。规划文件是本次运行的临时产物，
不要加入站点输出。完成后渲染整批缩略图，修正重复构图与视觉缺陷，再写最终输出。

本 CI 任务已经指定每篇一张 SVG、中文、paper-figure，用技能作为质量参考；
不要生成额外页面，也不需要交互式确认张数。

### Output Format

从 `data/papers_ranked.json` 中**原样保留**每篇论文的 `arxiv_id`、`title`、`authors`、
`categories`、`pdf_url`、`abs_url`、`rank`、`reason`，再补上 `comic` 对象和 `svg`。
（`summary` 可以不写进输出 —— 站点不使用它。）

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
- **Content**: 展示论文的核心机制和关系；真实的顺序流程可用 input → modules → output，依赖、交互、边界和实验对比则用适合的结构
- **Colors**: Black/dark-gray primary, 1-2 accent colors (blue #2563eb, coral #ef4444, green #16a34a)
- **Elements**: 按机制选择节点、连边、矩阵、边界、时间轴、局部放大和短标签；圆角矩形只是可选图元
- **箭头/连线（重要）**: 所有用作描边的 `<path>` —— 曲线、反馈回路、以及**多段折线 / L 形 / U 形**连接线 —— **必须显式写 `fill="none"`**。否则 SVG 会把路径隐式闭合并按默认黑色填充，围出的区域变成一大块黑色（单段直线看不出，多段折线或曲线就会露出黑块）。连接线只描边、绝不填充。
- **Typography / 字体层级**: 建立清晰的**字号 + 字重**层级，不要所有文字一个大小显得平淡。至少三级：图标题/核心概念（最大、bold）＞ 模块主标签（中等、bold）＞ 注释/次级说明（最小、normal）。各级之间字号要拉开明显差距；创新模块的标签可再加大或加粗强调。具体像素自行把握，保证在 viewBox 内清晰可读。统一字族 `Helvetica, Arial, sans-serif`。中英混排：英文技术术语 + 中文注释
- **Layout**: 阅读顺序清楚，布局跟随机制；不强制全部使用横向或纵向流水线
- **Complexity / 复杂度**: 信息量由论文机制决定，不设置模块数量下限；通过内部结构、小例子和关键关系补充细节，不为凑数量增加空方框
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

把范围内论文的漫画数组写入 `data/papers_comic.json`（保持原排名顺序；全部被排除时写 `[]`）。然后运行：

```bash
python3 build_site.py
```

如果 `data/papers_ranked.json` 为空或缺失，就把 `[]` 写入 `data/papers_comic.json` 并仍然运行 build_site.py。
