"""Đặt vé, thanh toán (VNPAY hoặc mô phỏng) và soát vé QR dùng một lần, lưu trên CSDL quan hệ (PostgreSQL)."""
from base64 import b64encode
from datetime import date, datetime, timedelta
from io import BytesIO
from secrets import token_urlsafe
from time import time
from typing import Annotated, Literal
from urllib.parse import parse_qs, urlparse
from uuid import uuid4
from zoneinfo import ZoneInfo
import logging
import re

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from .accounts import active_account, admin_account, check_write, notify
from ..database.database import get_runtime_session
from ..database.visitor_models import Account, Ticket, TicketEvent, TicketItem, Visit
from ..services import pricing, vnpay
from ..services.pricing import PRICE

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api/tickets", tags=["tickets"])
TICKET_TYPES = pricing.DEFAULT_PRICES
TicketType = Literal["adult", "student", "senior", "child"]
Count = Annotated[int, Field(ge=0, le=10, strict=True)]
MAX_GUESTS = 10
QR_PREFIX = "museum-ticket:"
UPLOAD_LIMIT = 2 * 1024 * 1024
NO_CACHE = {"Cache-Control": "no-store"}
SPENDABLE = ("paid", "used")
VNPAY_ACTOR = "vnpay:"  # actor_id của sự kiện paid do VNPAY xác nhận: vnpay:<mã giao dịch>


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


class PaymentScan(BaseModel):
    code: str = Field(min_length=32, max_length=2048)


def ticket_items(ticket):
    counts = {item.kind: item.quantity for item in ticket.items}
    return {kind: counts[kind] for kind in TICKET_TYPES if kind in counts}


def vnpay_transactions(db, tickets):
    """{mã đơn: mã giao dịch VNPAY} của các đơn đã trả qua VNPAY."""
    ids = [t.id for t in tickets if t.status in SPENDABLE]
    if not ids:
        return {}
    rows = db.execute(select(TicketEvent.ticket_id, TicketEvent.actor_id).where(
        TicketEvent.ticket_id.in_(ids), TicketEvent.type == "paid", TicketEvent.actor_id.startswith(VNPAY_ACTOR)))
    return {ticket_id: actor.removeprefix(VNPAY_ACTOR) for ticket_id, actor in rows}


def format_ticket(ticket, transactions=None):
    """Thông tin vé công khai: không có account_id, qr_token hay payment_token."""
    row = {key: getattr(ticket, key) for key in (
        "id", "quantity", "visit_date", "total_vnd", "status", "created_at", "used_at")}
    transaction = (transactions or {}).get(ticket.id)
    return dict(row, items=ticket_items(ticket), payment="vnpay" if transaction else "demo",
                payment_ref=transaction)


def usage(ticket):
    consumed = ticket.consumed_units if ticket.status in SPENDABLE else 0
    return {"web_consumed": consumed,
            "web_remaining": max(0, ticket.quantity - consumed) if ticket.status in SPENDABLE else 0}


def owned_ticket(ticket, transactions=None):
    return {**format_ticket(ticket, transactions), **usage(ticket), "duration_seconds": ticket.duration_seconds,
            "payment_path": "/pay#token=" + ticket.payment_token
            if ticket.payment_token and ticket.status == "pending" else None}


def fresh(statement):
    return statement.execution_options(populate_existing=True)


def owned(db, account_id, ticket_id):
    ticket = db.scalar(fresh(select(Ticket).where(Ticket.id == ticket_id, Ticket.account_id == account_id)))
    if ticket is None:
        raise HTTPException(404, "Không tìm thấy vé.")
    return ticket


def transition(db, request, account_id, ticket_id, status, actor_id, **values):
    """Chuyển đơn từ pending bằng một câu UPDATE có điều kiện: hai yêu cầu đồng thời chỉ một bên thắng."""
    changed = db.execute(update(Ticket).where(Ticket.id == ticket_id, Ticket.account_id == account_id,
                                              Ticket.status == "pending").values(status=status, **values)).rowcount
    if changed:
        db.add(TicketEvent(ticket_id=ticket_id, type=status, actor_id=actor_id, at=time()))
    ticket = owned(db, account_id, ticket_id)
    if not changed and ticket.status != status:
        db.rollback()
        raise HTTPException(409, "Trạng thái vé đã thay đổi.")
    db.commit()
    notify(request, account_id)
    return owned_ticket(ticket)


def demo_only(request, ticket):
    """Khi đã bật VNPAY, đơn có tiền không được tự xác nhận bằng thanh toán mô phỏng (vé 0 đồng thì được)."""
    if ticket.status == "pending" and ticket.total_vnd > 0 and vnpay.enabled(request.app.state.settings):
        raise HTTPException(409, "Đơn này cần thanh toán qua VNPAY.")


def qr_bytes(text, scale):
    import cv2

    matrix = cv2.QRCodeEncoder_create().encode(text)
    matrix = cv2.copyMakeBorder(matrix, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
    matrix = cv2.resize(matrix, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)
    ok, png = cv2.imencode(".png", matrix)
    if not ok:
        raise HTTPException(500, "Không tạo được ảnh QR.")
    return png.tobytes()


def qr_png(text, scale):
    return Response(qr_bytes(text, scale), media_type="image/png", headers=NO_CACHE)


@router.get("/offer")
def offer(request: Request, db: Session = Depends(get_runtime_session)):
    current = pricing.current(db)
    return {"price_vnd": PRICE, "today": today().isoformat(),
            "payment": "vnpay" if vnpay.enabled(request.app.state.settings) else "demo",
            "last_date": (today() + timedelta(days=90)).isoformat(),
            "types": [{"id": kind, "price_vnd": price} for kind, price in current["prices"].items()],
            "max_guests": MAX_GUESTS, "duration_seconds": current["duration_seconds"]}


@router.post("", status_code=201, dependencies=[Depends(check_write)])
def create(body: Order, request: Request, account: Account = Depends(active_account),
           db: Session = Depends(get_runtime_session)):
    if body.visit_date < today() or (body.visit_date - today()).days > 90:
        raise HTTPException(422, "Chọn ngày tham quan trong 90 ngày tới.")
    current = pricing.current(db)
    prices = current["prices"]
    items = {kind: body.items[kind] for kind in TICKET_TYPES if kind in body.items}
    now = int(time())
    ticket = Ticket(id=uuid4().hex, account_id=account.id, visit_date=body.visit_date.isoformat(),
                    quantity=sum(items.values()), total_vnd=sum(prices[kind] * count for kind, count in items.items()),
                    duration_seconds=current["duration_seconds"], consumed_units=0,
                    payment_token=token_urlsafe(32), status="pending", created_at=now,
                    items=[TicketItem(kind=kind, quantity=count, unit_price_vnd=prices[kind]) for kind, count in items.items()])
    db.add(ticket)
    db.flush()
    db.add(TicketEvent(ticket_id=ticket.id, type="created", actor_id=account.id, at=time()))
    db.commit()
    notify(request, account.id)
    return owned_ticket(ticket)


@router.get("")
def list_tickets(response: Response, account: Account = Depends(active_account),
                 db: Session = Depends(get_runtime_session)):
    response.headers.update(NO_CACHE)
    rows = list(db.scalars(fresh(select(Ticket).where(Ticket.account_id == account.id)
                                 .order_by(Ticket.created_at.desc(), Ticket.id).limit(100))))
    # Lịch sử tham quan: các lượt đã dùng của từng đơn (vào lúc nào, dài bao lâu, kết thúc thế nào).
    visits: dict[str, list[dict]] = {}
    if rows:
        for v in db.scalars(select(Visit).where(Visit.account_id == account.id, Visit.ticket_id.in_([t.id for t in rows]))
                            .order_by(Visit.started_at)):
            visits.setdefault(v.ticket_id, []).append({
                "started_at": v.started_at, "expires_at": v.expires_at, "ended_at": v.ended_at,
                "end_reason": v.end_reason, "duration_seconds": v.duration_seconds})
    transactions = vnpay_transactions(db, rows)
    return {"items": [{**owned_ticket(ticket, transactions), "visits": visits.get(ticket.id, [])} for ticket in rows]}


@router.post("/payment/scan", dependencies=[Depends(check_write)])
def payment_scan(body: PaymentScan, request: Request, account: Account = Depends(active_account),
                 db: Session = Depends(get_runtime_session)):
    code = body.code.strip()
    if code.startswith("museum-payment:"):
        token = code.removeprefix("museum-payment:")
    else:
        url = urlparse(code)
        if url.path != "/pay" or url.scheme not in ("http", "https"):
            raise HTTPException(422, "Đây không phải QR thanh toán mô phỏng.")
        token = parse_qs(url.fragment).get("token", [""])[0]
    if not re.fullmatch(r"[\w-]{43}", token, re.ASCII):
        raise HTTPException(422, "Mã thanh toán không hợp lệ.")
    ticket = db.scalar(fresh(select(Ticket).where(Ticket.payment_token == token, Ticket.account_id == account.id)))
    if ticket is None:
        raise HTTPException(404, "Không tìm thấy đơn thanh toán của tài khoản này.")
    if ticket.status == "pending" and ticket.visit_date < today().isoformat():
        raise HTTPException(409, "Đơn đã qua ngày tham quan.")
    demo_only(request, ticket)
    return transition(db, request, account.id, ticket.id, "paid", account.id, qr_token=token_urlsafe(24))


@router.get("/{ticket_id}/payment-qr")
def payment_qr(ticket_id: str, request: Request, origin: str = Query(max_length=200),
               account: Account = Depends(active_account), db: Session = Depends(get_runtime_session)):
    ticket = owned(db, account.id, ticket_id)
    if ticket.status != "pending":
        raise HTTPException(409, "Đơn không còn chờ thanh toán.")
    if not ticket.payment_token:
        ticket.payment_token = token_urlsafe(32)
        db.commit()
    allowed = {v.strip().rstrip("/") for v in request.app.state.settings.cors_origins.split(",")}
    if origin.rstrip("/") not in allowed and origin not in ("http://localhost:5173", "http://127.0.0.1:5173"):
        raise HTTPException(422, "Địa chỉ web thanh toán không hợp lệ.")
    return qr_png(origin.rstrip("/") + "/pay#token=" + ticket.payment_token, 7)


@router.post("/{ticket_id}/pay-demo", dependencies=[Depends(check_write)])
def pay_demo(ticket_id: str, request: Request, account: Account = Depends(active_account),
             db: Session = Depends(get_runtime_session)):
    ticket = owned(db, account.id, ticket_id)
    if ticket.status == "pending" and ticket.visit_date < today().isoformat():
        raise HTTPException(409, "Ngày tham quan đã qua.")
    demo_only(request, ticket)
    return transition(db, request, account.id, ticket_id, "paid", account.id, qr_token=token_urlsafe(24))


@router.post("/{ticket_id}/vnpay", dependencies=[Depends(check_write)])
def vnpay_start(ticket_id: str, request: Request, response: Response, account: Account = Depends(active_account),
                db: Session = Depends(get_runtime_session)):
    """Link thanh toán VNPAY và ảnh QR của chính link đó, hết hạn sau vnpay.EXPIRE_MINUTES phút."""
    response.headers.update(NO_CACHE)
    settings = request.app.state.settings
    ticket = owned(db, account.id, ticket_id)
    if not vnpay.enabled(settings):
        raise HTTPException(409, "Chưa cấu hình cổng VNPAY.")
    if ticket.status != "pending":
        raise HTTPException(409, "Đơn không còn chờ thanh toán.")
    if ticket.visit_date < today().isoformat():
        raise HTTPException(409, "Ngày tham quan đã qua.")
    if ticket.total_vnd <= 0:
        raise HTTPException(409, "Đơn 0 đồng không cần thanh toán qua VNPAY.")
    url = vnpay.payment_url(settings, ticket.id, ticket.total_vnd, vnpay.client_ip(request))
    return {"url": url, "qr": "data:image/png;base64," + b64encode(qr_bytes(url, 6)).decode(),
            "expires_in": vnpay.EXPIRE_MINUTES * 60}


def vnpay_params(request):
    return {key: value for key, value in request.query_params.items() if key.startswith("vnp_")}


def vnpay_confirm(db, request, params):
    """Xử lý kết quả VNPAY, trả (RspCode, Message) theo quy ước IPN. Gọi lại nhiều lần vẫn chỉ xác nhận một lần."""
    if not vnpay.verify(params, request.app.state.settings.vnpay_hash_secret.get_secret_value()):
        return "97", "Invalid signature"
    ticket = db.scalar(fresh(select(Ticket).where(Ticket.id == vnpay.ticket_id_from(params))))
    if ticket is None:
        return "01", "Order not found"
    if params.get("vnp_Amount") != str(ticket.total_vnd * 100):
        return "04", "Invalid amount"
    if not vnpay.succeeded(params):  # Khách hủy hoặc thẻ lỗi: đơn vẫn chờ thanh toán, trả lại được.
        return ("00", "Confirm Success") if ticket.status == "pending" else ("02", "Order already confirmed")
    actor = (VNPAY_ACTOR + params.get("vnp_TransactionNo", ""))[:32]
    changed = db.execute(update(Ticket).where(Ticket.id == ticket.id, Ticket.status == "pending")
                         .values(status="paid", qr_token=token_urlsafe(24))).rowcount
    if changed:
        db.add(TicketEvent(ticket_id=ticket.id, type="paid", actor_id=actor, at=time()))
        db.commit()
        notify(request, ticket.account_id)
        return "00", "Confirm Success"
    db.rollback()
    if not db.scalar(select(TicketEvent.id).where(TicketEvent.ticket_id == ticket.id, TicketEvent.type == "paid",
                                                  TicketEvent.actor_id == actor)):
        # Đơn đã hủy hoặc đã trả bằng giao dịch khác: khách bị trừ tiền mà không có vé mới, phải hoàn tiền tay.
        log.error("Cần hoàn tiền VNPAY: đơn %s, giao dịch %s", ticket.id, actor)
    return "02", "Order already confirmed"


@router.get("/vnpay/ipn")
def vnpay_ipn(request: Request, db: Session = Depends(get_runtime_session)):
    """Máy chủ VNPAY gọi về; luôn trả HTTP 200 kèm RspCode."""
    code, message = vnpay_confirm(db, request, vnpay_params(request))
    return {"RspCode": code, "Message": message}


@router.get("/vnpay/return")
def vnpay_return(request: Request, response: Response, db: Session = Depends(get_runtime_session)):
    """Trang kết quả đọc trạng thái đơn. Không cần đăng nhập (điện thoại quét QR có thể chưa đăng nhập) nên
    không trả mã QR soát vé hay thông tin tài khoản."""
    response.headers.update(NO_CACHE)
    params = vnpay_params(request)
    settings = request.app.state.settings
    if not vnpay.verify(params, settings.vnpay_hash_secret.get_secret_value()):
        raise HTTPException(400, "Kết quả thanh toán không hợp lệ.")
    if settings.vnpay_confirm_on_return:
        vnpay_confirm(db, request, params)
    ticket = db.scalar(fresh(select(Ticket).where(Ticket.id == vnpay.ticket_id_from(params))))
    if ticket is None:
        raise HTTPException(404, "Không tìm thấy đơn vé.")
    return {"order": ticket.id[-8:], "status": ticket.status, "total_vnd": ticket.total_vnd,
            "quantity": ticket.quantity, "success": vnpay.succeeded(params)}


@router.post("/{ticket_id}/cancel", dependencies=[Depends(check_write)])
def cancel(ticket_id: str, request: Request, account: Account = Depends(active_account),
           db: Session = Depends(get_runtime_session)):
    return transition(db, request, account.id, ticket_id, "cancelled", account.id)


@router.get("/{ticket_id}/qr")
def qr(ticket_id: str, account: Account = Depends(active_account), db: Session = Depends(get_runtime_session)):
    ticket = owned(db, account.id, ticket_id)
    if ticket.status != "paid":
        raise HTTPException(409, "Mã QR chỉ có trên vé đã thanh toán và chưa sử dụng.")
    return qr_png(QR_PREFIX + ticket.qr_token, 8)


def inspect_ticket(db, request, code, consume, staff_id):
    token = code.strip().removeprefix(QR_PREFIX)
    if not re.fullmatch(r"[\w-]{32}", token, re.ASCII):
        raise HTTPException(422, "Mã QR vé không hợp lệ.")
    ticket = db.scalar(fresh(select(Ticket).where(Ticket.qr_token == token)))
    if ticket is None:
        raise HTTPException(404, "Không tìm thấy vé.")
    if ticket.status != "paid":
        raise HTTPException(409, "Vé đã sử dụng hoặc không còn hiệu lực.")
    visit = today().isoformat()
    if ticket.visit_date != visit:
        raise HTTPException(409, "Vé chỉ có hiệu lực vào ngày đã đặt.")
    if consume:
        now = int(time())
        admitted = db.execute(update(Ticket).where(Ticket.id == ticket.id, Ticket.status == "paid",
                                                   Ticket.visit_date == visit).values(status="used", used_at=now)).rowcount
        if not admitted:
            db.rollback()
            raise HTTPException(409, "Vé đã được sử dụng.")
        db.add(TicketEvent(ticket_id=ticket.id, type="admitted", actor_id=staff_id, at=time()))
        db.commit()
        ticket = db.scalar(fresh(select(Ticket).where(Ticket.id == ticket.id)))
        notify(request, ticket.account_id)
    return format_ticket(ticket, vnpay_transactions(db, [ticket]))


@router.post("/check", dependencies=[Depends(check_write)])
def check(body: Check, request: Request, account: Account = Depends(admin_account),
          db: Session = Depends(get_runtime_session)):
    return inspect_ticket(db, request, body.code, body.consume, account.id)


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


@router.post("/scan", dependencies=[Depends(check_write)])
async def scan(request: Request, account: Account = Depends(admin_account), db: Session = Depends(get_runtime_session)):
    data = bytearray()
    async for part in request.stream():
        if len(data) + len(part) > UPLOAD_LIMIT:
            raise HTTPException(413, "Ảnh QR vượt quá 2 MB.")
        data.extend(part)
    code = await run_in_threadpool(decode_qr, data)
    ticket = await run_in_threadpool(inspect_ticket, db, request, code, False, account.id)
    return {"code": code, "ticket": ticket}


@router.get("/day", dependencies=[Depends(admin_account)])
def day(response: Response, visit_date: date | None = None, db: Session = Depends(get_runtime_session)):
    """Gate dashboard for one date. Rows omit account data: staff only need the order and its state."""
    response.headers.update(NO_CACHE)
    visit_date = (visit_date or today()).isoformat()
    rows = db.scalars(fresh(select(Ticket).where(Ticket.visit_date == visit_date, Ticket.status.in_(SPENDABLE))
                            .order_by(Ticket.used_at.desc().nulls_last(), Ticket.created_at.desc(), Ticket.id))).all()
    transactions = vnpay_transactions(db, rows[:200])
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
            "items": [format_ticket(ticket, transactions) for ticket in rows[:200]]}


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
        # Tìm theo chuỗi nguyên văn (autoescape), ký tự % hay _ không thành ký tự đại diện.
        needle = q.strip().lower()
        conditions.append(or_(Ticket.id.contains(needle, autoescape=True),
                              Account.email.contains(needle, autoescape=True)))
    base = select(Ticket, Account.email).join(Account, Account.id == Ticket.account_id).where(*conditions)
    total = db.scalar(select(func.count()).select_from(base.subquery()))
    rows = db.execute(fresh(base.order_by(Ticket.created_at.desc(), Ticket.id)
                            .offset((page - 1) * page_size).limit(page_size))).all()
    transactions = vnpay_transactions(db, [ticket for ticket, _ in rows])
    return {"items": [{**format_ticket(ticket, transactions), **usage(ticket), "email": email} for ticket, email in rows],
            "total": total, "page": page, "page_size": page_size}
