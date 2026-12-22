"""Lượt tham quan web có hạn giờ, trừ từ vé đã thanh toán của chính ngày hôm nay.

Mỗi lần bắt đầu lượt chạy trong một giao dịch và khoá dòng tài khoản trước, nên nhiều tab gửi
cùng lúc chỉ trừ một lượt. Câu UPDATE có điều kiện `consumed_units < quantity` là lớp chặn thứ hai.
"""
from datetime import datetime
from time import time
from uuid import uuid4
from zoneinfo import ZoneInfo

from sqlalchemy import select, update

from ..database.visitor_models import Account, Ticket, Visit

VALID = ("paid", "used")


def clock():
    return time()


def date_today():
    return datetime.fromtimestamp(clock(), ZoneInfo("Asia/Ho_Chi_Minh")).date().isoformat()


def lock_account(db, account_id):
    """UPDATE không đổi dữ liệu nhưng giữ khoá ghi (dòng trên PostgreSQL, CSDL trên SQLite) tới cuối giao dịch."""
    db.execute(update(Account).where(Account.id == account_id).values(auto_renew=Account.auto_renew))


def visit_public(visit):
    return {key: getattr(visit, key) for key in
            ("id", "ticket_id", "visit_date", "started_at", "expires_at", "duration_seconds")}


def latest_open(db, account_id):
    """Lượt gần nhất chưa bị Admin dừng (có thể đã hết giờ)."""
    return db.scalar(select(Visit).where(Visit.account_id == account_id, Visit.ended_at.is_(None))
                     .order_by(Visit.started_at.desc()).limit(1).execution_options(populate_existing=True))


def state(db, account_id):
    now, today = clock(), date_today()
    last = latest_open(db, account_id)
    active = None
    if last is not None and last.expires_at > now:
        if db.scalar(select(Ticket.status).where(Ticket.id == last.ticket_id)) in VALID:
            active = visit_public(last)
    rows = db.execute(select(Ticket.status, Ticket.visit_date, Ticket.quantity, Ticket.consumed_units)
                      .where(Ticket.account_id == account_id)).all()
    paid = [row for row in rows if row.status in VALID]
    available = sum(max(0, row.quantity - row.consumed_units) for row in paid if row.visit_date == today)
    auto_renew = db.scalar(select(Account.auto_renew).where(Account.id == account_id))
    return {"allowed": bool(active), "can_enter": bool(active or available), "server_now": now,
            "active": active, "auto_renew": True if auto_renew is None else auto_renew,
            "available_today": available, "purchased_units": sum(row.quantity for row in paid),
            "consumed_units": sum(row.consumed_units for row in paid),
            "pending_units": sum(row.quantity for row in rows if row.status == "pending"),
            "reason": "active_visit" if active else "visit_expired" if last is not None else "ticket_required"}


def start(db, account_id, *, renew=False, events=None):
    """Bắt đầu lượt mới nếu chưa có lượt hiệu lực. renew=True: chỉ gia hạn tự động sau lượt vừa hết."""
    lock_account(db, account_id)
    current = state(db, account_id)
    if current["allowed"] or (renew and (current["reason"] != "visit_expired" or not current["auto_renew"])):
        db.commit()
        return current
    today, now = date_today(), clock()
    ticket = db.execute(select(Ticket.id, Ticket.duration_seconds).where(
        Ticket.account_id == account_id, Ticket.visit_date == today, Ticket.status.in_(VALID),
        Ticket.consumed_units < Ticket.quantity).order_by(Ticket.created_at, Ticket.id).limit(1)).first()
    started = False
    if ticket is not None:
        spent = db.execute(update(Ticket).where(Ticket.id == ticket.id, Ticket.consumed_units < Ticket.quantity)
                           .values(consumed_units=Ticket.consumed_units + 1))
        if spent.rowcount:
            db.add(Visit(id=uuid4().hex, account_id=account_id, ticket_id=ticket.id, visit_date=today,
                         started_at=now, expires_at=now + ticket.duration_seconds,
                         duration_seconds=ticket.duration_seconds))
            started = True
    db.commit()
    if started and events is not None:
        events.publish(account_id)
    return state(db, account_id)


def end_open_visits(db, account_id, reason, actor_id):
    """Admin dừng lượt hoặc khóa tài khoản: đóng lượt đang mở, không hoàn lượt đã trừ."""
    lock_account(db, account_id)
    db.execute(update(Visit).where(Visit.account_id == account_id, Visit.ended_at.is_(None))
               .values(ended_at=clock(), end_reason=reason, ended_by=actor_id))
