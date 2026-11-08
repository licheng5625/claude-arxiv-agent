#!/bin/bash
# run_llm.sh — 可被 source 的共享 helper，封装 LLM 调用的跨模型/引擎降级链。
#
# 降级链（每档只跑一次，不做同模型重试）：
#   1. gpt-6-astra      + codex   (SAP proxy, Responses API) —— 主模型（生产默认）
#   2. gpt-6.1-sol      + codex   (SAP proxy, Responses API)
#   3. claude-opus-4-8  + claude
#   4. claude-opus-4-6  + claude  —— 兜底
#
# 凭证从环境变量读取（与现有 CI 一致）：
#   ANTHROPIC_BASE_URL  proxy 根地址（不含 /v1；claude 会自己补 /v1/messages）
#   ANTHROPIC_API_KEY   同一把 key 对本 proxy 的 OpenAI 和 Anthropic 端点都有效
#
# 用法：
#   source ./run_llm.sh
#   run_llm_step --prompt "$PROMPT" --max-turns 50 --expect data/papers_comic.json [--reasoning medium]
#
# 返回 0 表示某一档成功（产物文件存在、非空、且是合法 JSON）；三档全败返回 1。

# 校验产物：存在、非空、合法 JSON。供「成功判定」使用。
# 第二参数 allow_empty=1 时，空列表/空对象 ([] / {}) 视为合法（例如 keyword triage
# 的「零新增」是预期默认值）；但缺失/非法 JSON/null/"" 仍判失败。
_llm_output_ok() {
  local f="$1" allow_empty="${2:-0}"
  [ -n "$f" ] || return 0            # 未指定 --expect 时只看退出码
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
# null / "" 永远算模型没真正产出；[] / {} 仅在 allow_empty 时放行。
if data in (None, ""):
    print(f"[run_llm] expected output {p} is empty", file=sys.stderr)
    sys.exit(1)
if not allow_empty and data in ([], {}):
    print(f"[run_llm] expected output {p} is empty", file=sys.stderr)
    sys.exit(1)
PY
}

# 硬 wall-clock 超时前缀：Linux 用 timeout，mac(coreutils) 用 gtimeout，都没有则不包装。
_llm_timeout_prefix() {
  local secs="$1"
  if command -v timeout >/dev/null 2>&1; then
    echo "timeout $secs"
  elif command -v gtimeout >/dev/null 2>&1; then
    echo "gtimeout $secs"
  fi
}

# 档 1/2：codex + 指定 gpt 模型，走 SAP proxy 的 Responses API。
_llm_try_codex() {
  local model="$1" prompt="$2" reasoning="$3"
  local key="${ANTHROPIC_API_KEY:-${ANTHROPIC_AUTH_TOKEN:-}}"
  command -v codex >/dev/null 2>&1 || { echo "[run_llm] codex not installed, skip $model"; return 1; }
  [ -n "${ANTHROPIC_BASE_URL:-}" ] && [ -n "$key" ] || {
    echo "[run_llm] ANTHROPIC_BASE_URL/key unset, skip $model"; return 1; }

  local base="${ANTHROPIC_BASE_URL%/}/v1"
  local codex_home="${CODEX_HOME:-$PWD/.codex-ci}"
  mkdir -p "$codex_home"   # codex 要求 CODEX_HOME 目录已存在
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

# claude 档：走 SAP proxy 的 Anthropic API。模型由调用方指定（primary=opus-4-8，兜底=opus-4-6）。
# 硬封顶 6 分钟（LLM_CLAUDE_TIMEOUT 默认 360s）：Anthropic 过载时 claude CLI 会内部狂重试，
# 不封顶可拖到 20+ 分钟；封顶后超时即失败，快速降级到 codex/gpt。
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

  # 清掉上一档可能留下的半成品产物，确保成功判定只认本档输出。
  [ -n "$expect" ] && rm -f "$expect"

  # 降级链（每档只跑一次，不做同模型重试）：
  #   1. gpt-6-astra      (codex)   —— 主模型
  #   2. gpt-6.1-sol      (codex)
  #   3. claude-opus-4-8  (claude)
  #   4. claude-opus-4-6  (claude)  —— 兜底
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
      # 记录本步（--label，如 rank / comic）胜出的模型，供 build_site.py 在每日页面
      # 分别标注 "rank by" / "draw by"。
      export LLM_MODEL_USED="$model"
      printf '%s' "$model" > "data/.model_${label}" 2>/dev/null || true
      return 0
    fi
    echo "[run_llm] tier $engine/$model failed (rc=$rc), falling back..."
  done

  echo "[run_llm] all tiers failed" >&2
  return 1
}
