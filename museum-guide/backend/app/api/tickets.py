"""Controller (MVC) cho vé: nhận yêu cầu HTTP, kiểm tra quyền và dữ liệu vào, gọi Model ở
`services/ticket_service.py`, trả JSON hoặc ảnh QR cho View (React).
"""
from datetime import date, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session

from .accounts import active_account, admin_account, check_write
from ..database.database import get_runtime_session
from ..database.visitor_models import Account
from ..services import ticket_service as tickets
# Re-exported for mongo_tickets.py and existing tests.
from ..services.ticket_service import MAX_GUESTS, PRICE, QR_PREFIX, TICKET_TYPES, decode_qr, format_ticket, today  # noqa: F401

router = APIRouter(prefix="/api/tickets", tags=["tickets"])
TicketType = Literal["adult", "student", "senior", "child"]
Count = Annotated[int, Field(ge=0, le=10, strict=True)]
UPLOAD_LIMIT = 2 * 1024 * 1024
NO_CACHE = {"Cache-Control": "no-store"}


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


@router.get("/offer")
def offer():
    return {"price_vnd": PRICE, "today": today().isoformat(), "payment": "demo",
            "last_date": (today() + timedelta(days=90)).isoformat(),
            "types": [{"id": kind, "price_vnd": price} for kind, price in TICKET_TYPES.items()],
            "max_guests": MAX_GUESTS}


@router.post("", status_code=201, dependencies=[Depends(check_write)])
def create(body: Order, account: Account = Depends(active_account), db: Session = Depends(get_runtime_session)):
    return tickets.create_order(db, account, body.visit_date, body.items)


@router.get("")
def list_tickets(response: Response, account: Account = Depends(active_account),
                 db: Session = Depends(get_runtime_session)):
    response.headers.update(NO_CACHE)
    return {"items": tickets.list_for_account(db, account)}


@router.post("/{ticket_id}/pay-demo", dependencies=[Depends(check_write)])
def pay_demo(ticket_id: str, account: Account = Depends(active_account), db: Session = Depends(get_runtime_session)):
    return tickets.pay_demo(db, account, ticket_id)


@router.post("/{ticket_id}/cancel", dependencies=[Depends(check_write)])
def cancel(ticket_id: str, account: Account = Depends(active_account), db: Session = Depends(get_runtime_session)):
    return tickets.cancel(db, account, ticket_id)


@router.get("/{ticket_id}/qr")
def qr(ticket_id: str, account: Account = Depends(active_account), db: Session = Depends(get_runtime_session)):
    return Response(tickets.qr_png(db, account, ticket_id), media_type="image/png", headers=NO_CACHE)


@router.post("/check", dependencies=[Depends(check_write), Depends(admin_account)])
def check(body: Check, db: Session = Depends(get_runtime_session)):
    return tickets.inspect_ticket(db, body.code, body.consume)


@router.post("/scan", dependencies=[Depends(check_write), Depends(admin_account)])
async def scan(request: Request, db: Session = Depends(get_runtime_session)):
    data = bytearray()
    async for part in request.stream():
        if len(data) + len(part) > UPLOAD_LIMIT:
            raise HTTPException(413, "Ảnh QR vượt quá 2 MB.")
        data.extend(part)
    code = await run_in_threadpool(decode_qr, data)
    return {"code": code, "ticket": tickets.inspect_ticket(db, code, False)}


@router.get("/day", dependencies=[Depends(admin_account)])
def day(response: Response, visit_date: date | None = None, db: Session = Depends(get_runtime_session)):
    """Gate dashboard for one date. Rows omit account data: staff only need the order and its state."""
    response.headers.update(NO_CACHE)
    return tickets.day_summary(db, visit_date)


@router.get("/orders", dependencies=[Depends(admin_account)])
def orders(response: Response, visit_date: date | None = None,
           status: Literal["pending", "paid", "used", "cancelled"] | None = None,
           q: str = Query(default="", max_length=254),
           page: int = Query(default=1, ge=1), page_size: int = Query(default=25, ge=1, le=100),
           db: Session = Depends(get_runtime_session)):
    """Admin-only order ledger, including unpaid and cancelled demo bookings."""
    response.headers.update(NO_CACHE)
    return tickets.order_ledger(db, visit_date, status, q, page, page_size)
