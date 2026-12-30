"""Chuẩn bị tài nguyên, làm chỉ mục và tạo trước thuyết minh đúng văn bản frontend gửi."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import httpx

from .config import ROOT, Settings
from .knowledge_import import reindex
from .services.embedding_service import vector_index_ready
from .services.tts_service import TTSService

LANGUAGES = ("vi", "en", "zh")


def settings() -> Settings:
    return Settings()


def setup_models(s: Settings, reranker: bool) -> None:
    from huggingface_hub import hf_hub_download

    if s.offline_mode and not s.offline_ollama_allowed:
        raise ValueError("Đặt OLLAMA_HOST về loopback và chọn OLLAMA_MODEL cục bộ trước khi tải.")
    ollama = shutil.which("ollama") or Path.home() / ".local/bin/ollama"
    if s.llm_provider == "ollama" and s.local_llm:
        if not Path(ollama).is_file():
            raise FileNotFoundError("Chưa cài Ollama. Xem hướng dẫn Ubuntu trong README.md.")
        subprocess.run([str(ollama), "pull", s.ollama_model], check=True,
                       env={**os.environ, "OLLAMA_HOST": s.ollama_host,
                            "OLLAMA_NO_CLOUD": "0" if s.cloud_llm else "1"})
    voices = list(dict.fromkeys([s.tts_voice_vi, s.tts_voice_en, s.tts_voice_zh]))
    s.tts_voice_dir.mkdir(parents=True, exist_ok=True)
    missing = [voice for voice in voices if not all(
        (s.tts_voice_dir / (voice + suffix)).is_file() for suffix in (".onnx", ".onnx.json"))]
    if missing:
        subprocess.run([sys.executable, "-m", "piper.download_voices", "--data-dir", str(s.tts_voice_dir), *missing], check=True)
    for file in ("tokenizer.json", "onnx/model.onnx"):
        if not (s.embedding_path / file).is_file():
            hf_hub_download(s.embedding_model, file, local_dir=s.embedding_path,
                            revision="614241f622f53c4eeff9890bdc4f31cfecc418b3" if s.embedding_model == "intfloat/multilingual-e5-small" else None)
    if reranker:
        for file in ("tokenizer.json", "onnx/model_quantized.onnx"):
            hf_hub_download("onnx-community/bge-reranker-v2-m3-ONNX", file, local_dir=s.rerank_path,
                            revision="6f5ff65298512715a1e669753bc754d2bc8f367b")


def build_index(s: Settings) -> None:
    print(json.dumps(reindex(s), ensure_ascii=False, indent=2))


def check(s: Settings) -> dict:
    result: dict = {"ollama": "cấu hình cần loopback/model local", "tts": TTSService(s).languages,
                    "embedding_files": all((s.embedding_path / name).is_file() for name in ("onnx/model.onnx", "tokenizer.json")),
                    "vector_index_ready": vector_index_ready(s.vector_db_path),
                    "reranker_file": (s.rerank_path / "onnx/model_quantized.onnx").is_file()}
    with httpx.Client(timeout=2, trust_env=False) as client:
        if s.openai_compatible_llm:
            result["ollama"] = "không dùng Ollama cục bộ (gọi API cloud)"
            if s.llm_provider == "ollama_cloud":
                result["ollama_cloud"] = (f"{s.ollama_cloud_model}; API key đã cấu hình, số dư kiểm tra bằng scripts/check_ollama_cloud.py"
                                          if s.ollama_api_key.get_secret_value() else "chưa có OLLAMA_API_KEY")
            result["groq"] = "API key đã cấu hình; hạn mức kiểm tra khi gọi LLM" if s.groq_api_key.get_secret_value() else "chưa có GROQ_API_KEY"
            result["gemini"] = "API key đã cấu hình; hạn mức kiểm tra khi gọi LLM" if s.gemini_api_key.get_secret_value() else "chưa có GEMINI_API_KEY"
            result["cloud_order"] = " → ".join(s.cloud_providers()) or "chưa có khoá"
        elif s.offline_ollama_allowed or (not s.offline_mode and s.local_llm):
            try:
                r = client.get(s.ollama_host.rstrip("/") + "/api/tags")
                r.raise_for_status()
                models = {m["name"] for m in r.json()["models"]}
                name = s.ollama_model
                result["ollama"] = "sẵn sàng" if name in models or f"{name}:latest" in models else f"thiếu model {name}"
                if s.cloud_llm and result["ollama"] == "sẵn sàng":
                    result["ollama"] = "Cloud qua Ollama đã cấu hình; hạn mức được kiểm tra khi gọi LLM"
            except (httpx.HTTPError, ValueError, KeyError):
                result["ollama"] = "không kết nối được loopback"
        elif not s.offline_mode and s.cloud_llm:
            result["ollama"] = "Cloud API đã cấu hình; hạn mức được kiểm tra khi gọi LLM" if s.ollama_api_key.get_secret_value() else "Cloud API chưa có OLLAMA_API_KEY"
        if s.tts_provider == "kokoro" and result["tts"]["en"]:
            try:
                result["kokoro"] = client.get(s.tts_local_url.rstrip("/") + "/health").is_success
            except httpx.HTTPError:
                result["kokoro"] = False
    return result


ZONE_IDS = ("bridge", "flag", "museum", "monument", "union", "donbienphong")
NARRATOR_VOICES = {"male", "female"}
MAX_NARRATION_CHARS = 8000  # bằng giới hạn NarrationRequest.text: văn bản dài hơn frontend cũng không gửi được
FRONTEND_DIR = ROOT.parent / "frontend"
MANIFEST_SCRIPT = "scripts/narrationManifest.ts"


def dump_api_data(s: Settings, path: Path) -> None:
    """Lấy dữ liệu khu vực và mẩu chuyện đúng như frontend nhận, bằng app chạy trong tiến trình.

    Không mở PostgreSQL nghiệp vụ, không đụng Chroma và không ghi vào CSDL kho: dùng thao tác SQLite trong một
    runtime DB tạm, truy xuất TF-IDF, tắt kiểm tra vé (chỉ đọc nội dung công khai)."""
    from fastapi.testclient import TestClient

    from .main import create_app

    with tempfile.TemporaryDirectory() as tmp:
        local = s.model_copy(update={
            "require_ticket_access": False, "operations_database_url": None, "runtime_db_path": Path(tmp) / "dump.db",
            "embedding_backend": "tfidf", "rag_rerank_enabled": False, "chat_prewarm": False})
        with TestClient(create_app(local)) as client:
            data: dict = {"zones": {}}
            for zone in ZONE_IDS:
                r = client.get(f"/api/zones/{zone}")
                r.raise_for_status()
                data["zones"][zone] = r.json()
            r = client.get("/api/anecdotes")
            r.raise_for_status()
            data["anecdotes"] = r.json()
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def build_manifest(api_data: Path, manifest: Path, frontend: Path = FRONTEND_DIR) -> None:
    """Gọi script frontend để dựng đúng văn bản mà audio.ts sẽ gửi lên /api/narration/generate."""
    if not (frontend / MANIFEST_SCRIPT).is_file():
        raise FileNotFoundError(f"Thiếu {frontend / MANIFEST_SCRIPT}. Cập nhật frontend rồi chạy lại.")
    binary = frontend / "node_modules/.bin/vite-node"
    if binary.is_file():
        command = [str(binary)]
    elif shutil.which("npx"):
        command = ["npx", "--no-install", "vite-node"]
    else:
        raise FileNotFoundError("Cần Node.js và gói frontend (cd frontend && npm ci).")
    subprocess.run([*command, MANIFEST_SCRIPT, str(api_data), str(manifest)], cwd=frontend, check=True)


def load_manifest(path: Path, languages) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise ValueError(f"Manifest {path} thiếu danh sách items.")
    out, seen = [], set()
    for i, item in enumerate(items):
        if not (isinstance(item, dict) and isinstance(item.get("key"), str) and isinstance(item.get("text"), str)
                and item.get("language") in LANGUAGES and item.get("voice_id") in NARRATOR_VOICES):
            raise ValueError(f"Manifest {path}: mục {i} sai định dạng (cần key, text, language vi/en/zh, voice_id male/female).")
        ident = (item["text"], item["language"], item["voice_id"])
        if item["language"] in languages and ident not in seen:
            seen.add(ident)
            out.append(item)
    return out


async def precompute(s: Settings, items: list[dict], *, tts=None, concurrency: int = 2) -> dict[str, dict[str, int]]:
    """Tạo trước âm thanh trong tiến trình, ghi vào cùng runtime DB và thư mục cache với backend thật."""
    from .core.exceptions import AppError
    from .database.database import get_engine, runtime_sessions, runtime_url
    from .services.narration_service import NarrationService

    if not s.tts_cache_enabled:
        raise ValueError("Cần TTS_CACHE_ENABLED=true để tái sử dụng âm thanh tạo trước.")
    if s.runtime_db_path is None and not runtime_url(s):
        raise ValueError("Cần RUNTIME_DB_PATH hoặc OPERATIONS_DATABASE_URL để không ghi bảng narrations vào CSDL kho.")
    # Edge lỗi một lần không được làm các mục sau rơi thẳng sang Piper trong thời gian nghỉ.
    s = s.model_copy(update={"edge_cooldown_s": 0})
    tts = tts or TTSService(s)
    service = NarrationService(s, tts)
    sessions = runtime_sessions(s.runtime_db_path, get_engine(s.database_url), runtime_url(s))
    stats: dict[str, dict[str, int]] = {}
    gate = asyncio.Semaphore(max(1, concurrency))

    async def one(item: dict) -> None:
        lang, voice_id, text = item["language"], item["voice_id"], item["text"]
        counts = stats.setdefault(lang, {"made": 0, "cached": 0, "fell_back": 0, "failed": 0})
        async with gate:
            try:
                if len(text) > MAX_NARRATION_CHARS:
                    raise ValueError(f"văn bản {len(text)} ký tự, vượt {MAX_NARRATION_CHARS}")
                expected = tts.resolve_voice(lang, voice_id).provider
                with sessions() as db:
                    result = await service.generate(db, text, lang, voice_id)
            except (AppError, ValueError) as error:
                counts["failed"] += 1
                code = getattr(error, "code", "")
                print(f"{lang}/{item['key']} ({voice_id}): lỗi {code} {error}".rstrip(), file=sys.stderr, flush=True)
                return
        if result["provider"] != expected:
            counts["fell_back"] += 1
            print(f"{lang}/{item['key']} ({voice_id}): {expected} lỗi, đã chuyển sang {result['provider']}", file=sys.stderr, flush=True)
        else:
            counts["cached" if result["cached"] else "made"] += 1

    try:
        await asyncio.gather(*(one(item) for item in items))
    finally:
        sessions.kw["bind"].dispose()
    return stats


def precompute_audio(s: Settings, languages, manifest: Path | None = None, *, tts=None, concurrency: int = 2) -> bool:
    if not s.tts_cache_enabled:
        raise ValueError("Cần TTS_CACHE_ENABLED=true để tái sử dụng âm thanh tạo trước.")
    with tempfile.TemporaryDirectory() as tmp:
        if manifest is None:
            api_data, manifest = Path(tmp) / "api-data.json", Path(tmp) / "manifest.json"
            dump_api_data(s, api_data)
            build_manifest(api_data, manifest)
        items = load_manifest(manifest, languages)
    print(f"Nhà cung cấp {s.tts_provider}: {len(items)} bài thuyết minh cần chuẩn bị.", flush=True)
    stats = asyncio.run(precompute(s, items, tts=tts, concurrency=concurrency))
    all_ok = True
    for lang in languages:
        c = stats.get(lang, {"made": 0, "cached": 0, "fell_back": 0, "failed": 0})
        print(f"{lang}: tạo {c['made']}, lấy cache {c['cached']}, chuyển sang giọng dự phòng {c['fell_back']}, lỗi {c['failed']}", flush=True)
        all_ok &= c["failed"] == 0 and c["fell_back"] == 0
    return all_ok


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("setup-models")
    setup.add_argument("--reranker", action="store_true")
    commands.add_parser("build-index")
    commands.add_parser("check")
    audio = commands.add_parser("precompute-audio", help="tạo trước thuyết minh cố định (không cần backend đang chạy)")
    audio.add_argument("--languages", nargs="+", choices=LANGUAGES, default=list(LANGUAGES))
    audio.add_argument("--manifest", type=Path, help="manifest có sẵn (bỏ qua bước dựng bằng frontend)")
    audio.add_argument("--concurrency", type=int, default=2, help="số bài tạo cùng lúc (mặc định 2)")
    args = parser.parse_args()
    try:
        s = settings()
        if args.command == "setup-models":
            setup_models(s, args.reranker)
            build_index(s)
        elif args.command == "build-index":
            build_index(s)
        elif args.command == "precompute-audio":
            return 0 if precompute_audio(s, args.languages, args.manifest, concurrency=args.concurrency) else 1
        else:
            print(json.dumps(check(s), ensure_ascii=False, indent=2))
    except (OSError, ValueError, ImportError, httpx.HTTPError, subprocess.CalledProcessError) as error:
        print(f"{args.command}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
