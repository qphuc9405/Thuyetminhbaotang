#!/usr/bin/env bash
# Trợ lý bảo tàng Vĩ tuyến 17
#   ./run.sh setup-online [--reranker]   cài thư viện, tải model và dựng chỉ mục
#   ./run.sh [run]                      chạy FastAPI và Vite theo .env
#   ./run.sh run-online                 dùng model cloud đã cấu hình
#   ./run.sh run-offline                chỉ dùng model cục bộ
#   ./run.sh build-index                cập nhật chỉ mục vector khi backend đã dừng
#   ./run.sh precompute-audio [--languages vi en zh] [--manifest FILE]  tạo trước thuyết minh (không cần backend chạy, cần frontend/node_modules)
#   ./run.sh check                       kiểm tra tài nguyên cục bộ
#   ./run.sh run-tests                   kiểm thử backend và frontend
#   ./run.sh --setup                     chỉ cài thư viện
#   ./run.sh --build                     đồng bộ chỉ mục của kho hiện có rồi chạy
# Đổi cổng bằng WEB_PORT=5173 MG_PORT=8077, hoặc đặt PYTHON để chọn Python.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MG="$ROOT/museum-guide"
PY="$ROOT/.venv/bin/python"
WEB_PORT="${WEB_PORT:-5173}"
MG_PORT="${MG_PORT:-8077}"
COMMAND="${1:-run}"
[[ $# == 0 ]] || shift

die() { printf '%s\n' "$*" >&2; exit 1; }
port_busy() { (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; }
mg() { (cd "$MG/backend" && "$PY" -m app.offline "$@"); }
local_get() { curl -fsS --noproxy '*' --max-time 2 "$1"; }
checksum() { shasum "$1" 2>/dev/null | cut -d' ' -f1 || sha1sum "$1" | cut -d' ' -f1; }

if [[ "$COMMAND" == --help || "$COMMAND" == -h ]]; then
  sed -n '2,10p' "$0"
  exit
fi

# setup also works from GitHub Download ZIP without an existing .env or PostgreSQL.
if [[ "$COMMAND" == setup-online || "$COMMAND" == --setup ]]; then
  if [[ ! -f "$MG/backend/.env" ]]; then
    TEMPLATE="$MG/backend/.env.example"
    [[ ! -f "$ROOT/BUNDLE_ENV.example" ]] || TEMPLATE="$ROOT/BUNDLE_ENV.example"
    cp "$TEMPLATE" "$MG/backend/.env"
    printf '%s\n' "Đã tạo museum-guide/backend/.env. Điền OLLAMA_API_KEY để dùng chatbot cloud."
  fi
fi

export HF_HUB_DISABLE_TELEMETRY=1
case "$COMMAND" in
  run-online) export OFFLINE_MODE=false ;;
  run-offline|--build) export OFFLINE_MODE=true ;;
esac
case "$COMMAND" in
  build-index|precompute-audio|check)
    [[ -x "$PY" ]] || die "Chưa có môi trường. Chạy ./run.sh setup-online."
    if [[ "$COMMAND" == build-index ]] && port_busy "$MG_PORT"; then
      die "Dừng FastAPI trên cổng $MG_PORT trước khi cập nhật chỉ mục."
    fi
    export MG_PORT
    mg "$COMMAND" "$@"
    exit
    ;;
  setup-online|run|run-online|run-offline|run-tests|--setup|--build) ;;
  *) die "Lệnh không hợp lệ. Xem ./run.sh --help." ;;
esac

if [[ $# -gt 0 && ( "$COMMAND" != setup-online || $# != 1 || "$1" != --reranker ) ]]; then
  die "Tham số không hợp lệ. Xem ./run.sh --help."
fi

INSTALL=0
if [[ "$COMMAND" == setup-online || "$COMMAND" == --setup ]]; then INSTALL=1; fi
if [[ ! -x "$PY" ]]; then
  [[ "$INSTALL" == 1 ]] || die "Chưa có môi trường. Chạy ./run.sh setup-online."
  PY_BASE="${PYTHON:-}"
  if [[ -z "$PY_BASE" ]]; then
    for candidate in python3.12 python3.11 python3; do
      if command -v "$candidate" >/dev/null && "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
        PY_BASE="$candidate"; break
      fi
    done
  fi
  [[ -n "$PY_BASE" ]] || die "Cần Python 3.10 trở lên."
  "$PY_BASE" -m venv "$ROOT/.venv"
fi

REQ="$MG/backend/requirements.txt"
STAMP="$ROOT/.venv/.requirements.sha"
# Băm mọi tệp requirements*.txt (requirements.txt chỉ "-r" sang tệp khác): thêm thư viện vào
# requirements-runtime.txt cũng phải làm setup cài lại, không chỉ khi sửa requirements.txt.
HASHER="$(command -v shasum || command -v sha1sum)"
REQ_SHA="$(cat "$MG"/backend/requirements*.txt | "$HASHER" | cut -d' ' -f1)"
if [[ ! -f "$STAMP" || "$(cat "$STAMP")" != "$REQ_SHA" ]]; then
  [[ "$INSTALL" == 1 ]] || die "Thư viện Python chưa được chuẩn bị. Chạy ./run.sh setup-online."
  "$PY" -m pip install -r "$REQ"
  printf '%s\n' "$REQ_SHA" > "$STAMP"
fi

command -v node >/dev/null && command -v npm >/dev/null || die "Cần Node.js 18 trở lên và npm."
[[ "$(node -p 'process.versions.node.split(".")[0]')" -ge 18 ]] || die "Cần Node.js 18 trở lên."
LOCK_SHA="$(checksum "$ROOT/frontend/package-lock.json")"
NSTAMP="$ROOT/frontend/node_modules/.install.sha"
if [[ ! -f "$NSTAMP" || "$(cat "$NSTAMP")" != "$LOCK_SHA" || ! -x "$ROOT/frontend/node_modules/.bin/vite" ]]; then
  [[ "$INSTALL" == 1 ]] || die "Gói frontend chưa được chuẩn bị. Chạy ./run.sh setup-online."
  (cd "$ROOT/frontend" && npm ci --no-audit --no-fund)
  printf '%s\n' "$LOCK_SHA" > "$NSTAMP"
fi

if [[ "$COMMAND" == run-tests ]]; then
  (cd "$MG/backend" && "$PY" -m pytest)
  (cd "$ROOT/frontend" && npm test)
  exit
fi
if [[ "$COMMAND" == --setup ]]; then exit; fi

[[ -f "$MG/knowledge_base/zones.json" ]] || die "Thiếu dữ liệu kho gốc. Xem museum-guide/README.md (mục Nạp và duyệt tư liệu vào kho) để tạo bản dựng riêng hoặc phục hồi."
if [[ "$COMMAND" != setup-online ]] && port_busy "$MG_PORT"; then die "Cổng $MG_PORT đang bận. Dừng backend hoặc đổi MG_PORT."; fi
if [[ "$COMMAND" == --build ]]; then
  mg build-index || printf '%s\n' "Chưa cập nhật được chỉ mục vector. Backend sẽ dùng truy xuất lexical." >&2
fi

PIDS=()
cleanup() {
  trap - EXIT INT TERM
  for pid in ${PIDS[@]+"${PIDS[@]}"}; do kill "$pid" 2>/dev/null || true; done
  for pid in ${PIDS[@]+"${PIDS[@]}"}; do wait "$pid" 2>/dev/null || true; done
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

OLLAMA_BIN="$(command -v ollama || true)"
if [[ -z "$OLLAMA_BIN" && -x "$HOME/.local/bin/ollama" ]]; then OLLAMA_BIN="$HOME/.local/bin/ollama"; fi
OLLAMA_LOCAL="$(cd "$MG/backend" && "$PY" -c 'from app.config import Settings; s=Settings(); assert not s.offline_mode or s.offline_ollama_allowed, "Model cloud cần run-online, hoặc chọn model local để chạy offline."; print(s.ollama_host.rstrip("/") if s.llm_provider == "ollama" and s.local_llm else "")')"
OLLAMA_DISABLE_CLOUD="$(cd "$MG/backend" && "$PY" -c 'from app.config import Settings; print(str(Settings().offline_mode).lower())')"
if [[ "$OLLAMA_LOCAL" == http://127.0.0.1:11434 && -n "$OLLAMA_BIN" ]] && ! port_busy 11434; then
  OLLAMA_NO_CLOUD="$OLLAMA_DISABLE_CLOUD" OLLAMA_HOST="$OLLAMA_LOCAL" "$OLLAMA_BIN" serve &
  PIDS+=("$!")
  for _ in $(seq 1 15); do
    if local_get "$OLLAMA_LOCAL/api/tags" >/dev/null 2>&1; then break; fi
    sleep 1
  done
fi

if [[ "$COMMAND" == setup-online ]]; then
  if port_busy "$MG_PORT"; then die "Dừng FastAPI trên cổng $MG_PORT trước khi dựng chỉ mục; sau đó chạy lại setup-online."; fi
  mg setup-models "$@"
  printf '%s\n' "Chuẩn bị xong. Điền API key trong .env rồi chạy ./run.sh run-online (PostgreSQL tự bật bằng Docker nếu cần)."
  exit
fi

(cd "$MG/backend" && "$PY" -m app.db_service)
mg check
if port_busy "$WEB_PORT"; then die "Cổng $WEB_PORT đang bận. Dừng frontend hoặc đổi WEB_PORT."; fi
(cd "$MG/backend" && exec "$PY" -m uvicorn app.main:app --host 127.0.0.1 --port "$MG_PORT" --timeout-graceful-shutdown 5) &
MG_PID=$!
PIDS+=("$MG_PID")

for _ in $(seq 1 60); do
  if local_get "http://127.0.0.1:$MG_PORT/api/health" >/dev/null 2>&1; then break; fi
  kill -0 "$MG_PID" 2>/dev/null || die "FastAPI đã dừng. Xem log phía trên."
  sleep 1
done
local_get "http://127.0.0.1:$MG_PORT/api/health" >/dev/null || die "FastAPI chưa trả lời."

(cd "$ROOT/frontend" && MG_API="http://127.0.0.1:$MG_PORT" exec ./node_modules/.bin/vite --host "${WEB_HOST:-127.0.0.1}" --port "$WEB_PORT" --strictPort) &
PIDS+=("$!")
printf 'Ứng dụng: http://localhost:%s (Ctrl+C để dừng)\n' "$WEB_PORT"
while true; do
  for pid in ${PIDS[@]+"${PIDS[@]}"}; do kill -0 "$pid" 2>/dev/null || die "Một dịch vụ đã dừng."; done
  sleep 1
done
