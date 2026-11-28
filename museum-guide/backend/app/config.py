"""Cấu hình ứng dụng. Mọi khoá bí mật chỉ đọc từ biến môi trường / .env, KHÔNG hardcode."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]  # thư mục dự án


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", str(ROOT / "backend/.env")), extra="ignore")

    ollama_api_key: SecretStr = Field(default=SecretStr(""))
    offline_mode: bool = True
    ollama_host: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:3b"
    llm_timeout_s: float = 120
    llm_max_retries: int = 0
    llm_context_tokens: int = Field(default=8192, ge=4096, le=32768)
    local_fast_mode: bool = True
    chat_cache_ttl_s: int = Field(default=600, ge=0)

    elevenlabs_api_key: SecretStr = Field(default=SecretStr(""))
    elevenlabs_model: str = "eleven_flash_v2_5"
    elevenlabs_voice_vi: str = "JBFqnCBsd6RMkjVDRZzb"
    elevenlabs_voice_en: str = "JBFqnCBsd6RMkjVDRZzb"
    elevenlabs_voice_zh: str = "JBFqnCBsd6RMkjVDRZzb"
    tts_provider: Literal["piper", "kokoro", "elevenlabs"] = "piper"
    tts_voice_dir: Path = ROOT / "data/models/piper"
    tts_voice_vi: str = "vi_VN-vais1000-medium"
    tts_voice_en: str = "en_US-lessac-medium"
    tts_voice_zh: str = "zh_CN-huayan-medium"
    tts_local_url: str = "http://127.0.0.1:8880"
    kokoro_model: str = "kokoro"
    kokoro_revision: str = "v1.0"
    kokoro_voice_en: str = "af_sarah"
    kokoro_voice_zh: str = "zf_xiaobei"
    tts_cache_enabled: bool = True
    tts_chunk_chars: int = Field(default=450, ge=2, le=4000)
    tts_timeout_s: float = 45

    database_url: str = f"sqlite:///{ROOT / 'data/museum.db'}"
    runtime_db_path: Path | None = ROOT / "data/runtime/state.db"
    account_secure_cookies: bool = False
    cors_origins: str = "http://localhost:5173"
    max_request_bytes: int = 20000
    max_narration_request_bytes: int = 65536
    max_message_chars: int = 800
    retrieval_top_k: int = 6
    embedding_backend: Literal["onnx", "tfidf"] = "onnx"
    embedding_model: str = "intfloat/multilingual-e5-small"
    embedding_path: Path = ROOT / "data/models/e5"
    vector_db_path: Path = ROOT / "data/chroma"
    ai_cpu_threads: int = Field(default=2, ge=1, le=16)
    rag_retrieval_mode: Literal["sparse", "dense", "hybrid"] = "hybrid"
    rag_sparse_top_k: int = Field(default=100, ge=1, le=500)
    rag_dense_top_k: int = Field(default=20, ge=1, le=100)
    rag_rrf_k: int = Field(default=60, ge=1, le=1000)
    rag_rerank_enabled: bool = False
    rerank_model: str = "BAAI/bge-reranker-v2-m3"
    rerank_path: Path = ROOT / "data/models/reranker"
    rag_rerank_top_k: int = Field(default=12, ge=1, le=50)
    rag_rerank_timeout_s: float = Field(default=15, gt=0, le=120)
    rag_final_top_k: int = Field(default=5, ge=1, le=20)
    # Cổng bằng chứng, nhánh không có khái niệm đặc thù: cho qua khi một đoạn top-3 có độ phủ >= dense_cov
    # và cosine E5 >= dense_min. Chọn bằng grid search trên tests/evaluation/*.json (xem RAG_WORKLOG.md).
    rag_gate_dense_min: float = Field(default=0.85, ge=0, le=1)
    rag_gate_dense_cov: float = Field(default=0.70, ge=0, le=1)
    audio_cache_dir: str = str(ROOT / "data/audio_cache")
    images_root: str = str(ROOT)

    @field_validator("embedding_backend", mode="before")
    @classmethod
    def migrate_embedding_backend(cls, value: str) -> str:
        return "onnx" if value == "sbert" else value

    @property
    def local_llm(self) -> bool:
        url = urlparse(self.ollama_host)
        return url.scheme in {"http", "https"} and url.hostname in {"localhost", "127.0.0.1", "::1"} and not url.username and not url.password

    @property
    def offline_ollama_allowed(self) -> bool:
        model = self.ollama_model.lower()
        return self.local_llm and not (model.endswith(("-cloud", ":cloud")) or "ollama.com/" in model)

    @property
    def effective_ollama_model(self) -> str:
        """Gọi trực tiếp ollama.com thì dùng tên model không có hậu tố '-cloud' (theo docs Ollama)."""
        m = self.ollama_model
        if self.ollama_host.rstrip("/").endswith("ollama.com") and m.endswith("-cloud"):
            return m[: -len("-cloud")]
        return m

    def voice_for(self, lang: str) -> str:
        return {"vi": self.elevenlabs_voice_vi, "en": self.elevenlabs_voice_en, "zh": self.elevenlabs_voice_zh}.get(
            lang, self.elevenlabs_voice_en
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
