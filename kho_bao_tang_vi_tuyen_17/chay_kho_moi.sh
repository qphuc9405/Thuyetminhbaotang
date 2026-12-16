#!/usr/bin/env bash
set -euo pipefail
bundle_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_dir="$PWD"
bundle_data="$bundle_dir/kho-moi"
usage() {
  printf '%s\n' 'Từ thư mục repo, chạy bash /duong-dan/chay_kho_moi.sh [--sparse|--restore-ui].'
}
case "${1:-}" in
  ""|--sparse|--restore-ui) ;;
  --help|-h) usage; exit 0 ;;
  *) usage >&2; exit 2 ;;
esac
test -f "$repo_dir/run.sh" && test -d "$repo_dir/museum-guide/backend/app" ||
  { printf '%s\n' 'Cần cd vào thư mục Thuyetminhbaotang trước.' >&2; exit 1; }
if [[ "${1:-}" == --restore-ui ]]; then
  python3 "$bundle_dir/doi_noi_dung_web.py" restore "$repo_dir"
  exit
fi
test -x "$repo_dir/.venv/bin/python" ||
  { printf '%s\n' 'Repo chưa có .venv. Hoàn thành setup-online trước.' >&2; exit 1; }
test -s "$bundle_data/data/published/museum-guide.db" ||
  { printf '%s\n' 'Thiếu SQLite của kho mới. Hãy giải nén ZIP đủ thư mục.' >&2; exit 1; }

export IMAGES_ROOT="$bundle_data"
export DATABASE_URL="sqlite:///$bundle_data/data/published/museum-guide.db"
export VECTOR_DB_PATH="$bundle_data/data/chroma"
export CHAT_MODE=rag_reference
export CHAT_PREWARM=false
export LLM_PROVIDER=ollama
export OLLAMA_HOST=http://127.0.0.1:11434
export OLLAMA_MODEL=qwen3:4b-instruct-2507-q4_K_M
export TTS_PROVIDER=piper
if [[ "${1:-}" == --sparse ]]; then
  export EMBEDDING_BACKEND=tfidf RAG_RETRIEVAL_MODE=sparse
else
  export EMBEDDING_BACKEND=onnx RAG_RETRIEVAL_MODE=hybrid
  db_hash="$(sha256sum "$bundle_data/data/published/museum-guide.db" | cut -d' ' -f1)"
  index_stamp="$VECTOR_DB_PATH/.v17-db-sha"
  if [[ ! -f "$VECTOR_DB_PATH/chroma.sqlite3" || ! -f "$index_stamp" || "$(cat "$index_stamp")" != "$db_hash" ]]; then
    bash "$repo_dir/run.sh" build-index
    test -f "$VECTOR_DB_PATH/chroma.sqlite3"
    printf '%s\n' "$db_hash" > "$index_stamp"
  fi
fi
python3 "$bundle_dir/doi_noi_dung_web.py" apply "$repo_dir"
exec bash "$repo_dir/run.sh" run-offline
