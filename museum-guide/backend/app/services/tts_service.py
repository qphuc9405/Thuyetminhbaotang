"""Bộ điều hợp TTS (Piper/Kokoro/TinyVoca cục bộ, Edge, Azure AI Speech, ElevenLabs) chọn giọng theo giới tính nhân vật."""
from __future__ import annotations

import asyncio
import hashlib
import importlib
import io
import re
import time
import wave
from dataclasses import dataclass
from functools import lru_cache
from importlib.metadata import version
from pathlib import Path
from threading import Lock
from typing import Protocol
from urllib.parse import urlparse
from xml.sax.saxutils import escape, quoteattr

import httpx

from ..config import Settings
from ..core.exceptions import ConfigError, TTSUnavailable

API = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
ELEVEN_FEMALE, ELEVEN_MALE = "EXAVITQu4vr4xnSDxMaL", "JBFqnCBsd6RMkjVDRZzb"
LEGACY_VOICES = {ELEVEN_FEMALE, ELEVEN_MALE}
# Frontend gửi "male"/"female" theo nhân vật; bản cũ gửi voice_id ElevenLabs premade (Sarah nữ, George nam).
GENDER_ALIASES = {"male": "male", "female": "female", ELEVEN_MALE: "male", ELEVEN_FEMALE: "female"}
EDGE_VOICE = re.compile(r"[a-z]{2,3}-[A-Z]{2}-[A-Za-z]+Neural")
AZURE_URL = "https://{region}.tts.speech.microsoft.com/cognitiveservices/v1"
AZURE_REGION = re.compile(r"[a-z0-9]{2,40}")
AZURE_FORMAT = re.compile(r"[a-z0-9-]*mp3[a-z0-9-]*")
PROSODY_RATE = re.compile(r"[+-]?\d{1,3}%")
# Không gửi định danh dự án/người dùng ra dịch vụ ngoài.
AZURE_USER_AGENT = "museum-guide"
PIPER_LOCK = Lock()
TINYVOCA_LOCK = Lock()
TINYVOCA_RATE = 24000
# Khoảng lặng thêm sau câu kết thúc bằng . ! ? (bản demo TinyVoca dùng 0,25 s × pause / speed).
TINYVOCA_SENTENCE_GAP_S = 0.25
TINYVOCA_MAX_WORDS = 38


@dataclass(frozen=True)
class Voice:
    provider: str
    model: str
    voice_id: str
    revision: str


class TTSProvider(Protocol):
    def resolve_voice(self, language: str, voice_id: str | None, provider: str | None = None) -> Voice: ...
    def _tinyvoca_voice(self, male: bool = False) -> Voice:
        model, src = tinyvoca_paths(self.s, male)
        try:
            g2p_file = src / "tiny_voca_vi/g2p.py"
            stamps = [(p.stat().st_size, p.stat().st_mtime_ns) for p in (model, g2p_file)]
            revision = tinyvoca_revision(model, *stamps)
        except OSError as exc:
            raise TTSUnavailable("Chưa tìm thấy model hoặc mã nguồn TinyVoca (TINYVOCA_MODEL, TINYVOCA_SRC).",
                                 code="tts_voice_unavailable") from exc
        knobs = f"s{self.s.tinyvoca_speed:g}p{self.s.tinyvoca_pitch_shift:g}z{self.s.tinyvoca_pause:g}"
        vid = self.s.tinyvoca_voice_id_male if male else self.s.tinyvoca_voice_id
        return Voice("tinyvoca", model.stem, f"tinyvoca-{'nam-' if male else ''}{vid}", f"{revision}:{knobs}")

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


def is_mp3(audio: bytes) -> bool:
    return audio.startswith(b"ID3") or len(audio) > 2 and audio[0] == 255 and audio[1] & 224 == 224


def azure_ssml(text: str, voice_name: str, rate: str) -> str:
    locale = "-".join(voice_name.split("-")[:2])
    return (f"<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang={quoteattr(locale)}>"
            f"<voice name={quoteattr(voice_name)}><prosody rate={quoteattr(rate)}>{escape(text)}</prosody></voice></speak>")


def piper_wav(model: Path, revision: str, text: str) -> bytes:
    with PIPER_LOCK:
        voice = load_piper(model, revision)
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav:
            voice.synthesize_wav(text, wav)
        return buffer.getvalue()


def tinyvoca_paths(settings: Settings, male: bool = False) -> tuple[Path, Path]:
    """(tệp ONNX, thư mục src chứa gói tiny_voca_vi). male=True: model giọng nam (TINYVOCA_MODEL_MALE)."""
    model = Path(settings.tinyvoca_model_male if male else settings.tinyvoca_model).expanduser()
    base = Path(settings.tinyvoca_model).expanduser()  # G2P lấy theo repo TinyVoca chính
    src = Path(settings.tinyvoca_src).expanduser() if settings.tinyvoca_src.strip() else base.parent.parent / "src"
    return model, src


@lru_cache(maxsize=4)
def tinyvoca_g2p(src: str):
    """Nạp bộ G2P của chính bản TinyVoca trên máy (phải khớp bảng phoneme với tệp ONNX)."""
    import importlib.util
    import sys

    package = Path(src) / "tiny_voca_vi"
    name = f"_tinyvoca_vi_{hashlib.sha1(str(package).encode()).hexdigest()[:8]}"
    if name not in sys.modules:
        # Nạp gói không chạy __init__.py (tránh kéo torch); g2p.py chỉ cần lexicon.py cùng thư mục.
        spec = importlib.util.spec_from_file_location(name, package / "__init__.py", submodule_search_locations=[str(package)])
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
    return importlib.import_module(f"{name}.g2p")


@lru_cache(maxsize=4)
def tinyvoca_revision(model: Path, model_stat: tuple, g2p_stat: tuple) -> str:
    digest = hashlib.sha256()
    with model.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    digest.update(repr(g2p_stat).encode())
    return f"tinyvoca:{digest.hexdigest()[:24]}"


@lru_cache(maxsize=2)
def load_tinyvoca(model: Path, revision: str):
    import onnxruntime as ort

    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    return ort.InferenceSession(str(model), sess_options=opts, providers=["CPUExecutionProvider"])


DMY = re.compile(r"(?<![\d-])(\d{1,2})-(\d{1,2})-(\d{4})(?![\d-])")
MY = re.compile(r"(?i)(tháng\s+)(\d{1,2})-(\d{4})(?![\d-])")


def spell_dates(text: str) -> str:
    """9-11-1958 → 9 tháng 11 năm 1958; tháng 9-1966 → tháng 9 năm 1966 (G2P đọc dấu gạch như phép trừ)."""
    text = DMY.sub(lambda m: f"{m[1]} tháng {m[2]} năm {m[3]}" if 1 <= int(m[2]) <= 12 else m[0], text)
    return MY.sub(lambda m: f"{m[1]}{m[2]} năm {m[3]}" if 1 <= int(m[2]) <= 12 else m[0], text)


def tinyvoca_chunks(g2p, text: str, max_words: int = TINYVOCA_MAX_WORDS) -> list[str]:
    """Chia theo câu, câu quá dài thì chia ở dấu phẩy/chấm phẩy (giống chunkText của bản web)."""
    norm = g2p.normalize_text(spell_dates(text))
    out: list[str] = []
    for sent in re.split(r"(?<=[.!?])\s+", norm):
        sent = sent.strip()
        if not sent:
            continue
        if not re.search(r"[.!?]$", sent):
            sent += "."
        if len(sent.split()) <= max_words:
            out.append(sent)
            continue
        buf: list[str] = []
        for clause in re.split(r"(?<=[,;:—])\s+", sent):
            words = clause.split()
            if buf and len(buf) + len(words) > max_words:
                out.append(" ".join(buf))
                buf = []
            while len(words) > max_words:  # mệnh đề rất dài không có dấu câu
                out.append(" ".join(words[:max_words]))
                words = words[max_words:]
            buf += words
        if buf:
            out.append(" ".join(buf))
    return out


def tinyvoca_wav(model: Path, src: Path, revision: str, text: str, voice_id: int,
                 speed: float, pitch_shift: float, pause: float) -> bytes:
    import numpy as np

    g2p = tinyvoca_g2p(str(src))
    with TINYVOCA_LOCK:
        session = load_tinyvoca(model, revision)
        names = {i.name for i in session.get_inputs()}
        chunks = tinyvoca_chunks(g2p, text)
        pieces = []
        for n, chunk in enumerate(chunks):
            u = g2p.phonemize(chunk)
            feed = {"phoneme_ids": np.array([u.phoneme_ids], np.int64), "tone_ids": np.array([u.tone_ids], np.int64),
                    "syl_pos": np.array([u.syl_pos], np.int64), "voice_id": np.array([voice_id], np.int64),
                    "speed": np.array([speed], np.float32), "pitch_shift": np.array([pitch_shift], np.float32),
                    "pause": np.array([pause], np.float32)}
            if "stress" in names:
                feed["stress"] = np.array([g2p.stress_features(u)], np.float32)
            audio = np.asarray(session.run(None, {k: v for k, v in feed.items() if k in names})[0], np.float32).reshape(-1)
            peak = float(np.abs(audio).max()) if audio.size else 0.0
            if peak > 0.98:
                audio = audio * (0.98 / peak)
            pieces.append(audio)
            if n + 1 < len(chunks) and re.search(r"[.!?]$", chunk):
                pieces.append(np.zeros(round(TINYVOCA_SENTENCE_GAP_S * pause / speed * TINYVOCA_RATE), np.float32))
    pcm = (np.clip(np.concatenate(pieces) if pieces else np.zeros(1, np.float32), -1, 1) * 32767).astype("<i2")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(TINYVOCA_RATE)
        wav.writeframes(pcm.tobytes())
    return buffer.getvalue()


class TTSService:
    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None):
        self.s = settings
        self._transport = transport
        self._edge_down_until = 0.0

    def available(self) -> bool:
        return any(self.languages.values())

    @property
    def languages(self) -> dict[str, bool]:
        out = {}
        for lang in ("vi", "en", "zh"):
            try:
                voice = self.resolve_voice(lang, None)
            except (ConfigError, TTSUnavailable):
                if self.s.tts_provider == "tinyvoca":
                    try:
                        voice = self.resolve_voice(lang, None, provider="piper")
                        out[lang] = bool(voice.voice_id)
                        continue
                    except (ConfigError, TTSUnavailable):
                        pass
                out[lang] = False
            else:
                out[lang] = bool(voice.voice_id)
        return out

    def resolve_voice(self, language: str, voice_id: str | None, provider: str | None = None) -> Voice:
        if language not in {"vi", "en", "zh"}:
            raise TTSUnavailable("Ngôn ngữ chưa có giọng đọc.", code="tts_voice_unavailable")
        provider = provider or self.s.tts_provider
        gender = GENDER_ALIASES.get(voice_id or "")
        if gender and provider != "elevenlabs":
            voice_id = None  # Piper/Kokoro: chưa có giọng nam dùng được → giọng mặc định của ngôn ngữ
        if provider == "tinyvoca":
            if language == "vi" and gender != "male":
                return self._tinyvoca_voice()
            if language == "vi" and self.s.tinyvoca_model_male.strip():
                return self._tinyvoca_voice(male=True)
            provider = "piper"  # giọng nam tiếng Việt (khi chưa có model nam), tiếng Anh, tiếng Trung
        if provider in {"edge", "azure"} and self.s.offline_mode:
            provider = "piper"
        if provider in {"edge", "azure"}:
            # Azure dùng cùng tên giọng neural Microsoft với Edge (EDGE_VOICE_<LANG>_<MALE|FEMALE>).
            name = getattr(self.s, f"edge_voice_{language}_{gender or 'female'}")
            if not EDGE_VOICE.fullmatch(name):
                raise ConfigError("Tên giọng Edge/Azure không hợp lệ.", code="tts_voice_unavailable")
            if provider == "edge":
                return Voice("edge", "edge-tts", name, f"rate{self.s.edge_rate}")
            if not self.s.azure_speech_key.get_secret_value() or not AZURE_REGION.fullmatch(self.s.azure_speech_region):
                raise ConfigError("Chưa cấu hình AZURE_SPEECH_KEY và AZURE_SPEECH_REGION.", code="tts_voice_unavailable")
            if not AZURE_FORMAT.fullmatch(self.s.azure_output_format) or not PROSODY_RATE.fullmatch(self.s.edge_rate):
                raise ConfigError("AZURE_OUTPUT_FORMAT phải là MP3 và EDGE_RATE dạng +0%.", code="tts_voice_unavailable")
            return Voice("azure", "azure-speech", name, f"{self.s.azure_output_format}:rate{self.s.edge_rate}")
        if provider == "elevenlabs":
            if gender:
                voice_id = ELEVEN_MALE if gender == "male" else ELEVEN_FEMALE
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
            if language == "vi" and gender == "male" and self.s.tts_voice_vi_male.strip():
                configured = self.s.tts_voice_vi_male.strip()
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

    def _tinyvoca_voice(self, male: bool = False) -> Voice:
        model, src = tinyvoca_paths(self.s, male)
        try:
            g2p_file = src / "tiny_voca_vi/g2p.py"
            stamps = [(p.stat().st_size, p.stat().st_mtime_ns) for p in (model, g2p_file)]
            revision = tinyvoca_revision(model, *stamps)
        except OSError as exc:
            raise TTSUnavailable("Chưa tìm thấy model hoặc mã nguồn TinyVoca (TINYVOCA_MODEL, TINYVOCA_SRC).",
                                 code="tts_voice_unavailable") from exc
        knobs = f"s{self.s.tinyvoca_speed:g}p{self.s.tinyvoca_pitch_shift:g}z{self.s.tinyvoca_pause:g}"
        vid = self.s.tinyvoca_voice_id_male if male else self.s.tinyvoca_voice_id
        return Voice("tinyvoca", model.stem, f"tinyvoca-{'nam-' if male else ''}{vid}", f"{revision}:{knobs}")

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
        if voice.provider == "tinyvoca":
            male = voice.voice_id.startswith("tinyvoca-nam-")
            model, src = tinyvoca_paths(self.s, male)
            try:
                return await asyncio.wait_for(asyncio.to_thread(
                    tinyvoca_wav, model, src, voice.revision, text, int(voice.voice_id.rsplit("-", 1)[1]),
                    self.s.tinyvoca_speed, self.s.tinyvoca_pitch_shift, self.s.tinyvoca_pause), self.s.tts_timeout_s)
            except TimeoutError as exc:
                raise TTSUnavailable("TinyVoca quá thời gian chờ.", code="tts_timeout") from exc
            except Exception as exc:
                raise TTSUnavailable("TinyVoca không tạo được giọng nói.", code="tts_failed") from exc
        if voice.provider == "kokoro":
            return await self._kokoro(text, voice)
        if voice.provider == "edge":
            return await self._edge(text, voice)
        if voice.provider == "azure":
            return await self._azure(text, voice)
        return await self._elevenlabs(text, language, voice, pcm)

    async def _edge(self, text: str, voice: Voice) -> bytes:
        import edge_tts

        if time.monotonic() < self._edge_down_until:
            raise TTSUnavailable("Edge TTS đang tạm nghỉ sau lỗi gần đây.", code="tts_network_error")
        for attempt in range(self.s.edge_retries):
            stream = edge_tts.Communicate(text, voice.voice_id, rate=self.s.edge_rate).stream()
            try:
                audio = bytearray()
                # Gói đầu thường về < 2 s; lần hỏng treo ~10 s rồi đóng 1006 → giới hạn thời gian chờ
                # từng gói (không phải cả bài, vì bài dài cần nhiều lượt) và thử lại sớm.
                async with asyncio.timeout(self.s.tts_timeout_s):
                    while True:
                        try:
                            chunk = await asyncio.wait_for(anext(stream), self.s.edge_attempt_timeout_s)
                        except StopAsyncIteration:
                            break
                        if chunk["type"] == "audio":
                            audio += chunk["data"]
                if audio:
                    return bytes(audio)
            except Exception:  # TimeoutError hoặc dịch vụ đóng kết nối tạm thời → thử lại
                pass
            finally:
                await stream.aclose()
            await asyncio.sleep(0.3 * (attempt + 1))
        self._edge_down_until = time.monotonic() + self.s.edge_cooldown_s
        raise TTSUnavailable("Không nhận được âm thanh từ Edge TTS.", code="tts_network_error")

    async def _azure(self, text: str, voice: Voice) -> bytes:
        key = self.s.azure_speech_key.get_secret_value()
        region = self.s.azure_speech_region
        if not key or not AZURE_REGION.fullmatch(region):
            raise ConfigError("Chưa cấu hình AZURE_SPEECH_KEY và AZURE_SPEECH_REGION.", code="tts_voice_unavailable")
        headers = {"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/ssml+xml",
                   "X-Microsoft-OutputFormat": self.s.azure_output_format, "User-Agent": AZURE_USER_AGENT}
        body = azure_ssml(text, voice.voice_id, self.s.edge_rate).encode("utf-8")
        url = AZURE_URL.format(region=region)
        last = TTSUnavailable("Không kết nối được Azure Speech.", code="tts_network_error")
        async with httpx.AsyncClient(timeout=self.s.tts_timeout_s, transport=self._transport, trust_env=False) as client:
            for attempt in range(self.s.azure_retries):
                delay = 0.5 * (attempt + 1)
                try:
                    r = await client.post(url, headers=headers, content=body)
                except httpx.TimeoutException:
                    last = TTSUnavailable("Azure Speech quá thời gian chờ.", code="tts_timeout")
                except httpx.HTTPError:
                    last = TTSUnavailable("Không kết nối được Azure Speech.", code="tts_network_error")
                else:
                    if r.status_code == 200:
                        if r.content and is_mp3(r.content):
                            return r.content
                        raise TTSUnavailable("Azure Speech trả âm thanh sai định dạng.", code="tts_invalid_audio")
                    if r.status_code in (401, 403):
                        raise TTSUnavailable("Khoá Azure Speech không hợp lệ, sai vùng hoặc hết hạn mức.", code="tts_auth_error")
                    if r.status_code == 429:
                        last = TTSUnavailable("Azure Speech đang giới hạn tốc độ/hạn mức.", code="tts_quota_exceeded")
                        retry_after = r.headers.get("Retry-After", "")
                        if retry_after.isdigit():
                            if int(retry_after) > 10:
                                break  # chờ quá lâu: để Narration chuyển sang Piper ngay
                            delay = max(delay, float(retry_after))
                    elif r.status_code >= 500:
                        last = TTSUnavailable(f"Azure Speech trả lỗi {r.status_code}.", code="tts_failed")
                    else:  # 400 (SSML/giọng sai) và lỗi khác: thử lại vô ích
                        raise TTSUnavailable(f"Azure Speech trả lỗi {r.status_code}.", code="tts_failed")
                if attempt + 1 < self.s.azure_retries:
                    await asyncio.sleep(delay)
        raise last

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
