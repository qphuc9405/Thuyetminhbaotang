from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

SESSION_RE = r"^[A-Za-z0-9_\-]{1,64}$"
ID_RE = r"^[A-Za-z0-9_-]{1,64}$"


class VisitContext(BaseModel):
    zone_id: str = Field(pattern=ID_RE)
    topic_id: str | None = Field(None, pattern=ID_RE)
    item_id: str | None = Field(None, pattern=ID_RE)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    language: Literal["vi", "en", "zh", "auto"] = "auto"
    session_id: str = Field("default", pattern=SESSION_RE)
    context: VisitContext | None = None
    # Mở lại một cuộc trò chuyện cũ để hỏi tiếp (chỉ dùng được với cuộc của chính tài khoản đang đăng nhập).
    conversation_id: str | None = Field(None, pattern=r"^[0-9a-f]{24}$")

    @field_validator("message")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Câu hỏi không được để trống")
        return v


class NarrationRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=8000)
    language: Literal["vi", "en", "zh"] = "vi"
    voice_id: str | None = Field(None, pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
