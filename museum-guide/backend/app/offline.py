"""Chuẩn bị tài nguyên, làm chỉ mục và tạo thuyết minh qua API nội bộ."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import httpx

from .config import Settings
from .knowledge_import import reindex
from .services.tts_service import TTSService

LANGUAGES = ("vi", "en", "zh")
INTRO_NARRATION_TITLES = {"vi": "Tượng Chủ tịch Hồ Chí Minh", "en": "Statue of President Ho Chi Minh", "zh": "胡志明主席雕像"}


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
                    "chroma_file": (s.vector_db_path / "chroma.sqlite3").is_file(),
                    "reranker_file": (s.rerank_path / "onnx/model_quantized.onnx").is_file()}
    with httpx.Client(timeout=2, trust_env=False) as client:
        if s.llm_provider == "groq":
            result["ollama"] = "không dùng (Groq API)"
            result["groq"] = "API key đã cấu hình; hạn mức kiểm tra khi gọi LLM" if s.groq_api_key.get_secret_value() else "chưa có GROQ_API_KEY"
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


def localized(value, lang):
    return (value.get(lang) or value.get("vi")) if isinstance(value, dict) else value


def narrations(zones, lang: str, selected: str | None):
    for zone, data in zones.items():
        if selected and zone != selected:
            continue
        if data["kind"] == "story":
            for item in data["stories"]:
                yield f"{zone}/{item['id']}", localized(item["title"], lang), localized(item["body"], lang)
            for item in data["events"]:
                yield f"{zone}/{item['event_id']}", localized(item["title_i18n"], lang), [localized(item["summary_i18n"], lang)]
        elif data["kind"] == "place":
            yield zone, localized(data["title_i18n"], lang), localized(data["paragraphs_i18n"], lang)
        elif zone == "museum":
            hall = data["topics"]
            intro = hall["intro"]
            yield f"museum/{intro['id']}", INTRO_NARRATION_TITLES[lang], localized(intro["paragraphs"], lang)
            for topic in hall["topics"]:
                for item in topic["items"]:
                    paragraphs = localized(item["paragraphs"], lang)
                    if paragraphs:
                        yield f"museum/{topic['id']}/{item['id']}", localized(item["label"], lang), paragraphs


def pregenerate(s: Settings, port: int, languages: list[str], zone: str | None) -> bool:
    zones = json.loads((Path(s.images_root) / "knowledge_base/zones.json").read_text(encoding="utf-8"))
    if zone and zone not in zones:
        raise ValueError(f"Khu vực không có trong kho: {zone}")
    all_ok = True
    with httpx.Client(base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=max(10, s.tts_timeout_s * 6)) as client:
        health = client.get("/api/health")
        health.raise_for_status()
        tts = health.json()["tts"]
        if tts["provider"] not in {"piper", "kokoro"}:
            raise ValueError("Tạo trước âm thanh yêu cầu backend đang chạy với Piper hoặc Kokoro cục bộ.")
        if not tts.get("cache_enabled", True):
            raise ValueError("Cần TTS_CACHE_ENABLED=true để tái sử dụng âm thanh tạo trước.")
        available = tts["languages"]
        for language in languages:
            made = cached = failed = 0
            if not available.get(language):
                print(f"{language}: chưa có giọng cục bộ", file=sys.stderr)
                all_ok = False
                continue
            for item_id, title, paragraphs in narrations(zones, language, zone):
                text = " ".join(f"{title}. {' '.join(paragraphs)}".split())[:7900]
                r = client.post("/api/narration/generate", json={"text": text, "language": language})
                if not r.is_success:
                    failed += 1
                    print(f"{language}/{item_id}: HTTP {r.status_code}", file=sys.stderr)
                elif r.json()["cached"]:
                    cached += 1
                else:
                    made += 1
            print(f"{language}: tạo {made}, lấy cache {cached}, lỗi {failed}", flush=True)
            all_ok &= failed == 0
    return all_ok


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("setup-models")
    setup.add_argument("--reranker", action="store_true")
    commands.add_parser("build-index")
    commands.add_parser("check")
    audio = commands.add_parser("precompute-audio")
    audio.add_argument("--port", type=int, default=int(os.getenv("MG_PORT", "8077")))
    audio.add_argument("--languages", nargs="+", choices=LANGUAGES, default=LANGUAGES)
    audio.add_argument("--zone")
    args = parser.parse_args()
    try:
        s = settings()
        if args.command == "setup-models":
            setup_models(s, args.reranker)
            build_index(s)
        elif args.command == "build-index":
            build_index(s)
        elif args.command == "precompute-audio":
            return 0 if pregenerate(s, args.port, args.languages, args.zone) else 1
        else:
            print(json.dumps(check(s), ensure_ascii=False, indent=2))
    except (OSError, ValueError, ImportError, httpx.HTTPError, subprocess.CalledProcessError) as error:
        print(f"{args.command}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
