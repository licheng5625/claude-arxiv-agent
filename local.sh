#!/bin/bash
# Run the workflow locally for development and debugging.
# This script does not push to the remote repository.

set -euo pipefail

export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

# Local configuration.
CODE_DIR="$(cd "$(dirname "$0")" && pwd)"
if [ "$#" -ne 1 ]; then
  echo "Usage: bash /path/to/main/local.sh /path/to/zh-or-en" >&2
  exit 2
fi
EDITION_DIR="$(cd "$1" && pwd)"
if [ -f "$EDITION_DIR/prompts/digest.md" ]; then
  EDITION_LANGUAGE=en
else
  EDITION_LANGUAGE=zh
fi
python3 "$CODE_DIR/prepare_edition.py" "$EDITION_DIR" --language "$EDITION_LANGUAGE"
cd "$EDITION_DIR"
restore_prompts() {
  git checkout -- CLAUDE.md
  if git ls-files --error-unmatch AGENTS.md > /dev/null 2>&1; then
    git checkout -- AGENTS.md
  else
    rm -f AGENTS.md
  fi
}
trap restore_prompts EXIT

# Support an API key or a local proxy token.
if [ -z "${ANTHROPIC_API_KEY:-}" ] && [ -z "${ANTHROPIC_AUTH_TOKEN:-}" ]; then
  echo "ERROR: ANTHROPIC_API_KEY or ANTHROPIC_AUTH_TOKEN not set"
  echo "Usage:"
  echo "  ANTHROPIC_API_KEY=sk-ant-... ./local.sh"
  echo "  ANTHROPIC_AUTH_TOKEN=xxx ANTHROPIC_BASE_URL=http://... ./local.sh"
  exit 1
fi

# Export credentials and model settings to CLI subprocesses.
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
  python3 activate_prompt.py prompts/comic.md
  IFS= read -r -d '' PROMPT <<'PROMPT' || true
Read CLAUDE.md for full instructions.
Read data/papers_raw.json — these are today's candidates.
Curate: select the most important/innovative papers (3-8), rank them.
For each selected paper, generate comic analysis + SVG diagram.
Write output to data/papers_comic.json, then run: python3 build_site.py
PROMPT
  run_llm_step --prompt "$PROMPT" --max-turns 30 --expect data/papers_comic.json --label comic
  restore_prompts

  echo "=== [2b/4] Generate shortlist (runners-up) ==="
  python3 activate_prompt.py prompts/shortlist.md
  IFS= read -r -d '' PROMPT <<'PROMPT' || true
Read CLAUDE.md for full instructions.
Read data/papers_raw.json (all candidates) and data/papers_comic.json (already selected for comics).
Exclude the comic papers by arxiv_id. From the rest, pick the ~10 most notable runners-up, ranked.
Give each a one-line summary and one-line reason.
Write output to data/papers_shortlist.json, then run: python3 build_site.py
PROMPT
  run_llm_step --prompt "$PROMPT" --max-turns 20 --expect data/papers_shortlist.json
  restore_prompts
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
