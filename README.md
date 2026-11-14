# claude-arxiv-agent

每日自动搜索 arXiv Agent & RAG 方向论文，用 Claude Code 生成 paper-comic 风格可视化解读，发布到 GitHub Pages。

## 收录范围

关注可用于冻结模型的 Agent 系统：编排、工具、外部记忆、上下文管理、检索、评估和
guardrails。排除以参数微调（SFT / LoRA）、蒸馏（含 OPD）或 RL 后训练为核心贡献
的论文，即使主题是 Agent 或记忆。无需训练的系统可以收录；提到微调基线不等于出局。
每日精选、候补榜单和每周 HF 头条共同遵循
[`prompts/paper_scope.md`](prompts/paper_scope.md)。

## 工作流

```
GitHub Actions (daily cron)
    │
    ├── 1. search.py — 搜索 arXiv 最近 24h 论文
    │
    ├── 2. Claude Code — 为每篇论文生成 paper-comic 分析
    │       (问题 / 方法 / 结果 / 要点，全中文)
    │
    ├── 3. build_site.py — 合并数据到静态站
    │
    └── 4. Deploy → GitHub Pages
```

## 快速开始

### 1. Fork 本仓库

### 2. 配置 Secrets

在仓库 Settings → Secrets and variables → Actions 中添加：

| Secret | 说明 |
|--------|------|
| `ANTHROPIC_API_KEY` | Anthropic API Key，用于 Claude Code Action |

### 3. 启用 GitHub Pages

Settings → Pages → Source 选择 `GitHub Actions`

### 4. 手动触发一次

Actions → Daily Paper Comic → Run workflow

## 自定义关键词

编辑 `search_keywords.txt`，每行一个关键词：

```
agent orchestration
LLM agent
multi-agent
RAG
retrieval augmented generation
```

## 项目结构

```
├── .github/workflows/daily.yml  — GitHub Actions 每日工作流
├── CLAUDE.md                    — Claude Code 在 CI 中的指令
├── search.py                    — arXiv 搜索脚本
├── build_site.py                — 静态站构建脚本
├── search_keywords.txt          — 监控关键词
├── data/                        — 数据目录（自动生成）
│   ├── papers_raw.json          — 搜索原始结果
│   ├── papers_comic.json        — Claude 生成的 comic 数据
│   └── papers_history.json      — 历史去重记录
└── site/                        — GitHub Pages 静态站
    ├── index.html
    ├── assets/
    └── papers/index.json        — 前端数据源
```

## 本地开发

```bash
# 搜索论文
python3 search.py

# 手动用 Claude Code 生成 comic（按 CLAUDE.md 指令）
claude "按 CLAUDE.md 里的指令处理 data/papers_raw.json"

# 构建站点
python3 build_site.py

# 本地预览
cd site && python3 -m http.server 8765
```
