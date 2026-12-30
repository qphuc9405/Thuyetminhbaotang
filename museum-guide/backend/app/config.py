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
    llm_provider: Literal["ollama", "ollama_cloud", "groq", "gemini"] = "ollama"
    # Ollama Cloud gọi thẳng https://ollama.com/v1 bằng OLLAMA_API_KEY (không cần cài Ollama), trả tiền theo token.
    # Khác LLM_PROVIDER=ollama ở chỗ dùng được agent và tool như Groq/Gemini.
    ollama_cloud_base_url: str = "https://ollama.com/v1"
    ollama_cloud_model: str = "gpt-oss:120b"
    ollama_cloud_small_model: str = "gpt-oss:20b"  # việc ngắn: viết lại câu hỏi nối tiếp
    ollama_cloud_fallback_models: str = ""  # cách nhau bằng dấu phẩy, vd. "gpt-oss:20b"
    groq_api_key: SecretStr = Field(default=SecretStr(""))
    # Gemini qua endpoint tương thích OpenAI của Google AI Studio (cùng định dạng chat/completions như Groq).
    gemini_api_key: SecretStr = Field(default=SecretStr(""))
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    gemini_model: str = "gemini-3.5-flash-lite"  # 12/2026: gemini-2.5-flash không còn cho tài khoản mới
    gemini_fallback_models: str = ""  # cách nhau bằng dấu phẩy, vd. "gemini-2.5-flash-lite"
    # Gemini dùng một mức suy luận cố định (không theo mức Groq của từng loại câu); "none" tắt suy luận.
    gemini_reasoning_effort: Literal["none", "low", "medium", "high"] = "low"
    # Khi nhà cung cấp chính (Groq hoặc Gemini) hết hạn mức (429): tự chuyển sang nhà cung cấp còn lại nếu có khoá.
    # Model bị 429 được khoá tạm theo Retry-After (hoặc llm_rate_limit_cooldown_s), hết hạn thì tự quay lại.
    llm_cloud_failover: bool = True
    llm_rate_limit_cooldown_s: float = Field(default=60.0, ge=0)
    # Model trả 5xx (503 quá tải...) khi còn model/nhà cung cấp khác: chuyển ngay và tạm tránh model đó chừng này giây.
    llm_overload_cooldown_s: float = Field(default=30.0, ge=0)
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = "openai/gpt-oss-120b"
    groq_reasoning_effort: Literal["low", "medium", "high"] = "medium"
    # Viết lại câu nối tiếp thành câu độc lập bằng model nhỏ, CHỈ để truy xuất (câu gửi model chính giữ nguyên).
    # llama-3.1-8b-instant (gợi ý trong lộ trình) không có trong tài khoản Groq hiện tại (12/2026), nên mặc định gpt-oss-20b.
    groq_rewrite_model: str = "openai/gpt-oss-20b"
    offline_mode: bool = False
    ollama_host: str = "http://127.0.0.1:11434"
    ollama_model: str = "gpt-oss:120b-cloud"
    llm_timeout_s: float = 120
    llm_max_retries: int = 0
    llm_context_tokens: int = Field(default=8192, ge=4096, le=32768)
    local_fast_mode: bool = True
    rag_guide_mode: bool = True
    rag_query_rewrite: bool = False
    # v1: prompt hiện hành (giữ để A/B); v2: services/prompts.py, dùng chung cho Groq và Ollama ở guide mode.
    rag_prompt_version: Literal["v1", "v2"] = "v1"
    # Agentic RAG hai pha: pha 1 model gọi tool cục bộ để gom bằng chứng, pha 2 là pipeline hiện có.
    # first: agent biết danh mục bảo tàng, chạy TRƯỚC cổng bằng chứng khi cần (cổng chặn, câu hỏi về khu/hiện vật
    #        khác nơi đang đứng, câu giải thích/so sánh/kể chuyện); câu tra cứu đơn giản vẫn đi đường nhanh.
    # auto/always: cách cũ, agent chỉ chạy SAU khi cổng đã cho qua. off: tắt.
    rag_agent_mode: Literal["off", "auto", "always", "first"] = "first"
    # Ngữ cảnh câu "vì sao": v1 giữ cách chọn cũ (4 đoạn đầu, chỉ thêm đoạn đã duyệt khi chưa có);
    # v2 lấy nhóm ứng viên sâu hơn, bỏ bản tin trùng lặp, không đếm "vĩ/vị" là "vì", và giữ tới hai đoạn
    # reviewed_verified có từ nối nguyên nhân từ các nguồn khác nhau (Q200-008/025 sau khi duyệt WEB021/022).
    rag_cause_context: Literal["v1", "v2"] = "v2"
    # Bước hiểu câu hỏi bằng LLM (services/museum_intent.py): khi luật chưa nhận ra câu hỏi về bảo tàng (có gì, ở đâu,
    # đi đâu, gợi ý theo sở thích), một lần gọi model chính (Ollama hoặc Groq) chọn loại câu và mã mục trên bản đồ.
    # Lỗi hoặc quá giờ -> giữ kết quả của luật như trước.
    museum_router: Literal["off", "on"] = "on"
    museum_router_timeout_s: float = Field(default=15.0, ge=1.0, le=60.0)
    # Trợ lý hiểu bảo tàng (services/museum_concierge.py): câu hỏi về bảo tàng, vé, lượt tham quan, lịch sử trò
    # chuyện, chào hỏi được model tự suy luận và tự viết từ bản đồ bảo tàng + trạng thái ứng dụng; mẫu câu cũ chỉ
    # còn là dự phòng khi model lỗi. off: quay về cách cũ (luật + mẫu câu).
    museum_concierge: Literal["off", "on"] = "on"
    museum_concierge_timeout_s: float = Field(default=25.0, ge=2.0, le=90.0)
    rag_agent_max_rounds: int = 3
    rag_agent_budget_s: float = 8.0
    rag_agent_max_passages: int = 8
    groq_reasoning_agent: Literal["low", "medium", "high"] = "low"
    # Bước C: mức suy luận theo loại câu, model dự phòng khi 429, giới hạn song song, làm nóng cache.
    groq_reasoning_fact: Literal["low", "medium", "high"] = "low"
    groq_reasoning_explain: Literal["low", "medium", "high"] = "medium"
    # Câu có kiểm actor/quote (Bước 7): mức medium hay tiêu hết trần 2.048 token cho suy luận, JSON rỗng (400).
    groq_reasoning_actor: Literal["low", "medium", "high"] = "low"
    groq_fact_max_tokens: int = 900
    groq_fallback_models: str = ""  # danh sách cách nhau bằng dấu phẩy, vd. "openai/gpt-oss-20b"
    # Khi mọi model Groq hết hạn mức (429): gọi model Ollama CỤC BỘ này (OLLAMA_HOST phải là loopback), vd. "qwen2.5:3b".
    # Rỗng = tắt (giữ hành vi cũ: báo model không khả dụng). Câu trả lời vẫn qua đủ bước kiểm nguồn của RAG.
    llm_local_fallback_model: str = ""
    # Máy GPU riêng (Ollama, thường nối qua đường hầm SSH, vd. http://llm-tunnel:11434) được gọi TRƯỚC Groq/Gemini.
    # Máy không phản hồi thì đánh dấu tạm hỏng LLM_GPU_RETRY_S giây và dùng chuỗi cloud như thường. Rỗng = tắt.
    llm_gpu_host: str = ""
    llm_gpu_model: str = "qwen3:4b-instruct-2507-q4_K_M"
    llm_gpu_connect_timeout_s: float = Field(default=4.0, gt=0, le=30)
    llm_gpu_retry_s: float = Field(default=60.0, ge=5, le=3600)
    llm_max_concurrency: int = 2
    chat_prewarm: bool = False
    chat_prewarm_delay_s: float = 4.0
    chat_prewarm_langs: str = "vi"
    rag_query_rewrite_timeout_s: float = 1.5
    embedding_strategy: Literal["body", "historical_passages"] = "body"
    chat_cache_ttl_s: int = Field(default=600, ge=0)

    elevenlabs_api_key: SecretStr = Field(default=SecretStr(""))
    elevenlabs_model: str = "eleven_flash_v2_5"
    elevenlabs_voice_vi: str = "JBFqnCBsd6RMkjVDRZzb"
    elevenlabs_voice_en: str = "JBFqnCBsd6RMkjVDRZzb"
    elevenlabs_voice_zh: str = "JBFqnCBsd6RMkjVDRZzb"
    tts_provider: Literal["piper", "kokoro", "elevenlabs", "edge", "azure", "tinyvoca"] = "piper"
    # Edge TTS (giọng neural Microsoft, cần mạng, không cần khoá). Lỗi mạng → tự đọc bằng Piper.
    # Azure AI Speech (REST chính thức, cần khoá + vùng) dùng CÙNG tên giọng EDGE_VOICE_* và EDGE_RATE bên dưới.
    edge_voice_vi_male: str = "vi-VN-NamMinhNeural"
    edge_voice_vi_female: str = "vi-VN-HoaiMyNeural"
    edge_voice_en_male: str = "en-US-GuyNeural"
    edge_voice_en_female: str = "en-US-JennyNeural"
    edge_voice_zh_male: str = "zh-CN-YunxiNeural"
    edge_voice_zh_female: str = "zh-CN-XiaoxiaoNeural"
    edge_rate: str = "+0%"
    # Đo 14/12: khoảng một nửa kết nối Edge bị đóng 1006 trước khi có âm thanh, nên thử lại nhiều hơn.
    edge_retries: int = Field(default=4, ge=1, le=6)
    # Chờ tối đa giữa hai gói âm thanh. Đo 14/12: gói đầu có lúc về sau 7-11 s, nên 8 s làm Edge bị coi là hỏng
    # và rơi sang Piper (chỉ có giọng nữ) dù nhân vật là nam.
    edge_attempt_timeout_s: float = Field(default=20.0, gt=0, le=60)
    # Edge tạo âm thanh chậm hơn đọc: bài dài được chia đoạn và gọi song song rồi nối MP3.
    edge_chunk_chars: int = Field(default=300, ge=80, le=3000)
    edge_concurrency: int = Field(default=4, ge=1, le=8)
    # Sau khi Edge lỗi: đọc thẳng bằng Piper trong khoảng này để khách không phải chờ lại.
    edge_cooldown_s: float = Field(default=120.0, ge=0)
    # Azure AI Speech: khoá và vùng (vd. southeastasia) chỉ đặt trong .env, không ghi vào code/log.
    azure_speech_key: SecretStr = Field(default=SecretStr(""))
    azure_speech_region: str = ""
    azure_output_format: str = "audio-24khz-48kbitrate-mono-mp3"
    # Một lần gọi REST tối đa 10 phút âm thanh; chia đoạn vừa phải để gọi song song và thử lại từng đoạn.
    azure_chunk_chars: int = Field(default=1500, ge=80, le=5000)
    # Gói F0 giới hạn số yêu cầu mỗi phút, nên mặc định chỉ 2 đoạn song song.
    azure_concurrency: int = Field(default=2, ge=1, le=8)
    azure_retries: int = Field(default=3, ge=1, le=6)
    tts_voice_dir: Path = ROOT / "data/models/piper"
    tts_voice_vi: str = "vi_VN-vais1000-medium"
    # Giọng Piper cho nhân vật nam tiếng Việt; để trống thì dùng TTS_VOICE_VI.
    tts_voice_vi_male: str = ""
    tts_voice_en: str = "en_US-lessac-medium"
    tts_voice_zh: str = "zh_CN-huayan-medium"
    tts_local_url: str = "http://127.0.0.1:8880"
    kokoro_model: str = "kokoro"
    kokoro_revision: str = "v1.0"
    kokoro_voice_en: str = "af_sarah"
    kokoro_voice_zh: str = "zf_xiaobei"
    # TinyVoca-Vi (ONNX, chạy cục bộ): TTS_PROVIDER=tinyvoca đọc tiếng Việt giọng NỮ bằng TinyVoca;
    # giọng nam tiếng Việt và tiếng Anh/Trung vẫn đọc bằng Piper.
    tinyvoca_model: Path = Path("~/tinyvoca_ws/tiny-voca-vi/models/tiny-voca-v0.2.2.onnx")
    # Thư mục chứa gói tiny_voca_vi (bộ G2P). Để trống: lấy <thư mục repo>/src cạnh thư mục models.
    tinyvoca_src: str = ""
    # v0.2.2: 0 Mai Anh (mặc định), 1 Quỳnh Anh, 2 Trúc Ly.
    tinyvoca_voice_id: int = Field(default=0, ge=0, le=7)
    # Giọng NAM: model TinyVoca có giọng nam (v0.2.3/v0.2.4: voice 0 là nam). Để trống thì nhân vật nam đọc bằng Piper.
    tinyvoca_model_male: str = ""
    tinyvoca_voice_id_male: int = Field(default=0, ge=0, le=7)
    tinyvoca_speed: float = Field(default=1.0, ge=0.7, le=1.5)
    tinyvoca_pitch_shift: float = Field(default=0.0, ge=-4, le=4)
    tinyvoca_pause: float = Field(default=1.0, ge=0.5, le=2.0)
    tts_cache_enabled: bool = True
    tts_chunk_chars: int = Field(default=450, ge=2, le=4000)
    tts_timeout_s: float = 45

    database_url: str = f"sqlite:///{ROOT / 'data/museum.db'}"
    runtime_db_path: Path | None = ROOT / "data/runtime/state.db"
    account_secure_cookies: bool = False
    # Email được làm quản trị, cách nhau bằng dấu phẩy. Để trống: không lọc theo email (vẫn tối đa 2 admin).
    # Tài khoản role=admin có email ngoài danh sách chỉ được dùng như khách tham quan.
    admin_emails: str = ""
    # PostgreSQL cho dữ liệu nghiệp vụ, vd. postgresql+psycopg://museum:matkhau@127.0.0.1:5432/museum_guide.
    # Để trống thì dùng tệp SQLite RUNTIME_DB_PATH (chạy thử, kiểm thử).
    operations_database_url: SecretStr | None = None
    require_ticket_access: bool = False
    # Cổng VNPAY (services/vnpay.py). Thiếu mã website hoặc khóa ký thì dùng thanh toán mô phỏng.
    vnpay_tmn_code: str = ""
    vnpay_hash_secret: SecretStr = Field(default=SecretStr(""))
    vnpay_payment_url: str = "https://sandbox.vnpayment.vn/paymentv2/vpcpay.html"
    # Để trống: origin đầu tiên trong CORS_ORIGINS + /payment-result.
    vnpay_return_url: str = ""
    # true: xác nhận đơn ngay từ kết quả đã kiểm chữ ký trên trang trả về, dùng khi VNPAY không gọi được IPN (localhost).
    vnpay_confirm_on_return: bool = False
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
    # và cosine E5 >= dense_min. Chọn bằng grid search trên tests/evaluation/*.json (xem museum-guide/docs/RAG_EVALUATION_REPORT.md).
    # Bước 7: câu cause/historical_explanation/comparison ghi actor + quote cho mỗi statement, kiểm bằng code.
    rag_actor_check: bool = True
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
        return self.local_llm and not self.cloud_llm

    @property
    def cloud_llm(self) -> bool:
        if self.openai_compatible_llm:
            return True
        model = self.ollama_model.lower()
        host = urlparse(self.ollama_host).hostname or ""
        return host == "ollama.com" or model.endswith(("-cloud", ":cloud")) or "ollama.com/" in model

    @property
    def effective_llm_model(self) -> str:
        if self.llm_provider == "gemini":
            return self.gemini_model
        if self.llm_provider == "ollama_cloud":
            return self.ollama_cloud_model
        return self.groq_model if self.llm_provider == "groq" else self.effective_ollama_model

    @property
    def llm_host(self) -> str:
        if self.llm_provider == "gemini":
            return self.gemini_base_url
        if self.llm_provider == "ollama_cloud":
            return self.ollama_cloud_base_url
        return self.groq_base_url if self.llm_provider == "groq" else self.ollama_host

    @property
    def openai_compatible_llm(self) -> bool:
        """Ollama Cloud, Groq hoặc Gemini: cùng API chat/completions kiểu OpenAI, có tool và reasoning_effort."""
        return self.llm_provider in ("ollama_cloud", "groq", "gemini")

    def cloud_providers(self) -> list[str]:
        """Thứ tự nhà cung cấp cloud có khoá: nhà cung cấp chính trước, nhà còn lại sau (nếu bật failover).
        Ollama Cloud tính tiền theo token nên chỉ được gọi khi chọn làm nguồn chính, không tự làm dự phòng."""
        if not self.openai_compatible_llm or self.offline_mode:
            return []
        order = [self.llm_provider] + ([p for p in ("groq", "gemini") if p != self.llm_provider]
                                       if self.llm_cloud_failover else [])
        keys = {"ollama_cloud": self.ollama_api_key, "groq": self.groq_api_key, "gemini": self.gemini_api_key}
        return [p for p in order if keys[p].get_secret_value()]

    @property
    def llm_configured(self) -> bool:
        if self.openai_compatible_llm:
            return bool(self.cloud_providers())
        return self.offline_ollama_allowed if self.offline_mode else bool(self.ollama_api_key.get_secret_value()) or self.local_llm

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
