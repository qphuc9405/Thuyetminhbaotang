"""Chia đoạn thuyết minh, ghép PCM và lưu âm thanh theo cấu hình giọng."""
from __future__ import annotations

import hashlib
import io
import json
import re
import wave
from pathlib import Path
from tempfile import NamedTemporaryFile

from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from ..config import Settings
from ..core.exceptions import AppError, NotFound, TTSUnavailable
from ..core.security import safe_join
from ..database import models as M
from .text_utils import split_sentences
from .tts_service import TTSProvider

_CLEAN = re.compile(r"\[(?:S|I)\d+\]")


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
        text = clean_for_speech(text)
        if not text:
            err = AppError("Văn bản không có nội dung để đọc.", code="tts_empty_text")
            err.status_code = 422
            raise err
        voice = self.tts.resolve_voice(language, voice_id)
        segs = split_for_tts(text, self.s.tts_chunk_chars)
        raw_pcm = voice.provider == "elevenlabs" and len(segs) > 1
        ext = "mp3" if voice.provider == "elevenlabs" and not raw_pcm else "wav"
        config = json.dumps([voice.provider, voice.model, voice.revision, ext, self.s.tts_chunk_chars])
        aid = audio_id_for(config, voice.voice_id, language, text)
        row = db.get(M.Narration, aid)
        path = safe_join(self.s.audio_cache_dir, f"{aid}.{ext}")
        if self.s.tts_cache_enabled and row and row.status == "ready" and path.is_file():
            return {**self._info(row, cached=True), "provider": voice.provider}
        # Đóng transaction đọc trước khi chờ I/O để request khác vẫn ghi được.
        db.rollback()
        parts = [await self.tts.synthesize(seg, language, voice=voice, pcm=raw_pcm) for seg in segs]
        audio = join_wav(parts, raw_pcm) if ext == "wav" else parts[0]
        if ext == "mp3" and not (audio.startswith(b"ID3") or len(audio) > 2 and audio[0] == 255 and audio[1] & 224 == 224):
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
