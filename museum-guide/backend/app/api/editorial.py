"""Runtime editorial content beside the preserved archive."""
from collections import Counter
from time import time
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, HttpUrl, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .accounts import admin_account, check_write
from ..database.database import get_runtime_session, get_session
from ..database.models import Chunk, Source, IMPORT_EXCLUDED
from ..database.visitor_models import Account, EditorialEntry, Ticket
from ..schemas import VisitContext

router = APIRouter(prefix="/api", tags=["editorial"])
admin = APIRouter(prefix="/admin", dependencies=[Depends(admin_account)])
EntryKind = Literal["history", "source", "exhibit", "zone"]


class Entry(BaseModel):
    kind: EntryKind
    zone_id: Literal["bridge", "flag", "museum", "monument", "union", "donbienphong"]
    title: str = Field(min_length=1, max_length=160)
    text: str = Field(default="", max_length=2000)
    url: HttpUrl | None = None
    chunk_id: str | None = Field(default=None, max_length=48)
    published: bool = False

    @field_validator("title")
    @classmethod
    def clean_title(cls, value):
        if not value.strip():
            raise ValueError("Cần tiêu đề.")
        return value.strip()

    @field_validator("url")
    @classmethod
    def safe_url(cls, url):
        if url and (url.username or url.password):
            raise ValueError("URL không được chứa thông tin đăng nhập.")
        return url


def approved_evidence(archive, chunk_id):
    if not chunk_id:
        return None
    return archive.execute(select(Chunk, Source).join(Source).where(
        Chunk.chunk_id == chunk_id, Chunk.verification_status == "reviewed_verified",
        Source.verification_status.not_in(IMPORT_EXCLUDED))).first()


def evidence_json(chunk, source):
    return {"chunk_id": chunk.chunk_id, "content": chunk.content, "title": chunk.title,
            "source_id": source.source_id, "source_title": source.title, "source_type": source.source_type,
            "printed_page": chunk.printed_page, "pdf_page": chunk.pdf_page, "section": chunk.section,
            "provision": chunk.provision, "url": source.url}


def serialize(entry):
    return {key: getattr(entry, key) for key in (
        "id", "kind", "zone_id", "title", "text", "url", "chunk_id", "published", "updated_at")}


def validate_publish(body, request, archive):
    if not body.published:
        return
    if body.kind in ("history", "exhibit"):
        scope = request.app.state.visits.resolve(VisitContext(zone_id=body.zone_id), "vi")
        if not scope or body.chunk_id not in scope.chunk_ids or approved_evidence(archive, body.chunk_id) is None:
            raise HTTPException(422, "Cần đoạn tư liệu đã xác minh và thuộc khu vực này.")
    if body.kind == "source" and body.url is None:
        raise HTTPException(422, "Nguồn tham khảo cần URL HTTP hoặc HTTPS.")
    if body.kind == "zone" and not body.text.strip():
        raise HTTPException(422, "Cần thông tin tham quan của khu vực.")


def values(body):
    return dict(body.model_dump(mode="json"), updated_at=int(time()))


@admin.get("/entries")
def list_entries(db: Session = Depends(get_runtime_session)):
    return {"items": [serialize(row) for row in db.scalars(
        select(EditorialEntry).order_by(EditorialEntry.updated_at.desc(), EditorialEntry.id))]}


@admin.get("/evidence")
def list_evidence(zone_id: str, request: Request, archive: Session = Depends(get_session)):
    if not request.app.state.visits.has_scope(zone_id, None, None):
        raise HTTPException(404, "Không có khu vực này.")
    scope = request.app.state.visits.resolve(VisitContext(zone_id=zone_id), "vi")
    result = archive.execute(select(Chunk, Source).join(Source).where(
        Chunk.chunk_id.in_(scope.chunk_ids), Chunk.verification_status == "reviewed_verified",
        Source.verification_status.not_in(IMPORT_EXCLUDED)).order_by(Chunk.title, Chunk.chunk_id))
    return {"items": [evidence_json(chunk, source) for chunk, source in result]}


@admin.post("/entries", status_code=201, dependencies=[Depends(check_write)])
def create(body: Entry, request: Request, db: Session = Depends(get_runtime_session),
           archive: Session = Depends(get_session)):
    validate_publish(body, request, archive)
    entry = EditorialEntry(id=uuid4().hex, **values(body))
    db.add(entry)
    db.commit()
    return serialize(entry)


def find(db, entry_id):
    entry = db.get(EditorialEntry, entry_id)
    if entry is None:
        raise HTTPException(404, "Không tìm thấy mục.")
    return entry


@admin.put("/entries/{entry_id}", dependencies=[Depends(check_write)])
def replace(entry_id: str, body: Entry, request: Request, db: Session = Depends(get_runtime_session),
            archive: Session = Depends(get_session)):
    entry = find(db, entry_id)
    validate_publish(body, request, archive)
    for key, value in values(body).items():
        setattr(entry, key, value)
    db.commit()
    return serialize(entry)


@admin.delete("/entries/{entry_id}", status_code=204, dependencies=[Depends(check_write)])
def remove(entry_id: str, db: Session = Depends(get_runtime_session)):
    db.delete(find(db, entry_id))
    db.commit()


@admin.get("/stats")
def stats(request: Request, db: Session = Depends(get_runtime_session)):
    if getattr(request.app.state, 'mongo', None) is not None:
        entries = Counter(db.scalars(select(EditorialEntry.kind).where(EditorialEntry.published.is_(True))))
        return {**request.app.state.mongo.statistics(), 'published': dict(entries)}
    tickets = db.execute(select(Ticket.status, func.count(), func.sum(Ticket.quantity), func.sum(Ticket.total_vnd))
                         .group_by(Ticket.status)).all()
    entries = Counter(db.scalars(select(EditorialEntry.kind).where(EditorialEntry.published.is_(True))))
    return {"visitors": db.scalar(select(func.count()).select_from(Account).where(Account.role == "visitor")),
            "tickets": {status: count for status, count, _, _ in tickets},
            "admissions": sum(quantity for status, _, quantity, _ in tickets if status == "used"),
            "demo_total_vnd": sum(total for status, _, _, total in tickets if status in ("paid", "used")),
            "published": dict(entries)}


@router.get("/editorial/{zone_id}")
def published(zone_id: str, request: Request, db: Session = Depends(get_runtime_session),
              archive: Session = Depends(get_session)):
    if not request.app.state.visits.has_scope(zone_id, None, None):
        raise HTTPException(404, "Không có khu vực này.")
    entries = db.scalars(select(EditorialEntry).where(EditorialEntry.zone_id == zone_id,
                        EditorialEntry.published.is_(True)).order_by(EditorialEntry.updated_at.desc(), EditorialEntry.id))
    items = []
    for entry in entries:
        row = serialize(entry)
        if entry.kind in ("history", "exhibit"):
            evidence = approved_evidence(archive, entry.chunk_id)
            if evidence is None:
                continue
            row.update(text="", url=None, evidence=evidence_json(*evidence))
        items.append(row)
    return {"items": items}


router.include_router(admin)
