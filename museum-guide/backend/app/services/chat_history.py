"""Lịch sử trò chuyện theo tài khoản.

Mỗi cuộc trò chuyện (chat_conversations) thuộc đúng một tài khoản và trỏ tới `session_id` của chat_messages,
nơi pipeline RAG đọc lại các lượt gần nhất làm ngữ cảnh. chat_turns giữ phần hiển thị của từng lượt
(câu hỏi, câu trả lời chính thức, nguồn, ảnh, nút điều hướng) để khách mở lại y như lúc hỏi.
Giữ vô thời hạn cho tới khi khách tự xoá; quản trị viên không có API đọc nội dung các bảng này.
"""
from __future__ import annotations

import json
from secrets import token_hex
from time import time

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ..database.models import ChatMessage
from ..database.visitor_models import ChatConversation, ChatTurn

TITLE_CHARS = 120
LIST_LIMIT = 200
# Phần payload cần để vẽ lại câu trả lời; bỏ trace, thời gian và nội dung đầy đủ của đoạn tư liệu.
_SOURCE_KEYS = ("label", "source_title", "source_type", "printed_page", "printed_page_end", "pdf_page", "pdf_page_end",
                "provision", "section")
_IMAGE_KEYS = ("image_id", "title", "title_en", "title_zh", "thumb_url", "image_url", "caption", "time_period")


def _title(question: str) -> str:
    text = " ".join(question.split())
    return text if len(text) <= TITLE_CHARS else text[:TITLE_CHARS - 1].rstrip() + "…"


def _pick(item: dict, keys: tuple[str, ...]) -> dict:
    return {k: item[k] for k in keys if k in item and item[k] is not None}


def display_payload(payload: dict, context: dict | None) -> str:
    view = {
        "mode": payload.get("mode"),
        "insufficient_evidence": bool(payload.get("insufficient_evidence")),
        "sources": [_pick(s, _SOURCE_KEYS) for s in payload.get("sources") or [] if isinstance(s, dict)],
        "images": [_pick(i, _IMAGE_KEYS) for i in payload.get("images") or [] if isinstance(i, dict)],
        "navigation": [n for n in payload.get("navigation") or [] if isinstance(n, dict)],
        "suggestions": [str(q)[:200] for q in payload.get("suggestions") or []][:4],
        "context": context or None,
    }
    return json.dumps(view, ensure_ascii=False, default=str)


def owned(db: Session, account_id: str, conversation_id: str) -> ChatConversation | None:
    return db.scalar(select(ChatConversation).where(ChatConversation.id == conversation_id,
                                                    ChatConversation.account_id == account_id))


def by_session(db: Session, session_id: str) -> ChatConversation | None:
    return db.scalar(select(ChatConversation).where(ChatConversation.session_id == session_id))


def record_turn(db: Session, account_id: str, session_id: str, question: str, payload: dict,
                zone_id: str | None, context: dict | None) -> str | None:
    """Thêm một lượt vào cuộc trò chuyện của phiên (tạo mới nếu chưa có). Phiên thuộc tài khoản khác thì bỏ qua."""
    now = time()
    conv = by_session(db, session_id)
    if conv is None:
        conv = ChatConversation(id=token_hex(12), account_id=account_id, session_id=session_id, title=_title(question),
                                zone_id=zone_id, language=payload.get("language"), created_at=now, updated_at=now,
                                turn_count=0)
        db.add(conv)
        db.flush()
    elif conv.account_id != account_id:
        return None
    db.add(ChatTurn(conversation_id=conv.id, created_at=now, question=question[:2000], answer=str(payload.get("answer") or "")[:8000],
                    language=payload.get("language"), payload=display_payload(payload, context)))
    conv.updated_at = now
    conv.turn_count = (conv.turn_count or 0) + 1
    if payload.get("language"):
        conv.language = payload["language"]
    return conv.id


def list_for(db: Session, account_id: str) -> list[dict]:
    rows = db.scalars(select(ChatConversation).where(ChatConversation.account_id == account_id)
                      .order_by(ChatConversation.updated_at.desc()).limit(LIST_LIMIT)).all()
    return [{"id": c.id, "title": c.title, "zone_id": c.zone_id, "language": c.language, "created_at": c.created_at,
             "updated_at": c.updated_at, "turns": c.turn_count} for c in rows]


def detail(db: Session, conv: ChatConversation) -> dict:
    turns = db.scalars(select(ChatTurn).where(ChatTurn.conversation_id == conv.id).order_by(ChatTurn.id)).all()
    out = []
    for t in turns:
        try:
            view = json.loads(t.payload) if t.payload else {}
        except ValueError:
            view = {}
        out.append({"id": t.id, "created_at": t.created_at, "question": t.question, "answer": t.answer,
                    "language": t.language, **(view if isinstance(view, dict) else {})})
    return {"id": conv.id, "title": conv.title, "zone_id": conv.zone_id, "language": conv.language,
            "created_at": conv.created_at, "updated_at": conv.updated_at, "turns": out}


def remove(db: Session, convs: list[ChatConversation]) -> int:
    """Xoá cuộc trò chuyện, các lượt hiển thị và cả ngữ cảnh gửi LLM (chat_messages) của chúng."""
    if not convs:
        return 0
    ids = [c.id for c in convs]
    sessions = [c.session_id for c in convs]
    db.execute(delete(ChatMessage).where(ChatMessage.session_id.in_(sessions)))
    db.execute(delete(ChatTurn).where(ChatTurn.conversation_id.in_(ids)))
    db.execute(delete(ChatConversation).where(ChatConversation.id.in_(ids)))
    return len(ids)


def remove_all(db: Session, account_id: str) -> int:
    return remove(db, list(db.scalars(select(ChatConversation).where(ChatConversation.account_id == account_id))))


def count_for(db: Session, account_id: str) -> int:
    return db.scalar(select(func.count()).select_from(ChatConversation).where(ChatConversation.account_id == account_id)) or 0
