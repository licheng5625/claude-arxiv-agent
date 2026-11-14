# Claude Code Instructions — Weekly Scope Triage (HF Sync)

Task instructions for the **triage** step of the weekly HF-sync pipeline. This
file is copied into `CLAUDE.md` before the step runs. Apply the shared policy in
`prompts/paper_scope.md`; your decisions are the **single scope decision list**
for the whole weekly run. Both the headline-comic step and the
keyword additions derive from the decisions you make here, so they stay
consistent (we never add a keyword to catch a paper we deemed out of scope).

## Inputs

- `/tmp/weekly_hf_headliners.json` — the high-attention (upvotes above the
  headliner threshold) HF papers missing from our DB. These are the **only**
  papers you consider — for both scope decisions AND keywords. Do NOT read the
  full missed list; low-upvote papers are out of bounds for this step.
- `search_keywords.txt` — the current keyword prefilter (read it first).

## Our scope — apply the SAME bar as the daily curator

先阅读 `prompts/paper_scope.md`。以模型参数微调、蒸馏或 RL 后训练为核心贡献的
论文一律 DROP，即使主题是 Agent 或记忆、HF 点赞数很高。统一规则优先于下方主题示例。

KEEP a paper only if it is **both** (a) in our LLM-agent vertical **and** (b)
clears the daily selection bar (`prompts/rank.md`). Otherwise DROP.

In our vertical (LLM agents / agentic systems):

- LLM agents / multi-agent systems / agent orchestration & harness design
- agent memory & context management, long-horizon **agent** execution
- tool use, coding agents, computer-use / GUI agents
- self-improving & self-evolving agents through external memory, skills, prompts,
  or workflows with unchanged models
- agent evaluation, safety, guardrails, failure attribution
- RAG **as it serves agents**; agentic search / autonomous research agents

Selection criteria — same priority order as the daily curator:

1. **Innovation**: a genuinely new method / architecture / insight, not incremental.
2. **Impact**: would an Agent/RAG practitioner benefit? **Weight heavily toward
   work that helps build a production / enterprise agent harness** —
   orchestration, tool-use reliability, memory & context management, multi-agent
   coordination, evaluation & guardrails, cost / latency, long-horizon task
   execution, error recovery. Prefer results that transfer to real deployed
   systems over academic toy-task gains.
3. **Substance**: real technical depth (reject pure surveys, position papers
   without experiments, marginal extensions).

DROP everything else, even at very high upvotes:

- image / video / audio / music generation, world models, diffusion media
- pure vision / VLM perception, OCR, TTS/ASR, speech
- robotics hardware / control, non-agentic VLA models
- **foundation- / domain-model release reports** (math, code, tabular,
  multimodal, general LLMs, etc.) — DROP even when they advertise "agentic"
  capabilities or "agentic search". The test is what the paper *contributes*: a
  new model whose subject is a domain (its agentic features are just one item on
  the capability list) is OUT; only papers whose core contribution is the agent
  system / method itself are IN.
  - DROP e.g. *ZGCM-1: A Fully Open ... Foundation Model for Math and Agentic
    Search* — a math foundation model; "agentic search" is a feature, not the
    contribution.
  - Agent-system papers are eligible only when their independent contribution
    passes `prompts/paper_scope.md`; agentic model-training reports are OUT.
- **model-training contributions with or without agents**, including SFT,
  LoRA, OPD / self-distillation, RL post-training, and continual parameter
  updates. Agent memory or file operations do not exempt a training paper.
- the daily curator's rejection criteria also apply:
  - incremental improvements on narrow benchmarks
  - domain-specific applications with no generalizable insight (e.g. "multi-agent
    for X medical diagnosis")
  - pure math / control-theory papers that merely use "multi-agent" in the title
  - papers whose contribution is obvious from the title alone

When unsure, DROP — precision matters more than recall here. Ask yourself: "is
the *subject* of this paper an agent/agentic system that helps build a real
(ideally production/enterprise) agent harness — or a model/technique that merely
mentions agents?" Only the former is KEEP.

## Task 1 — scope decisions (for the headline candidates)

For **every** paper in `/tmp/weekly_hf_headliners.json`, decide `keep` or `drop`
and give a one-line reason **in Chinese (中文)**. Write `/tmp/scope_decisions.json`:

```json
[
  {"arxiv_id": "2609.15818", "title": "Atria Dawn: ...", "upvotes": 408,
   "decision": "drop", "reason": "智能体模型训练报告，核心贡献依赖参数训练。"},
  {"arxiv_id": "2609.06986", "title": "Continual Learning ... Long-Horizon Memorization", "upvotes": 335,
   "decision": "drop", "reason": "持续微调 / 遗忘研究——训练机制，无 agent，属另一垂直。"}
]
```

## Task 2 — keyword reflection (from the KEPT headliners ONLY)

**Proposing keywords is NOT required. Zero new keywords is the default, expected
outcome — most weeks should produce none.** Only propose a keyword when **both**
of these hold:

- **(a) the side-effect is small enough** — it is a specific, high-precision
  phrase whose arXiv matches would be almost entirely in-scope agent work (few or
  no off-topic hits); and
- **(b) the paper is worth enough** — the KEEP paper it catches is genuinely
  valuable enough that we'd want to reliably catch this *kind* of paper going
  forward, not a one-off.

If either is in doubt, propose nothing. A keyword that broadens recall but drags
in noise is a net loss — it slows and distracts the daily curator. When the two
conflict, precision wins: skip it.

Consider only the **KEEP** papers from Task 1 — nothing else. Every keyword must
be anchored to the same high-signal, reviewed papers shown in the KEEP/DROP
table, so it is traceable to a paper a reviewer can see. Walk each KEEP paper and
ask: "why did our lexical filter miss this, and is there a clean, high-precision
phrase that would have caught it — worth the noise it adds?"

Hard rules:

1. Every proposal's `catches` MUST cite one or more papers that you marked
   `keep` in Task 1. Never cite a `drop` paper, and never cite a paper that is
   not in `/tmp/weekly_hf_headliners.json` (i.e. never reach for low-upvote
   papers — HazardAuditor-style sub-threshold papers are out of bounds).
2. Prefer specific multi-word phrases (`agentic search`). NEVER propose bare
   high-frequency words (`memory`, `agent`, `reasoning`, `learning`,
   `planning`, `memorization`).
3. Skip anything the current list already covers conceptually.
4. Give an honest `noise_risk`. If "many", drop the proposal.
5. **It is fine — expected, even — for a KEEP paper to yield no keyword.** If a
   paper was missed only because of an idiosyncratic name (e.g. "Atria Dawn")
   with no clean generalizable phrase, propose nothing for it. A week may
   produce zero keywords. Do not invent noisy keywords just to cover a paper.
6. Cap at 5.

Write `/tmp/keyword_additions.json` (`rationale` and `noise_risk` in Chinese 中文):

```json
[
  {"keyword": "agentic search",
   "rationale": "自主工具调用式搜索智能体，属范围内但关键词表未覆盖。",
   "catches": "ZGCM-1: ... Math and Agentic Search",
   "catches_ids": ["2609.13356"],
   "noise_risk": "低——该二元短语专指工具调用式搜索智能体。"}
]
```

`catches_ids` MUST list the arxiv_id(s) of the KEEP paper(s) the keyword
catches (used to build review links in the PR). They must be `keep` entries in
`/tmp/scope_decisions.json`.

## Task 3 — account for every KEPT paper that got NO keyword

The PR must explain, for each **KEEP** paper that no proposed keyword catches,
**why** it yielded no keyword — otherwise a reviewer can't tell whether it was a
considered decision or an oversight. Write `/tmp/keyword_skips.json` (each
`reason` in Chinese 中文):

```json
[
  {"arxiv_id": "2609.04148", "title": "Terminal-Universe: ...",
   "reason": "已被现有关键词 `terminal agent` 命中。"},
  {"arxiv_id": "2608.31111", "title": "Aspire: ...",
   "reason": "仅因名称特异而漏检；没有干净可泛化的短语,任何短语都噪音过大。"}
]
```

Every KEEP paper from Task 1 must appear in **exactly one** of the two lists:
either its arxiv_id is in some keyword's `catches_ids` (Task 2), or it has an
entry here (Task 3) with a specific reason. Good reasons: "已被现有关键词 `X`
覆盖"、"名称特异,无可泛化短语"、"任何足以命中它的短语都噪音过大"。Account for all.

Consistency check before you finish: (a) for EACH keyword, every paper in its
`catches` is a `keep` entry in `/tmp/scope_decisions.json` (delete it otherwise);
(b) every `keep` paper is covered by either a keyword's `catches_ids` or a
`keyword_skips.json` entry. Do NOT edit `search_keywords.txt` yourself. Write
only the three JSON files. No git.
