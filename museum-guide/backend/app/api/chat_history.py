"""Lịch sử trò chuyện của chính khách đang đăng nhập (chỉ cần đăng nhập, không cần vé còn lượt).

Không có API nào cho quản trị viên đọc nội dung các cuộc trò chuyện."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from ..database.database import get_runtime_session
from ..database.visitor_models import Account
from ..services import chat_history
from .accounts import active_account, check_write

router = APIRouter(prefix="/api/account/chats", tags=["chat-history"])
NO_STORE = {"Cache-Control": "no-store"}


def _owned(db: Session, account: Account, conversation_id: str):
    conv = chat_history.owned(db, account.id, conversation_id) if len(conversation_id) <= 32 else None
    if conv is None:
        raise HTTPException(404, "Không tìm thấy cuộc trò chuyện.")
    return conv


@router.get("")
def list_chats(response: Response, account: Account = Depends(active_account), db: Session = Depends(get_runtime_session)):
    response.headers.update(NO_STORE)
    return {"items": chat_history.list_for(db, account.id)}


@router.get("/{conversation_id}")
def get_chat(conversation_id: str, response: Response, account: Account = Depends(active_account),
             db: Session = Depends(get_runtime_session)):
    response.headers.update(NO_STORE)
    return chat_history.detail(db, _owned(db, account, conversation_id))


@router.post("/{conversation_id}/delete", dependencies=[Depends(check_write)])
def delete_chat(conversation_id: str, account: Account = Depends(active_account), db: Session = Depends(get_runtime_session)):
    removed = chat_history.remove(db, [_owned(db, account, conversation_id)])
    db.commit()
    return {"deleted": removed}


@router.post("/delete-all", dependencies=[Depends(check_write)])
def delete_all(account: Account = Depends(active_account), db: Session = Depends(get_runtime_session)):
    removed = chat_history.remove_all(db, account.id)
    db.commit()
    return {"deleted": removed}
