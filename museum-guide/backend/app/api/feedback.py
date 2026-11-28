"""👍/👎 cho câu trả lời chat (khách ẩn danh) và danh sách câu bị 👎 cho quản trị viên."""
from __future__ import annotations

from time import time
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .accounts import AccountLimits, admin_account, check_write
from ..database.database import get_runtime_session
from ..database.visitor_models import ChatFeedback

router = APIRouter(prefix="/api", tags=["feedback"])


class FeedbackContext(BaseModel):
    zone_id: str | None = Field(default=None, max_length=12)
    topic_id: str | None = Field(default=None, max_length=32)
    item_id: str | None = Field(default=None, max_length=64)


class Feedback(BaseModel):
    vote: Literal["up", "down"]
    language: Literal["vi", "en", "zh"]
    session_id: str | None = Field(default=None, max_length=64)
    question: str = Field(default="", max_length=800)
    answer: str = Field(default="", max_length=4000)
    mode: str | None = Field(default=None, max_length=24)
    context: FeedbackContext | None = None


def _limits(request: Request) -> AccountLimits:
    # Bộ đếm riêng (không dùng chung với đăng nhập): tối đa 20 lượt / IP / 5 phút.
    limits = getattr(request.app.state, "feedback_limits", None)
    if limits is None:
        limits = request.app.state.feedback_limits = AccountLimits()
    return limits


@router.post("/chat/feedback", status_code=201, dependencies=[Depends(check_write)])
def give_feedback(body: Feedback, request: Request, db: Session = Depends(get_runtime_session)):
    _limits(request).check(request.client.host if request.client else "local")
    ctx = body.context or FeedbackContext()
    row = ChatFeedback(id=uuid4().hex, created_at=int(time()), vote=body.vote, session_id=body.session_id,
                       language=body.language, zone_id=ctx.zone_id, topic_id=ctx.topic_id, item_id=ctx.item_id,
                       mode=body.mode, question=body.question.strip(), answer=body.answer.strip())
    db.add(row)
    db.commit()
    return {"id": row.id, "vote": row.vote}


@router.get("/admin/feedback", dependencies=[Depends(admin_account)])
def list_feedback(vote: Literal["up", "down"] = "down", limit: int = Query(default=20, ge=1, le=100),
                  db: Session = Depends(get_runtime_session)):
    rows = db.scalars(select(ChatFeedback).where(ChatFeedback.vote == vote)
                      .order_by(ChatFeedback.created_at.desc(), ChatFeedback.id).limit(limit))
    return {"items": [{key: getattr(row, key) for key in (
        "id", "created_at", "vote", "language", "zone_id", "topic_id", "item_id", "mode", "question", "answer")} for row in rows]}
