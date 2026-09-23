# Claude Code Instructions — Paper Comic Agent

> ⚠️ **本文件是运行时插槽，不是真正的指令来源。**
>
> Claude Code 每次启动都会自动加载 `CLAUDE.md`。为了让每个 CI 步骤的指令互相隔离
> （漫画步骤不能看到榜单任务，反之亦然），每个步骤在运行 Claude 前都会用自己的任务
> 提示词**覆盖本文件**：
>
> - 排名步骤：  `cp prompts/rank.md CLAUDE.md`
> - 漫画步骤：  `cp prompts/comic.md CLAUDE.md`
> - 榜单步骤：  `cp prompts/shortlist.md CLAUDE.md`
>
> 真正的指令请编辑 [`prompts/rank.md`](prompts/rank.md)、[`prompts/comic.md`](prompts/comic.md) 和
> [`prompts/shortlist.md`](prompts/shortlist.md)，**不要改这里**。这里提交的内容只是占位；
> CI 会按步骤替换它，并在之后通过 `git checkout -- CLAUDE.md` 恢复。

## 流程概览

1. `search.py` → `data/papers_raw.json`（关键词匹配的候选论文）
2. **排名步骤** —— 策展 + 排名 3-8 篇 → `data/papers_ranked.json`（元数据 + rank + reason，无漫画/SVG）
3. **漫画步骤** —— 为排名后的论文生成漫画 → `data/papers_comic.json`
4. **榜单步骤** —— 挑选约 10 篇 runners-up → `data/papers_shortlist.json`
5. `build_site.py` → `site/papers/index.json` + `site/papers/shortlist.json`
