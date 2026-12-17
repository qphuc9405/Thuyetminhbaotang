#!/usr/bin/env bash
# Đo Q200 chế độ llm theo đợt (Groq Free ~200K token/ngày, ~3,5K token/câu): bật backend riêng cổng 8078
# với cấu hình đo (không cache, không prewarm, tắt dự phòng Ollama), chạy các id đã cho rồi tắt backend.
#   scripts/run_q200_llm_batch.sh <thư_mục_kết_quả> <id...>
#   Đợt 1 = 25 id đầu của llm_subset, đợt 2 = 25 id sau (xem lệnh trong docs/lo-trinh-nhat-ky/CHATBOT_WORKLOG.md).
set -euo pipefail
OUT=${1:?thư mục kết quả}; shift
HERE=$(cd "$(dirname "$0")/.." && pwd); PY="$HERE/../.venv/bin/python"
mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
cd "$HERE/backend"
env REQUIRE_TICKET_ACCESS=false LLM_LOCAL_FALLBACK_MODEL= CHAT_CACHE_TTL_S=0 CHAT_PREWARM=false RAG_PROMPT_VERSION=v1 \
  "$PY" -m uvicorn app.main:app --host 127.0.0.1 --port 8078 > "$OUT/backend.log" 2>&1 &
B=$!; trap 'kill $B 2>/dev/null || true; wait $B 2>/dev/null || true' EXIT
for _ in $(seq 1 90); do curl -s -m 2 http://127.0.0.1:8078/api/health >/dev/null && break; sleep 2; done
cd "$HERE"
"$PY" scripts/run_q200_eval.py --mode llm --subset "${SUBSET:-llm}" --only "$@" --base http://127.0.0.1:8078 --allow-cloud \
  --delay-seconds "${DELAY:-45}" --out "$OUT" 2>&1 | tee "$OUT/run.log"
