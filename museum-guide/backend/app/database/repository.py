"""Truy vấn DB → dict thuần (tách tầng dữ liệu khỏi API/service)."""
from __future__ import annotations

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from . import models as M


def row_to_dict(r, skip=()) -> dict:
    return {c.name: getattr(r, c.name) for c in r.__table__.columns if c.name not in skip}


def load_chunks(db: Session) -> list[dict]:
    query = (select(M.Chunk, M.Source.url, M.Source.author, M.Source.publisher,
                    M.Source.document_date, M.Source.accessed_date).join(M.Source)
             .where(M.Chunk.verification_status.notin_(M.IMPORT_EXCLUDED), M.Source.verification_status.notin_(M.IMPORT_EXCLUDED))
             .order_by(M.Chunk.chunk_id))
    scopes = {}
    if inspect(db.connection()).has_table(M.ImportedDocument.__tablename__):
        for source_id, details in db.execute(select(M.ImportedDocument.source_id, M.ImportedDocument.details)):
            scopes[source_id] = details
    result = []
    for chunk, url, author, publisher, date, accessed in db.execute(query):
        details = scopes.get(chunk.source_id, {})
        scope = details.get("section_scopes", {}).get(chunk.section) or details
        row = row_to_dict(chunk)
        if details:
            row.update({key: scope[key] for key in ("area_id", "zone_id", "topic_id", "item_id") if scope.get(key)})
            row.update(source_url=url, author=author, publisher=publisher, publication_date=date, accessed_at=accessed)
        result.append(row)
    return result


def load_images(db: Session) -> list[dict]:
    return [row_to_dict(i) for i in db.scalars(select(M.Image).order_by(M.Image.image_id)).all()]


def recent_messages(db: Session, session_id: str, limit: int = 6) -> list[dict]:
    rows = db.scalars(select(M.ChatMessage).where(M.ChatMessage.session_id == session_id).order_by(M.ChatMessage.id.desc()).limit(limit)).all()
    return [{"role": r.role, "content": r.content} for r in reversed(rows)]


def save_message(db: Session, session_id: str, role: str, content: str, language: str | None) -> None:
    db.add(M.ChatMessage(session_id=session_id, role=role, content=content[:4000], language=language))


def chunk_image_links(db: Session) -> dict[str, list[tuple[str, str]]]:
    """chunk_id -> [(image_id, link_basis)] cho quan hệ ảnh→đoạn (in trong sách / topic_corroborated)."""
    out: dict[str, list[tuple[str, str]]] = {}
    for r in db.scalars(select(M.Relation).where(M.Relation.from_type == "image", M.Relation.to_type == "chunk")).all():
        out.setdefault(r.to_id, []).append((r.from_id, r.basis))
    # ưu tiên liên kết trực tiếp
    for k in out:
        out[k].sort(key=lambda x: 0 if x[1] != "topic_corroborated" else 1)
    return out


def event_chunk_links(db: Session) -> dict[str, set[str]]:
    query = select(M.Relation.from_id, M.Relation.to_id).where(
        M.Relation.from_type == "event",
        M.Relation.to_type == "chunk",
        M.Relation.relation.in_(("evidenced_by", "documented_by_external_source")),
    )
    links: dict[str, set[str]] = {}
    for event_id, chunk_id in db.execute(query):
        links.setdefault(event_id, set()).add(chunk_id)
    return links
