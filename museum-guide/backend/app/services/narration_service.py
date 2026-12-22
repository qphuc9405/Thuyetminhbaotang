"""Chia đoạn thuyết minh, ghép PCM và lưu âm thanh theo cấu hình giọng."""
from __future__ import annotations

import asyncio
import hashlib
import io
import json
import re
import wave
from pathlib import Path
from tempfile import NamedTemporaryFile

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from ..config import Settings
from ..core.exceptions import AppError, NotFound, TTSUnavailable
from ..core.security import safe_join
from ..database import models as M
from .speech_text import speech_text
from .text_utils import split_sentences
from .tts_service import TTSProvider, is_mp3

_CLEAN = re.compile(r"\[(?:S|I)\d+\]")
# Dịch vụ cloud trả MP3 cho từng đoạn: chia đoạn, gọi song song có giới hạn rồi nối frame MP3.
CLOUD_MP3 = {"edge", "azure"}


def strip_id3(audio: bytes) -> bytes:
    """Bỏ thẻ ID3v2 ở đầu đoạn MP3 thứ hai trở đi để luồng nối chỉ còn frame âm thanh."""
    if len(audio) >= 10 and audio.startswith(b"ID3"):
        size = (audio[6] & 127) << 21 | (audio[7] & 127) << 14 | (audio[8] & 127) << 7 | (audio[9] & 127)
        return audio[10 + size + (10 if audio[5] & 16 else 0):]
    return audio


def clean_for_speech(text: str) -> str:
    return re.sub(r"\s+", " ", _CLEAN.sub("", text)).strip()


def split_for_tts(text: str, max_chars: int) -> list[str]:
    out, cur = [], ""
    for s in split_sentences(text) or [text]:
        while len(s) > max_chars:  # câu cực dài: cắt theo dấu phẩy/khoảng trắng
            cut = max(s.rfind(",", 0, max_chars), s.rfind(" ", 0, max_chars), max_chars // 2)
            if cur:
                out.append(cur); cur = ""
            out.append(s[:cut].strip()); s = s[cut:].lstrip(", ")
        if cur and len(cur) + 1 + len(s) > max_chars:
            out.append(cur); cur = s
        else:
            cur = (cur + " " + s).strip()
    if cur:
        out.append(cur)
    return [x for x in out if x]


def audio_id_for(model: str, voice: str, lang: str, text: str) -> str:
    return hashlib.sha256(json.dumps([model, voice, lang, text], ensure_ascii=False).encode()).hexdigest()[:40]


def join_wav(parts: list[bytes], raw_pcm: bool) -> bytes:
    output = io.BytesIO()
    expected = (1, 2, 24000) if raw_pcm else None
    try:
        with wave.open(output, "wb") as dest:
            for i, part in enumerate(parts):
                if raw_pcm:
                    pcm, fmt = part, expected
                else:
                    with wave.open(io.BytesIO(part), "rb") as src:
                        fmt = src.getnchannels(), src.getsampwidth(), src.getframerate()
                        pcm = src.readframes(src.getnframes())
                if not pcm or len(pcm) % (fmt[0] * fmt[1]) or (expected and fmt != expected):
                    raise ValueError("PCM không cùng định dạng hoặc thiếu mẫu.")
                if i == 0:
                    dest.setparams((*fmt, 0, "NONE", "not compressed"))
                expected = fmt
                dest.writeframesraw(pcm)
    except (EOFError, ValueError, wave.Error) as exc:
        raise TTSUnavailable("Âm thanh trả về sai định dạng.", code="tts_invalid_audio") from exc
    return output.getvalue()


class NarrationService:
    def __init__(self, settings: Settings, tts: TTSProvider):
        self.s, self.tts = settings, tts
        Path(settings.audio_cache_dir).mkdir(parents=True, exist_ok=True)

    async def generate(self, db: Session, text: str, language: str, voice_id: str | None = None) -> dict:
        text = speech_text(clean_for_speech(text), language)
        if not text:
            err = AppError("Văn bản không có nội dung để đọc.", code="tts_empty_text")
            err.status_code = 422
            raise err
        try:
            voice = self.tts.resolve_voice(language, voice_id)
        except TTSUnavailable:
            if self.s.tts_provider != "tinyvoca":
                raise
            # Thiếu model/mã TinyVoca: vẫn đọc được bằng Piper cục bộ.
            voice = self.tts.resolve_voice(language, voice_id, provider="piper")
        if voice.provider in CLOUD_MP3 | {"tinyvoca"}:
            try:
                return await self._generate(db, text, language, voice)
            except TTSUnavailable:
                # Edge/Azure cần mạng, TinyVoca có thể lỗi khi nạp model; khi lỗi vẫn phát được bằng giọng Piper cục bộ.
                voice = self.tts.resolve_voice(language, voice_id, provider="piper")
        return await self._generate(db, text, language, voice)

    async def _generate(self, db: Session, text: str, language: str, voice) -> dict:
        cloud = voice.provider in CLOUD_MP3
        chunk_chars = {"edge": self.s.edge_chunk_chars, "azure": self.s.azure_chunk_chars}.get(voice.provider, self.s.tts_chunk_chars)
        segs = split_for_tts(text, chunk_chars)
        raw_pcm = voice.provider == "elevenlabs" and len(segs) > 1
        ext = "mp3" if voice.provider in {"elevenlabs", *CLOUD_MP3} and not raw_pcm else "wav"
        config = json.dumps([voice.provider, voice.model, voice.revision, ext, chunk_chars])
        aid = audio_id_for(config, voice.voice_id, language, text)
        row = db.get(M.Narration, aid)
        path = safe_join(self.s.audio_cache_dir, f"{aid}.{ext}")
        if self.s.tts_cache_enabled and row and row.status == "ready" and path.is_file():
            return {**self._info(row, cached=True), "provider": voice.provider}
        # Đóng transaction đọc trước khi chờ I/O để request khác vẫn ghi được.
        db.rollback()
        if cloud:
            # Gọi song song có giới hạn; MP3 cùng định dạng nên nối frame thẳng được (bỏ ID3 ở đoạn sau).
            gate = asyncio.Semaphore(self.s.azure_concurrency if voice.provider == "azure" else self.s.edge_concurrency)

            async def one(seg: str) -> bytes:
                async with gate:
                    return await self.tts.synthesize(seg, language, voice=voice)
            parts = list(await asyncio.gather(*(one(seg) for seg in segs)))
        else:
            parts = [await self.tts.synthesize(seg, language, voice=voice, pcm=raw_pcm) for seg in segs]
        if cloud:
            parts = parts[:1] + [strip_id3(part) for part in parts[1:]]
        audio = join_wav(parts, raw_pcm) if ext == "wav" else b"".join(parts) if cloud else parts[0]
        if ext == "mp3" and not is_mp3(audio):
            raise TTSUnavailable("Âm thanh trả về sai định dạng.", code="tts_invalid_audio")
        # Chỉ công bố tệp đã ghi xong, kể cả khi hai yêu cầu cùng tạo một audio_id.
        with NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as pending:
            temp = Path(pending.name)
            try:
                pending.write(audio)
                pending.close()
                temp.replace(path)
            finally:
                temp.unlink(missing_ok=True)
        values = dict(audio_id=aid, language=language, voice_id=voice.voice_id, model=voice.model,
                      text_chars=len(text), n_segments=len(segs), path=path.name, status="ready")
        # INSERT ... ON CONFLICT có ở cả PostgreSQL và SQLite; chọn đúng phương ngữ của CSDL đang dùng.
        insert = pg_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
        db.execute(insert(M.Narration).values(**values).on_conflict_do_update(
            index_elements=[M.Narration.audio_id], set_={"status": "ready", "path": path.name, "n_segments": len(segs)}))
        db.commit()
        return {**self._info(M.Narration(**values), cached=False), "provider": voice.provider}

    def file_path(self, db: Session, audio_id: str) -> Path:
        row = db.get(M.Narration, audio_id)
        if not row or row.status != "ready":
            raise NotFound("Không tìm thấy audio.")
        name = row.path or f"{audio_id}.mp3"
        if name not in {f"{audio_id}.mp3", f"{audio_id}.wav"}:
            raise NotFound("Đường dẫn audio không hợp lệ.")
        p = safe_join(self.s.audio_cache_dir, name)
        if not p.is_file():
            raise NotFound("Tệp audio không còn trong cache.")
        return p

    @staticmethod
    def _info(row: M.Narration, cached: bool) -> dict:
        return {"audio_id": row.audio_id, "status": row.status, "language": row.language, "voice_id": row.voice_id, "model": row.model,
                "segments": row.n_segments, "characters": row.text_chars, "cached": cached, "audio_url": f"/api/narration/{row.audio_id}"}
