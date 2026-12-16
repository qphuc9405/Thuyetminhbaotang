"""Model (MVC) của nghiệp vụ vé: giá, trạng thái, thanh toán demo, QR một lần và thống kê cổng.

Router `api/tickets.py` (Controller) chỉ nhận yêu cầu HTTP, gọi các hàm ở đây rồi trả JSON cho View (React).
Mọi quy tắc nghiệp vụ và truy vấn bảng `visitor_tickets` nằm ở module này.
"""
from datetime import date, datetime
from io import BytesIO
from secrets import token_urlsafe
from time import time
from uuid import uuid4
from zoneinfo import ZoneInfo
import json
import re

from fastapi import HTTPException
from sqlalchemy import func, or_, select, update

from ..database.visitor_models import Account, Ticket

PRICE = 30_000
# Demo prices. Staff check the age or student card at the gate; the QR carries no personal data.
TICKET_TYPES = {"adult": PRICE, "student": 15_000, "senior": 15_000, "child": 0}
MAX_GUESTS = 10
QR_PREFIX = "museum-ticket:"


def today():
    return datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()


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


def create_order(db, account, visit_date: date, requested: dict):
    if visit_date < today() or (visit_date - today()).days > 90:
        raise HTTPException(422, "Chọn ngày tham quan trong 90 ngày tới.")
    items = {kind: requested[kind] for kind in TICKET_TYPES if kind in requested}
    ticket = Ticket(id=uuid4().hex, account_id=account.id, visit_date=visit_date.isoformat(),
                    quantity=sum(items.values()), items=json.dumps(items),
                    total_vnd=sum(TICKET_TYPES[kind] * count for kind, count in items.items()),
                    status="pending", created_at=int(time()))
    db.add(ticket)
    db.commit()
    return format_ticket(ticket)


def list_for_account(db, account):
    return [format_ticket(ticket) for ticket in db.scalars(
        select(Ticket).where(Ticket.account_id == account.id).order_by(Ticket.created_at.desc(), Ticket.id).limit(100))]


def change_pending(db, account, ticket_id, status, **values):
    result = db.execute(update(Ticket).where(Ticket.id == ticket_id, Ticket.account_id == account.id,
                                             Ticket.status == "pending").values(status=status, **values))
    ticket = owned(db, account, ticket_id)
    if not result.rowcount and ticket.status != status:
        raise HTTPException(409, "Trạng thái vé đã thay đổi.")
    db.commit()
    return format_ticket(ticket)


def pay_demo(db, account, ticket_id):
    ticket = owned(db, account, ticket_id)
    if ticket.status == "pending" and ticket.visit_date < today().isoformat():
        raise HTTPException(409, "Ngày tham quan đã qua.")
    return change_pending(db, account, ticket_id, "paid", qr_token=token_urlsafe(24))


def cancel(db, account, ticket_id):
    return change_pending(db, account, ticket_id, "cancelled")


def qr_png(db, account, ticket_id) -> bytes:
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
    return png.tobytes()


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


def day_summary(db, visit_date: date | None):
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


def order_ledger(db, visit_date: date | None, status: str | None, q: str, page: int, page_size: int):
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
