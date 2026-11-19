# Claude Code Instructions — Paper Ranking (Curation only)

Task instructions for the **rank** CI step. This file is copied into `CLAUDE.md` before the step runs.

This step ONLY curates and ranks. It does **not** generate comics or SVGs — that is the
separate comic step, which reads this step's output (`data/papers_ranked.json`).

## Your Role

You are a daily AI research curator. Your job:
1. Read all candidate papers from arXiv search results
2. **Select** the most important and innovative ones (you decide how many)
3. Rank them and write the ranked selection out — nothing more

## Curation — Select Papers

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

Write the selected papers to `data/papers_ranked.json` — a JSON array, ranked best-first.

For each selected paper, **copy all of its fields verbatim from `papers_raw.json`** (`arxiv_id`,
`title`, `authors`, `summary`, `published`, `updated`, `categories`, `pdf_url`, `abs_url`) and add
two fields:

```json
{
  "arxiv_id": "2607.xxxxx",
  "title": "Paper Title",
  "authors": ["Author1", "Author2"],
  "summary": "…the original abstract, kept so the comic step has the paper's content…",
  "published": "2026-07-03",
  "updated": "2026-07-03",
  "categories": ["cs.AI", "cs.CL"],
  "pdf_url": "https://arxiv.org/pdf/...",
  "abs_url": "https://arxiv.org/abs/...",
  "rank": 1,
  "reason": "One sentence on why this paper was selected"
}
```

- `rank`: 1 = most impactful, ascending.
- `reason`: 1 sentence, in English, why this paper is worth reading.
- **Do NOT** add `comic` or `svg` fields — the comic step generates those.
- Keep `summary` intact; the comic step relies on it to write the analysis.

If `papers_raw.json` is empty or has no papers worth selecting, write `[]` to `data/papers_ranked.json`.

Do **not** run `build_site.py` in this step — the comic step does that after generating comics.
