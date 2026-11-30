"""Local ticket workflow with simulated payment and single-use QR admission."""
from datetime import date, datetime, timedelta
from io import BytesIO
from secrets import token_urlsafe
from time import time
from typing import Annotated, Literal
from uuid import uuid4
from zoneinfo import ZoneInfo
import json
import re

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from .accounts import active_account, admin_account, check_write
from ..database.database import get_runtime_session
from ..database.visitor_models import Account, Ticket

router = APIRouter(prefix="/api/tickets", tags=["tickets"])
PRICE = 30_000
# Demo prices. Staff check the age or student card at the gate; the QR carries no personal data.
TICKET_TYPES = {"adult": PRICE, "student": 15_000, "senior": 15_000, "child": 0}
TicketType = Literal["adult", "student", "senior", "child"]
Count = Annotated[int, Field(ge=0, le=10, strict=True)]
MAX_GUESTS = 10
QR_PREFIX = "museum-ticket:"
UPLOAD_LIMIT = 2 * 1024 * 1024
NO_CACHE = {"Cache-Control": "no-store"}


def today():
    return datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()


class Order(BaseModel):
    visit_date: date
    quantity: int | None = Field(default=None, ge=1, le=MAX_GUESTS, strict=True)  # Legacy: adult tickets.
    items: dict[TicketType, Count] | None = None

    @model_validator(mode="after")
    def count_guests(self):
        if self.items is None:
            self.items = {"adult": self.quantity} if self.quantity else {}
        elif self.quantity is not None:
            raise ValueError("Chỉ gửi items hoặc quantity.")
        self.items = {kind: count for kind, count in self.items.items() if count}
        if not 1 <= sum(self.items.values()) <= MAX_GUESTS:
            raise ValueError(f"Chọn từ 1 đến {MAX_GUESTS} khách.")
        return self


class Check(BaseModel):
    code: str = Field(min_length=16, max_length=128)
    consume: bool = False


def ticket_items(ticket):
    return json.loads(ticket.items) if ticket.items else {"adult": ticket.quantity}


def format_ticket(ticket):
    row = {key: getattr(ticket, key) for key in (
        "id", "quantity", "visit_date", "total_vnd", "status", "created_at", "used_at")}
    return dict(row, items=ticket_items(ticket), payment="demo")


def owned(db, account, ticket_id):
    ticket = db.scalar(select(Ticket).where(Ticket.id == ticket_id, Ticket.account_id == account.id).execution_options(populate_existing=True))
    if ticket is None:
        raise HTTPException(404, "Không tìm thấy vé.")
    return ticket


@router.get("/offer")
def offer():
    return {"price_vnd": PRICE, "today": today().isoformat(), "payment": "demo",
            "last_date": (today() + timedelta(days=90)).isoformat(),
            "types": [{"id": kind, "price_vnd": price} for kind, price in TICKET_TYPES.items()],
            "max_guests": MAX_GUESTS}


@router.post("", status_code=201, dependencies=[Depends(check_write)])
def create(body: Order, account: Account = Depends(active_account), db: Session = Depends(get_runtime_session)):
    if body.visit_date < today() or (body.visit_date - today()).days > 90:
        raise HTTPException(422, "Chọn ngày tham quan trong 90 ngày tới.")
    items = {kind: body.items[kind] for kind in TICKET_TYPES if kind in body.items}
    ticket = Ticket(id=uuid4().hex, account_id=account.id, visit_date=body.visit_date.isoformat(),
                    quantity=sum(items.values()), items=json.dumps(items),
                    total_vnd=sum(TICKET_TYPES[kind] * count for kind, count in items.items()),
                    status="pending", created_at=int(time()))
    db.add(ticket)
    db.commit()
    return format_ticket(ticket)


@router.get("")
def list_tickets(response: Response, account: Account = Depends(active_account),
                 db: Session = Depends(get_runtime_session)):
    response.headers.update(NO_CACHE)
    return {"items": [format_ticket(ticket) for ticket in db.scalars(
        select(Ticket).where(Ticket.account_id == account.id).order_by(Ticket.created_at.desc(), Ticket.id).limit(100))]}


def change_pending(db, account, ticket_id, status, **values):
    result = db.execute(update(Ticket).where(Ticket.id == ticket_id, Ticket.account_id == account.id,
                                             Ticket.status == "pending").values(status=status, **values))
    ticket = owned(db, account, ticket_id)
    if not result.rowcount and ticket.status != status:
        raise HTTPException(409, "Trạng thái vé đã thay đổi.")
    db.commit()
    return format_ticket(ticket)


@router.post("/{ticket_id}/pay-demo", dependencies=[Depends(check_write)])
def pay_demo(ticket_id: str, account: Account = Depends(active_account), db: Session = Depends(get_runtime_session)):
    ticket = owned(db, account, ticket_id)
    if ticket.status == "pending" and ticket.visit_date < today().isoformat():
        raise HTTPException(409, "Ngày tham quan đã qua.")
    return change_pending(db, account, ticket_id, "paid", qr_token=token_urlsafe(24))


@router.post("/{ticket_id}/cancel", dependencies=[Depends(check_write)])
def cancel(ticket_id: str, account: Account = Depends(active_account), db: Session = Depends(get_runtime_session)):
    return change_pending(db, account, ticket_id, "cancelled")


@router.get("/{ticket_id}/qr")
def qr(ticket_id: str, account: Account = Depends(active_account), db: Session = Depends(get_runtime_session)):
    import cv2

    ticket = owned(db, account, ticket_id)
    if ticket.status != "paid":
        raise HTTPException(409, "Mã QR chỉ có trên vé đã thanh toán và chưa sử dụng.")
    matrix = cv2.QRCodeEncoder_create().encode(QR_PREFIX + ticket.qr_token)
    matrix = cv2.copyMakeBorder(matrix, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
    matrix = cv2.resize(matrix, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    ok, png = cv2.imencode(".png", matrix)
    if not ok:
        raise HTTPException(500, "Không tạo được ảnh QR.")
    return Response(png.tobytes(), media_type="image/png", headers=NO_CACHE)


def inspect_ticket(db, code, consume):
    token = code.strip().removeprefix(QR_PREFIX)
    if not re.fullmatch(r"[\w-]{32}", token, re.ASCII):
        raise HTTPException(422, "Mã QR vé không hợp lệ.")
    ticket = db.scalar(select(Ticket).where(Ticket.qr_token == token))
    if ticket is None:
        raise HTTPException(404, "Không tìm thấy vé.")
    if ticket.status != "paid":
        raise HTTPException(409, "Vé không còn hiệu lực.")
    if ticket.visit_date != today().isoformat():
        raise HTTPException(409, "Vé chỉ có hiệu lực vào ngày đã đặt.")
    if consume:
        used_at = int(time())
        result = db.execute(update(Ticket).where(Ticket.id == ticket.id, Ticket.status == "paid")
                            .values(status="used", used_at=used_at))
        if not result.rowcount:
            raise HTTPException(409, "Vé đã được sử dụng.")
        db.commit()
    return format_ticket(ticket)


@router.post("/check", dependencies=[Depends(check_write), Depends(admin_account)])
def check(body: Check, db: Session = Depends(get_runtime_session)):
    return inspect_ticket(db, body.code, body.consume)


def decode_qr(raw):
    import cv2
    import numpy as np
    from PIL import Image, ImageOps, UnidentifiedImageError

    try:
        with Image.open(BytesIO(raw), formats=["PNG", "JPEG", "WEBP"]) as picture:
            if picture.width * picture.height > 12_000_000:
                raise ValueError("Ảnh quá lớn.")
            picture = ImageOps.exif_transpose(picture)
            picture.thumbnail((1600, 1600))
            code, _, _ = cv2.QRCodeDetector().detectAndDecode(np.array(picture.convert("L")))
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError, cv2.error) as exc:
        raise HTTPException(422, "Không đọc được ảnh QR.") from exc
    if not code.startswith(QR_PREFIX):
        raise HTTPException(422, "Ảnh không chứa mã QR vé.")
    return code


@router.post("/scan", dependencies=[Depends(check_write), Depends(admin_account)])
async def scan(request: Request, db: Session = Depends(get_runtime_session)):
    data = bytearray()
    async for part in request.stream():
        if len(data) + len(part) > UPLOAD_LIMIT:
            raise HTTPException(413, "Ảnh QR vượt quá 2 MB.")
        data.extend(part)
    code = await run_in_threadpool(decode_qr, data)
    return {"code": code, "ticket": inspect_ticket(db, code, False)}


@router.get("/day", dependencies=[Depends(admin_account)])
def day(response: Response, visit_date: date | None = None, db: Session = Depends(get_runtime_session)):
    """Gate dashboard for one date. Rows omit account data: staff only need the order and its state."""
    response.headers.update(NO_CACHE)
    visit_date = (visit_date or today()).isoformat()
    rows = db.scalars(select(Ticket).where(Ticket.visit_date == visit_date, Ticket.status.in_(("paid", "used")))
                      .order_by(Ticket.used_at.desc().nulls_last(), Ticket.created_at.desc(), Ticket.id)).all()
    expected, admitted = {}, {}
    for ticket in rows:
        for kind, count in ticket_items(ticket).items():
            expected[kind] = expected.get(kind, 0) + count
            if ticket.status == "used":
                admitted[kind] = admitted.get(kind, 0) + count
    return {"visit_date": visit_date, "orders": len(rows),
            "guests": sum(expected.values()), "admitted": sum(admitted.values()),
            "by_type": {kind: {"booked": expected.get(kind, 0), "admitted": admitted.get(kind, 0)}
                        for kind in TICKET_TYPES},
            "items": [format_ticket(ticket) for ticket in rows[:200]]}


@router.get("/orders", dependencies=[Depends(admin_account)])
def orders(response: Response, visit_date: date | None = None,
           status: Literal["pending", "paid", "used", "cancelled"] | None = None,
           q: str = Query(default="", max_length=254),
           page: int = Query(default=1, ge=1), page_size: int = Query(default=25, ge=1, le=100),
           db: Session = Depends(get_runtime_session)):
    """Admin-only order ledger, including unpaid and cancelled demo bookings."""
    response.headers.update(NO_CACHE)
    conditions = []
    if visit_date:
        conditions.append(Ticket.visit_date == visit_date.isoformat())
    if status:
        conditions.append(Ticket.status == status)
    if q.strip():
        conditions.append(or_(Ticket.id.contains(q.strip(), autoescape=True),
                              Account.email.contains(q.strip(), autoescape=True)))
    base = select(Ticket, Account.email).join(Account, Account.id == Ticket.account_id).where(*conditions)
    total = db.scalar(select(func.count()).select_from(base.subquery()))
    rows = db.execute(base.order_by(Ticket.created_at.desc(), Ticket.id)
                      .offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": [{**format_ticket(ticket), "email": email} for ticket, email in rows],
            "total": total, "page": page, "page_size": page_size, "payment": "demo"}
