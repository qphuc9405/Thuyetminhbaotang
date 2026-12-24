"""Ảnh chụp trạng thái ứng dụng cho trợ lý hiểu bảo tàng (chỉ đọc).

Trợ lý giống một quản trị viên chỉ có quyền XEM: biết giá vé, thời lượng một lượt, số lượt đang tham quan và vé của
hôm nay (số liệu tổng hợp), cùng vé, lượt và các cuộc trò chuyện trước của CHÍNH khách đang hỏi. Không bao giờ có
tên, email, vé hay nội dung trò chuyện của khách khác. Lỗi đọc CSDL thì trả None: câu trả lời không bị chặn.
"""
from __future__ import annotations

import logging
from datetime import datetime
from time import time

from sqlalchemy import func, select

from . import chat_history, pricing, visit_wallet
from .museum_concierge import TZ, now_label

log = logging.getLogger(__name__)


def _when(ts: float | None) -> str:
    if not ts:
        return ""
    return datetime.fromtimestamp(ts, TZ).strftime("%d/%m %H:%M")


def snapshot(db, account_id: str | None) -> dict | None:
    from ..database.visitor_models import Account, Ticket, Visit
    try:
        now = time()
        today = visit_wallet.date_today()
        out = {"now": now_label(), "server_now": now, "pricing": pricing.current(db)}
        out["stats"] = {
            "active_visits": db.scalar(select(func.count()).select_from(Visit).where(
                Visit.ended_at.is_(None), Visit.expires_at > now)) or 0,
            "tickets_today": db.scalar(select(func.coalesce(func.sum(Ticket.quantity), 0)).where(
                Ticket.visit_date == today, Ticket.status.in_(visit_wallet.VALID))) or 0,
        }
        out["visitor"] = None
        if account_id:
            account = db.get(Account, account_id)
            if account is not None:
                out["visitor"] = {"display_name": account.display_name, "role": account.role,
                                  "wallet": visit_wallet.state(db, account_id)}
                out["past_conversations"] = [
                    {"title": c["title"], "when": _when(c["updated_at"]), "turns": c["turns"]}
                    for c in chat_history.list_for(db, account_id)[:8]]
        return out
    except Exception as exc:  # CSDL vận hành chưa sẵn sàng (chạy offline, test): bỏ qua, không làm hỏng câu trả lời
        log.info("Không đọc được trạng thái ứng dụng: %s", type(exc).__name__)
        return None
    finally:
        try:
            db.rollback()
        except Exception:
            pass
