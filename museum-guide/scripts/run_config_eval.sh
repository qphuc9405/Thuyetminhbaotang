#!/usr/bin/env bash
# Đo một cấu hình chatbot trọn vẹn: bật backend riêng (cổng 8078) với biến môi trường của cấu hình,
# chạy bộ đo hội thoại và/hoặc bộ 20 câu run_llm_eval, rồi tắt backend. Không sửa .env.
#
#   scripts/run_config_eval.sh <thư_mục_kết_quả> <conv|llm|both> [KEY=VALUE ...]
#   vd: scripts/run_config_eval.sh /tmp/g-v2 both RAG_PROMPT_VERSION=v2 RAG_AGENT_MODE=off
#
# DELAY (mặc định 40 giây) giữ dưới hạn mức Groq Free 8.000 token/phút. LLM_LIMIT (mặc định 20).
# WHAT=cause: chỉ các câu nguyên nhân của bộ RAG (CAUSE_IDS, mặc định RAG-015 RAG-028 RAG-047) để chấm tay.
set -euo pipefail
OUT=${1:?thư mục kết quả}; WHAT=${2:?conv|llm|both|cause|all}; shift 2
CAUSE_IDS=${CAUSE_IDS:-RAG-015 RAG-028 RAG-047}
HERE=$(cd "$(dirname "$0")/.." && pwd)
PY="$HERE/../.venv/bin/python"
PORT=${PORT:-8078}
DELAY=${DELAY:-40}
LLM_LIMIT=${LLM_LIMIT:-20}
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)  # đường dẫn tuyệt đối: script đổi thư mục làm việc ở dưới
printf '%s\n' "$@" > "$OUT/config.env"

cd "$HERE/backend"
env REQUIRE_TICKET_ACCESS=false "$@" "$PY" -m uvicorn app.main:app --host 127.0.0.1 --port "$PORT" > "$OUT/backend.log" 2>&1 &
BACKEND=$!
trap 'kill $BACKEND 2>/dev/null || true; wait $BACKEND 2>/dev/null || true' EXIT
for _ in $(seq 1 90); do
  curl -s -m 2 "http://127.0.0.1:$PORT/api/health" >/dev/null && break
  kill -0 $BACKEND 2>/dev/null || { echo "Backend không khởi động được, xem $OUT/backend.log" >&2; exit 1; }
  sleep 2
done

cd "$HERE"
LABEL="$*"
if [[ $WHAT == conv || $WHAT == both || $WHAT == all ]]; then
  "$PY" scripts/run_conversation_eval.py --base "http://127.0.0.1:$PORT" --out "$OUT/conv" \
    --label "${LABEL:-mặc định}" --delay-seconds "$DELAY" | tee "$OUT/conv.log"
fi
if [[ $WHAT == llm || $WHAT == both || $WHAT == all ]]; then
  [[ $WHAT != llm ]] && sleep "$DELAY"
  "$PY" scripts/run_llm_eval.py --base "http://127.0.0.1:$PORT" --allow-cloud --limit "$LLM_LIMIT" \
    --delay-seconds "$DELAY" --out "$OUT/llm" | tee "$OUT/llm.log"
fi
if [[ $WHAT == cause || $WHAT == all ]]; then
  [[ $WHAT == all ]] && sleep "$DELAY"
  # shellcheck disable=SC2086
  "$PY" scripts/run_llm_eval.py --base "http://127.0.0.1:$PORT" --allow-cloud --only $CAUSE_IDS \
    --delay-seconds "$DELAY" --out "$OUT/cause" | tee "$OUT/cause.log"
fi
echo "Xong: $OUT"
