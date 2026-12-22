"""Hồ sơ, lượt tham quan có hạn giờ, hành trình 6 khu vực và luồng cập nhật SSE."""
import asyncio
import json
from time import time
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .accounts import COOKIE, _digest, _public, active_account, check_write, notify, session_account
from ..database.database import get_runtime_session
from ..database.visitor_models import Account, Journey, JourneyZone
from ..services import visit_wallet

router = APIRouter(prefix="/api/account", tags=["visitor-workspace"])


class Profile(BaseModel):
    display_name: str = Field(min_length=2, max_length=80)

    @field_validator("display_name", mode="before")
    @classmethod
    def clean_name(cls, value):
        return " ".join(str(value or "").split())


class Preferences(BaseModel):
    auto_renew: bool


class VisitedZone(BaseModel):
    zone_id: Literal["museum", "flag", "bridge", "donbienphong", "union", "monument"]


def state(db, account):
    wallet = visit_wallet.state(db, account.id)
    if account.role == "admin":
        return {**wallet, "allowed": True, "account": _public(account), "reason": "admin"}
    return {**wallet, "account": _public(account)}


def journey_public(db, journey_id):
    zones = db.scalars(select(JourneyZone.zone_id).where(JourneyZone.journey_id == journey_id)
                       .order_by(JourneyZone.visited_at, JourneyZone.zone_id)).all()
    return {"id": journey_id, "visited": list(zones), "total": 6}


def own_journey(db, journey_id, account_id):
    if db.scalar(select(Journey.id).where(Journey.id == journey_id, Journey.account_id == account_id)) is None:
        raise HTTPException(404, "Không tìm thấy hành trình của tài khoản này.")


@router.post("/journeys", dependencies=[Depends(check_write)], status_code=201)
def start_journey(account=Depends(active_account), db: Session = Depends(get_runtime_session)):
    if not state(db, account)["allowed"]:
        raise HTTPException(403, "Cần lượt tham quan đang có hiệu lực.")
    journey = Journey(id=uuid4().hex, account_id=account.id, created_at=time())
    db.add(journey)
    db.commit()
    return {"id": journey.id, "visited": [], "total": 6}


@router.get("/journeys/{journey_id}")
def get_journey(journey_id: str, response: Response, account=Depends(active_account),
                db: Session = Depends(get_runtime_session)):
    response.headers["Cache-Control"] = "no-store"
    own_journey(db, journey_id, account.id)
    return journey_public(db, journey_id)


@router.post("/journeys/{journey_id}/visited", dependencies=[Depends(check_write)])
def visit_zone(journey_id: str, body: VisitedZone, account=Depends(active_account),
               db: Session = Depends(get_runtime_session)):
    if not state(db, account)["allowed"]:
        raise HTTPException(403, "Lượt tham quan đã kết thúc.")
    own_journey(db, journey_id, account.id)
    try:
        # Khoá chính (journey_id, zone_id): gửi trùng hoặc đồng thời chỉ lưu một dòng.
        with db.begin_nested():
            db.add(JourneyZone(journey_id=journey_id, zone_id=body.zone_id, visited_at=time()))
    except IntegrityError:
        pass
    db.commit()
    return journey_public(db, journey_id)


@router.get("/profile")
def profile(response: Response, account=Depends(active_account), db: Session = Depends(get_runtime_session)):
    response.headers["Cache-Control"] = "no-store"
    created_at = db.scalar(select(Account.created_at).where(Account.id == account.id))
    return {**_public(account), "created_at": created_at}


@router.patch("/profile", dependencies=[Depends(check_write)])
def update_profile(body: Profile, request: Request, account=Depends(active_account),
                   db: Session = Depends(get_runtime_session)):
    db.execute(update(Account).where(Account.id == account.id).values(display_name=body.display_name))
    db.commit()
    notify(request, account.id)
    return {"display_name": body.display_name}


@router.post("/visit/start", dependencies=[Depends(check_write)])
def start(request: Request, account=Depends(active_account), db: Session = Depends(get_runtime_session)):
    if account.role != "admin":
        visit_wallet.start(db, account.id, events=request.app.state.events)
    return state(db, account)


@router.post("/visit/heartbeat", dependencies=[Depends(check_write)])
def heartbeat(request: Request, account=Depends(active_account), db: Session = Depends(get_runtime_session)):
    if account.role != "admin":
        visit_wallet.start(db, account.id, renew=True, events=request.app.state.events)
    return state(db, account)


@router.patch("/preferences", dependencies=[Depends(check_write)])
def preferences(body: Preferences, request: Request, account=Depends(active_account),
                db: Session = Depends(get_runtime_session)):
    db.execute(update(Account).where(Account.id == account.id).values(auto_renew=body.auto_renew))
    db.commit()
    notify(request, account.id)
    return state(db, account)


@router.get("/events")
async def events(request: Request, account=Depends(active_account)):
    sessions = request.app.state.runtime_sessions
    bus = request.app.state.events
    digest = _digest(request.cookies.get(COOKIE, ""))

    def signed_in():
        with sessions() as db:
            try:
                return session_account(db, digest) is not None
            except HTTPException:
                return False

    async def stream():
        from starlette.concurrency import run_in_threadpool
        revision = -1
        checked = 0
        while not await request.is_disconnected():
            if time() - checked > 10:
                if not await run_in_threadpool(signed_in):
                    yield "event: signed-out\ndata: {}\n\n"
                    return
                checked = time()
            latest = bus.revision(account.id, account.role == "admin")
            if latest != revision:
                revision = latest
                yield "data: " + json.dumps({"revision": revision}) + "\n\n"
            else:
                yield ": keepalive\n\n"
            await asyncio.sleep(.5)
    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})
