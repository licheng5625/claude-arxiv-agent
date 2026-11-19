#!/bin/bash
# Shared LLM helper with a cross-model and cross-engine fallback chain.
#
# Each tier runs once; CLI-internal retries remain controlled by its timeout.
#   1. gpt-6-astra      + codex (SAP proxy, Responses API; primary)
#   2. gpt-6.1-sol      + codex   (SAP proxy, Responses API)
#   3. claude-opus-4-8  + claude
#   4. claude-opus-4-6  + claude (final fallback)
#
# Credentials are read from the existing CI environment:
#   ANTHROPIC_BASE_URL is the proxy root; Claude appends /v1/messages.
#   ANTHROPIC_API_KEY authenticates both provider endpoints on this proxy.
#
# Usage:
#   source ./run_llm.sh
#   run_llm_step --prompt "$PROMPT" --max-turns 50 --expect data/papers_comic.json [--reasoning medium]
#
# Return 0 for a successful tier and valid output; return 1 if all tiers fail.

# Validate the expected JSON artifact before accepting a successful tier.
# allow_empty=1 accepts empty lists or objects for optional keyword proposals.
# Missing files, malformed JSON, null, and empty strings still fail.
_llm_output_ok() {
  local f="$1" allow_empty="${2:-0}"
  [ -n "$f" ] || return 0            # Without --expect, use the CLI exit status.
  python3 - "$f" "$allow_empty" <<'PY'
import json, sys
p = sys.argv[1]
allow_empty = sys.argv[2] == "1"
try:
    with open(p) as fh:
        data = json.load(fh)
except Exception as e:
    print(f"[run_llm] expected output {p} missing/invalid: {e}", file=sys.stderr)
    sys.exit(1)
# Empty lists and objects are accepted only when allow_empty is enabled.
if data in (None, ""):
    print(f"[run_llm] expected output {p} is empty", file=sys.stderr)
    sys.exit(1)
if not allow_empty and data in ([], {}):
    print(f"[run_llm] expected output {p} is empty", file=sys.stderr)
    sys.exit(1)
PY
}

# Use timeout on Linux or gtimeout on macOS when available.
_llm_timeout_prefix() {
  local secs="$1"
  if command -v timeout >/dev/null 2>&1; then
    echo "timeout $secs"
  elif command -v gtimeout >/dev/null 2>&1; then
    echo "gtimeout $secs"
  fi
}

# Codex tiers use the selected GPT model through the proxy Responses API.
_llm_try_codex() {
  local model="$1" prompt="$2" reasoning="$3"
  local key="${ANTHROPIC_API_KEY:-${ANTHROPIC_AUTH_TOKEN:-}}"
  command -v codex >/dev/null 2>&1 || { echo "[run_llm] codex not installed, skip $model"; return 1; }
  [ -n "${ANTHROPIC_BASE_URL:-}" ] && [ -n "$key" ] || {
    echo "[run_llm] ANTHROPIC_BASE_URL/key unset, skip $model"; return 1; }

  local base="${ANTHROPIC_BASE_URL%/}/v1"
  local codex_home="${CODEX_HOME:-$PWD/.codex-ci}"
  mkdir -p "$codex_home"   # CODEX_HOME must exist before invoking Codex.
  echo "[run_llm] tier codex/$model → $base"

  local timeout_cmd
  timeout_cmd="$(_llm_timeout_prefix "${LLM_CODEX_TIMEOUT:-1200}")"

  CODEX_HOME="$codex_home" \
  SAP_API_KEY="$key" \
  $timeout_cmd codex exec \
    --skip-git-repo-check \
    -s danger-full-access \
    -c approval_policy='"never"' \
    -c model_provider='"sap"' \
    -c model="\"$model\"" \
    -c model_reasoning_effort="\"$reasoning\"" \
    -c model_providers.sap.name='"SAP AI Proxy"' \
    -c model_providers.sap.base_url="\"$base\"" \
    -c model_providers.sap.env_key='"SAP_API_KEY"' \
    -c model_providers.sap.wire_api='"responses"' \
    "$prompt" </dev/null
}

# Claude tiers use the proxy Anthropic API with the selected model.
# LLM_CLAUDE_TIMEOUT defaults to 360 seconds to bound CLI-internal retries.
# A timeout fails the tier and lets the caller try the next model.
_llm_try_claude() {
  local model="$1" prompt="$2" max_turns="$3"
  command -v claude >/dev/null 2>&1 || { echo "[run_llm] claude not installed"; return 1; }
  echo "[run_llm] tier claude/$model"
  local timeout_cmd
  timeout_cmd="$(_llm_timeout_prefix "${LLM_CLAUDE_TIMEOUT:-360}")"
  ANTHROPIC_MODEL="$model" \
  $timeout_cmd claude -p "$prompt" \
    --permission-mode bypassPermissions \
    --max-turns "$max_turns" \
    --output-format text
}

run_llm_step() {
  local prompt="" max_turns="50" expect="" reasoning="medium" label="generated" allow_empty="0"
  while [ $# -gt 0 ]; do
    case "$1" in
      --prompt)     prompt="$2"; shift 2 ;;
      --max-turns)  max_turns="$2"; shift 2 ;;
      --expect)     expect="$2"; shift 2 ;;
      --reasoning)  reasoning="$2"; shift 2 ;;
      --label)      label="$2"; shift 2 ;;
      --allow-empty) allow_empty="1"; shift ;;
      *) echo "[run_llm] unknown arg: $1" >&2; return 2 ;;
    esac
  done
  [ -n "$prompt" ] || { echo "[run_llm] --prompt is required" >&2; return 2; }

  # Remove prior artifacts so only the current tier can satisfy validation.
  [ -n "$expect" ] && rm -f "$expect"

  # Try each tier once in the following order:
  #   1. gpt-6-astra (codex; primary)
  #   2. gpt-6.1-sol      (codex)
  #   3. claude-opus-4-8  (claude)
  #   4. claude-opus-4-6 (claude; final fallback)
  local tier engine model rc
  for tier in "codex:gpt-6-astra" "codex:gpt-6.1-sol" "claude:claude-opus-4-8" "claude:claude-opus-4-6"; do
    engine="${tier%%:*}"; model="${tier#*:}"
    [ -n "$expect" ] && rm -f "$expect"
    # `|| rc=$?` keeps the call in a tested context so GitHub Actions' default
    # `set -e` (errexit) does NOT abort the step on a tier failure — we must stay
    # alive to fall through to the next tier.
    rc=0
    if [ "$engine" = "codex" ]; then
      _llm_try_codex "$model" "$prompt" "$reasoning" || rc=$?
    else
      _llm_try_claude "$model" "$prompt" "$max_turns" || rc=$?
    fi
    if [ "$rc" -eq 0 ] && _llm_output_ok "$expect" "$allow_empty"; then
      echo "[run_llm] tier $engine/$model succeeded"
      # Record the winning model for build_site.py to display by generation step.
      # The --label value distinguishes ranking from comic rendering.
      export LLM_MODEL_USED="$model"
      printf '%s' "$model" > "data/.model_${label}" 2>/dev/null || true
      return 0
    fi
    echo "[run_llm] tier $engine/$model failed (rc=$rc), falling back..."
  done

  echo "[run_llm] all tiers failed" >&2
  return 1
}
