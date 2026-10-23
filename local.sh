#!/bin/bash
# 本地复刻 GitHub Actions 工作流，用于调试和开发
# 不会 push 到远端

set -uo pipefail

export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

# --- 配置 ---
REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$REPO_DIR"

# 支持标准 API key 或本地代理 token
if [ -z "${ANTHROPIC_API_KEY:-}" ] && [ -z "${ANTHROPIC_AUTH_TOKEN:-}" ]; then
  echo "ERROR: ANTHROPIC_API_KEY or ANTHROPIC_AUTH_TOKEN not set"
  echo "Usage:"
  echo "  ANTHROPIC_API_KEY=sk-ant-... ./local.sh"
  echo "  ANTHROPIC_AUTH_TOKEN=xxx ANTHROPIC_BASE_URL=http://... ./local.sh"
  exit 1
fi

# 确保环境变量对 claude 子进程可见
export ANTHROPIC_API_KEY="${ANTHROPIC_API_KEY:-}"
export ANTHROPIC_AUTH_TOKEN="${ANTHROPIC_AUTH_TOKEN:-}"
export ANTHROPIC_BASE_URL="${ANTHROPIC_BASE_URL:-}"
export ANTHROPIC_MODEL="${ANTHROPIC_MODEL:-}"

echo "=== [1/4] Search arXiv ==="
python3 search.py

PAPER_COUNT=$(python3 -c "import json; print(len(json.load(open('data/papers_raw.json'))))")
echo "Found $PAPER_COUNT new papers"

if [ "$PAPER_COUNT" -eq "0" ]; then
  echo "No new papers. Writing empty comic."
  echo "[]" > data/papers_comic.json
  echo "[]" > data/papers_shortlist.json
else
  echo "=== [2/4] Curate + generate paper-comic (fallback chain) ==="
  source ./run_llm.sh
  cp prompts/comic.md CLAUDE.md
  cp prompts/comic.md AGENTS.md
  IFS= read -r -d '' PROMPT <<'PROMPT' || true
Read CLAUDE.md for full instructions.
Read data/papers_raw.json — these are today's candidates.
Curate: select the most important/innovative papers (3-8), rank them.
For each selected paper, generate comic analysis + SVG diagram.
Write output to data/papers_comic.json, then run: python3 build_site.py
PROMPT
  run_llm_step --prompt "$PROMPT" --max-turns 30 --expect data/papers_comic.json --label comic
  git checkout -- CLAUDE.md AGENTS.md 2>/dev/null || true

  echo "=== [2b/4] Generate shortlist (runners-up) ==="
  cp prompts/shortlist.md CLAUDE.md
  cp prompts/shortlist.md AGENTS.md
  IFS= read -r -d '' PROMPT <<'PROMPT' || true
Read CLAUDE.md for full instructions.
Read data/papers_raw.json (all candidates) and data/papers_comic.json (already selected for comics).
Exclude the comic papers by arxiv_id. From the rest, pick the ~10 most notable runners-up, ranked.
Give each a one-line summary and one-line reason.
Write output to data/papers_shortlist.json, then run: python3 build_site.py
PROMPT
  run_llm_step --prompt "$PROMPT" --max-turns 20 --expect data/papers_shortlist.json
  git checkout -- CLAUDE.md AGENTS.md 2>/dev/null || true
fi

echo "=== [3/4] Validate output ==="
python3 - <<'PY'
import json, sys
data = json.load(open('data/papers_comic.json'))
if not isinstance(data, list):
    print('ERROR: papers_comic.json is not a JSON array')
    sys.exit(1)
for p in data:
    if 'comic' not in p:
        print(f"ERROR: Missing comic field in paper {p.get('arxiv_id', 'unknown')}")
        sys.exit(1)
print(f'OK: {len(data)} papers with comic data')
PY

echo "=== [4/4] Build site ==="
python3 build_site.py

echo ""
echo "=== Done ==="
echo "Preview: cd site && python3 -m http.server 8765"
echo "Open: http://localhost:8765"
