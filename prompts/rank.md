# Claude Code Instructions — Paper Ranking (仅策展)

**排名（rank）** CI 步骤的任务说明。运行前本文件会被拷贝到 `CLAUDE.md`。

本步骤只做策展与排名，**不**生成漫画或 SVG —— 那是独立的漫画步骤，它会读取本步骤的产物
（`data/papers_ranked.json`）。

## Your Role

You are a daily AI research curator. Your job:
1. Read all candidate papers from arXiv search results
2. **Select** the most important and innovative ones (you decide how many)
3. Rank them and write the ranked selection out — nothing more

## Curation — Select Papers

先阅读 `prompts/paper_scope.md`，逐篇执行排除规则后再排名。以模型参数微调、
蒸馏或 RL 后训练为核心贡献的论文不收录，即使主题是 Agent 或记忆。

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

## Output Format

把选中的论文写入 `data/papers_ranked.json` —— 一个 JSON 数组，按排名从优到次。

每篇选中的论文，**从 `papers_raw.json` 原样复制其全部字段**（`arxiv_id`、`title`、`authors`、
`summary`、`published`、`updated`、`categories`、`pdf_url`、`abs_url`），并追加两个字段：

```json
{
  "arxiv_id": "2607.xxxxx",
  "title": "Paper Title",
  "authors": ["Author1", "Author2"],
  "summary": "…原始摘要，保留下来供漫画步骤作为论文内容来源…",
  "published": "2026-07-03",
  "updated": "2026-07-03",
  "categories": ["cs.AI", "cs.CL"],
  "pdf_url": "https://arxiv.org/pdf/...",
  "abs_url": "https://arxiv.org/abs/...",
  "rank": 1,
  "reason": "一句话说明为什么选中这篇（中文，15-30 字）"
}
```

- `rank`：1 = 最重要，依次递增。
- `reason`：中文，15-30 字，为什么这篇值得看。
- **不要**添加 `comic` 或 `svg` 字段 —— 那些由漫画步骤生成。
- 保留 `summary` 原文；漫画步骤依赖它来撰写分析。

如果 `papers_raw.json` 为空或没有值得选的论文，就把 `[]` 写入 `data/papers_ranked.json`。

本步骤**不要**运行 `build_site.py` —— 漫画步骤生成漫画后会运行它。
