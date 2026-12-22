"""Quản trị tài khoản, lượt tham quan, giá vé mô phỏng; mọi thao tác ghi đều có nhật ký."""
from time import time

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from .accounts import Registration, add_account, admin_account, admin_count, check_new_admin, check_write, notify
from ..database.database import get_runtime_session
from ..database.visitor_models import Account, AdminAudit, Ticket, TicketEvent, Visit
from ..services import pricing, visit_wallet

router = APIRouter(prefix="/api/admin", tags=["admin-operations"], dependencies=[Depends(admin_account)])


class UserEdit(BaseModel):
    disabled: bool


class NewUser(Registration):
    role: str = Field(default="visitor", pattern="^(visitor|admin)$")


class DemoSettings(BaseModel):
    duration_seconds: int = Field(ge=60, le=3600, strict=True)
    prices: dict[str, int]


def audit(db, staff_id, action, target):
    db.add(AdminAudit(actor_id=staff_id, action=action, target=target, at=time()))


@router.get("/users")
def users(q: str = Query(default="", max_length=254), page: int = Query(default=1, ge=1),
          db: Session = Depends(get_runtime_session)):
    where = [Account.email.contains(q.strip().lower(), autoescape=True)] if q.strip() else []
    total = db.scalar(select(func.count()).select_from(Account).where(*where))
    rows = db.scalars(select(Account).where(*where).order_by(Account.created_at.desc(), Account.id)
                      .offset((page - 1) * 25).limit(25).execution_options(populate_existing=True))
    return {"total": total, "page": page,
            "items": [{"id": r.id, "email": r.email, "role": r.role, "display_name": r.display_name,
                       "disabled": r.disabled, "created_at": r.created_at} for r in rows]}


@router.post("/users", dependencies=[Depends(check_write)], status_code=201)
def new_user(body: NewUser, request: Request, staff=Depends(admin_account), db: Session = Depends(get_runtime_session)):
    if body.role == "admin":
        check_new_admin(body.email, admin_count(db), request.app.state.settings)
    row = add_account(db, body, body.role)
    audit(db, staff.id, "create_account", row.id)
    db.commit()
    notify(request, row.id)
    return {"id": row.id, "email": row.email, "role": row.role, "display_name": row.display_name}


@router.patch("/users/{account_id}", dependencies=[Depends(check_write)])
def edit_user(account_id: str, body: UserEdit, request: Request, staff=Depends(admin_account),
              db: Session = Depends(get_runtime_session)):
    role = db.scalar(select(Account.role).where(Account.id == account_id))
    if role is None:
        raise HTTPException(404, "Không tìm thấy tài khoản.")
    if role == "admin":
        raise HTTPException(409, "Không khóa tài khoản quản trị trong bản mô phỏng để tránh mất quyền quản lý.")
    db.execute(update(Account).where(Account.id == account_id).values(disabled=body.disabled))
    if body.disabled:
        visit_wallet.end_open_visits(db, account_id, "account_locked", staff.id)
    audit(db, staff.id, "lock_account" if body.disabled else "unlock_account", account_id)
    db.commit()
    notify(request, account_id)
    return {"id": account_id, "disabled": body.disabled}


@router.get("/visits")
def visits(db: Session = Depends(get_runtime_session)):
    now = visit_wallet.clock()
    rows = db.execute(select(Visit, Account.email).join(Account, Account.id == Visit.account_id)
                      .where(Visit.ended_at.is_(None), Visit.expires_at > now)
                      .order_by(Visit.started_at.desc()).limit(200)).all()
    return {"items": [{"account_id": visit.account_id, "email": email, **visit_wallet.visit_public(visit),
                       "remaining_seconds": max(0, visit.expires_at - now)} for visit, email in rows],
            "server_now": now}


@router.post("/visits/{account_id}/end", dependencies=[Depends(check_write)])
def end_visit(account_id: str, request: Request, staff=Depends(admin_account), db: Session = Depends(get_runtime_session)):
    visit_wallet.end_open_visits(db, account_id, "admin_ended", staff.id)
    audit(db, staff.id, "end_visit", account_id)
    db.commit()
    notify(request, account_id)
    return {"ended": True}


@router.get("/settings")
def settings(db: Session = Depends(get_runtime_session)):
    return pricing.current(db)


@router.post("/orders/{ticket_id}/cancel", dependencies=[Depends(check_write)])
def cancel_order(ticket_id: str, request: Request, staff=Depends(admin_account), db: Session = Depends(get_runtime_session)):
    changed = db.execute(update(Ticket).where(Ticket.id == ticket_id, Ticket.status == "pending")
                         .values(status="cancelled")).rowcount
    if not changed:
        db.rollback()
        raise HTTPException(409, "Chỉ hủy được đơn đang chờ thanh toán; trạng thái đơn đã thay đổi.")
    db.add(TicketEvent(ticket_id=ticket_id, type="admin_cancelled", actor_id=staff.id, at=time()))
    audit(db, staff.id, "cancel_pending_order", ticket_id)
    db.commit()
    notify(request, db.scalar(select(Ticket.account_id).where(Ticket.id == ticket_id)))
    return {"id": ticket_id, "status": "cancelled"}


@router.patch("/settings", dependencies=[Depends(check_write)])
def save_settings(body: DemoSettings, request: Request, staff=Depends(admin_account),
                  db: Session = Depends(get_runtime_session)):
    if set(body.prices) != {"adult", "student", "senior", "child"} or any(
            type(v) is not int or not 0 <= v <= 10_000_000 for v in body.prices.values()):
        raise HTTPException(422, "Cần giá nguyên không âm cho đúng 4 loại vé.")
    pricing.save(db, body.duration_seconds, body.prices)
    audit(db, staff.id, "update_demo_settings", "demo")
    db.commit()
    # Giá và thời lượng chỉ áp dụng cho đơn mới; đơn đã đặt giữ giá trong ticket_items.
    notify(request, "*")
    return pricing.current(db)


@router.get("/audit")
def audit_log(db: Session = Depends(get_runtime_session)):
    rows = db.scalars(select(AdminAudit).order_by(AdminAudit.at.desc(), AdminAudit.id.desc()).limit(100))
    return {"items": [{"actor_id": r.actor_id, "action": r.action, "target": r.target, "at": r.at} for r in rows]}
