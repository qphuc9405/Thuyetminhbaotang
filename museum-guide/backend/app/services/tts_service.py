"""Bộ điều hợp TTS cục bộ và ElevenLabs theo cấu hình."""
from __future__ import annotations

import asyncio
import hashlib
import io
import re
import wave
from dataclasses import dataclass
from functools import lru_cache
from importlib.metadata import version
from pathlib import Path
from threading import Lock
from typing import Protocol
from urllib.parse import urlparse

import httpx

from ..config import Settings
from ..core.exceptions import ConfigError, TTSUnavailable

API = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
LEGACY_VOICES = {"EXAVITQu4vr4xnSDxMaL", "JBFqnCBsd6RMkjVDRZzb"}
PIPER_LOCK = Lock()


@dataclass(frozen=True)
class Voice:
    provider: str
    model: str
    voice_id: str
    revision: str


class TTSProvider(Protocol):
    def resolve_voice(self, language: str, voice_id: str | None) -> Voice: ...
    async def synthesize(self, text: str, language: str, voice_id: str | None = None, *,
                         voice: Voice | None = None, pcm: bool = False) -> bytes: ...


@lru_cache(maxsize=12)
def voice_revision(model: Path, model_stat: tuple, config_stat: tuple) -> str:
    config = Path(f"{model}.json")
    digest = hashlib.sha256()
    with model.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    digest.update(config.read_bytes())
    return f"{version('piper-tts')}:{digest.hexdigest()}"


@lru_cache(maxsize=6)
def load_piper(model: Path, revision: str):
    import json
    import onnxruntime as ort
    from piper import PiperVoice
    from piper.config import PiperConfig

    config = PiperConfig.from_dict(json.loads(Path(f"{model}.json").read_text()))
    if str(config.phoneme_type.value) not in {"espeak", "text"}:
        raise ValueError("Voice yêu cầu dữ liệu bổ sung ngoài gói Piper.")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    session = ort.InferenceSession(str(model), sess_options=opts, providers=["CPUExecutionProvider"])
    return PiperVoice(session=session, config=config, download_dir=model.parent)


def piper_wav(model: Path, revision: str, text: str) -> bytes:
    with PIPER_LOCK:
        voice = load_piper(model, revision)
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav:
            voice.synthesize_wav(text, wav)
        return buffer.getvalue()


class TTSService:
    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None):
        self.s = settings
        self._transport = transport

    def available(self) -> bool:
        return any(self.languages.values())

    @property
    def languages(self) -> dict[str, bool]:
        out = {}
        for lang in ("vi", "en", "zh"):
            try:
                voice = self.resolve_voice(lang, None)
            except (ConfigError, TTSUnavailable):
                out[lang] = False
            else:
                out[lang] = bool(voice.voice_id)
        return out

    def resolve_voice(self, language: str, voice_id: str | None) -> Voice:
        if language not in {"vi", "en", "zh"}:
            raise TTSUnavailable("Ngôn ngữ chưa có giọng đọc.", code="tts_voice_unavailable")
        provider = self.s.tts_provider
        if provider == "elevenlabs":
            if self.s.offline_mode:
                raise ConfigError("Chế độ offline chặn ElevenLabs.", code="tts_offline_config")
            if not self.s.elevenlabs_api_key.get_secret_value():
                raise ConfigError("Chưa cấu hình ELEVENLABS_API_KEY.", code="elevenlabs_key_missing")
            if voice_id and not re.fullmatch(r"[A-Za-z0-9]{8,40}", voice_id):
                raise TTSUnavailable("Voice không hợp lệ.", code="tts_voice_unavailable")
            return Voice(provider, self.s.elevenlabs_model, voice_id or self.s.voice_for(language), "pcm24000-v1")

        if provider == "kokoro" and language != "vi":
            url = urlparse(self.s.tts_local_url)
            if url.scheme not in {"http", "https"} or url.hostname not in {"localhost", "127.0.0.1", "::1"}:
                raise ConfigError("Kokoro cần địa chỉ HTTP loopback.", code="tts_offline_config")
            configured = getattr(self.s, f"kokoro_voice_{language}")
            model, revision = self.s.kokoro_model, self.s.kokoro_revision
        else:
            provider, model = "piper", "piper-onnx"
            configured = getattr(self.s, f"tts_voice_{language}")
            revision = ""
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", configured) or (voice_id and voice_id not in LEGACY_VOICES | {configured}):
            raise TTSUnavailable("Voice không khả dụng cho ngôn ngữ này.", code="tts_voice_unavailable")
        if provider == "piper":
            path = self.s.tts_voice_dir / f"{configured}.onnx"
            try:
                stamps = [(p.stat().st_size, p.stat().st_mtime_ns) for p in (path, Path(f"{path}.json"))]
                revision = voice_revision(path, *stamps)
            except (OSError, ImportError) as exc:
                raise TTSUnavailable(f"Chưa chuẩn bị giọng Piper {configured}.", code="tts_voice_unavailable") from exc
        return Voice(provider, model, configured, revision)

    async def synthesize(self, text: str, language: str, voice_id: str | None = None, *,
                         voice: Voice | None = None, pcm: bool = False) -> bytes:
        voice = voice or self.resolve_voice(language, voice_id)
        if voice.provider == "piper":
            try:
                return await asyncio.wait_for(asyncio.to_thread(
                    piper_wav, self.s.tts_voice_dir / f"{voice.voice_id}.onnx", voice.revision, text), self.s.tts_timeout_s)
            except TimeoutError as exc:
                raise TTSUnavailable("Piper quá thời gian chờ.", code="tts_timeout") from exc
            except Exception as exc:
                raise TTSUnavailable("Piper không tạo được giọng nói.", code="tts_failed") from exc
        if voice.provider == "kokoro":
            return await self._kokoro(text, voice)
        return await self._elevenlabs(text, language, voice, pcm)

    async def _kokoro(self, text: str, voice: Voice) -> bytes:
        async with httpx.AsyncClient(timeout=self.s.tts_timeout_s, transport=self._transport, trust_env=False) as client:
            try:
                response = await client.post(self.s.tts_local_url.rstrip("/") + "/v1/audio/speech", json={
                    "model": voice.model, "input": text, "voice": voice.voice_id, "response_format": "wav",
                })
                response.raise_for_status()
            except httpx.TimeoutException as exc:
                raise TTSUnavailable("Kokoro quá thời gian chờ.", code="tts_timeout") from exc
            except httpx.HTTPError as exc:
                raise TTSUnavailable("Không nhận được âm thanh từ Kokoro.", code="tts_network_error") from exc
        return response.content

    async def _elevenlabs(self, text: str, language: str, voice: Voice, pcm: bool) -> bytes:
        key = self.s.elevenlabs_api_key.get_secret_value()
        if not key:
            raise ConfigError("Chưa cấu hình ELEVENLABS_API_KEY.", code="elevenlabs_key_missing")
        url = API.format(voice_id=voice.voice_id)
        params = {"output_format": "pcm_24000" if pcm else "mp3_44100_128"}
        headers = {"xi-api-key": key, "Content-Type": "application/json", "Accept": "*/*" if pcm else "audio/mpeg"}
        body = {"text": text, "model_id": voice.model, "language_code": language}
        async with httpx.AsyncClient(timeout=self.s.tts_timeout_s, transport=self._transport) as client:
            for attempt in (1, 2):
                try:
                    r = await client.post(url, params=params, headers=headers, json=body)
                except httpx.TimeoutException:
                    raise TTSUnavailable("Dịch vụ giọng nói quá thời gian chờ.", code="tts_timeout")
                except httpx.HTTPError:
                    raise TTSUnavailable("Không kết nối được dịch vụ giọng nói.", code="tts_network_error")
                if r.status_code == 200 and r.content:
                    return r.content
                if r.status_code in (400, 422) and "language_code" in body and attempt == 1:
                    body.pop("language_code")  # một số voice/model không chấp nhận language_code → thử lại không có
                    continue
                self._raise(r)
        raise TTSUnavailable("Tạo giọng nói thất bại.", code="tts_failed")

    @staticmethod
    def _raise(r: httpx.Response) -> None:
        detail = ""
        try:
            d = r.json().get("detail")
            detail = (d.get("status") if isinstance(d, dict) else str(d or ""))[:80]
        except Exception:
            pass
        if r.status_code == 401:
            if "quota" in detail.lower():
                raise TTSUnavailable("Đã hết hạn mức ký tự (quota) ElevenLabs.", code="tts_quota_exceeded")
            raise TTSUnavailable("Khoá ElevenLabs không hợp lệ hoặc không có quyền.", code="tts_auth_error")
        if r.status_code == 429:
            raise TTSUnavailable("Dịch vụ giọng nói đang quá tải/giới hạn tốc độ.", code="tts_rate_limited")
        raise TTSUnavailable(f"Dịch vụ giọng nói trả lỗi {r.status_code}.", code="tts_failed")
