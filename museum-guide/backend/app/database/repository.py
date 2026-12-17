"""Truy vấn DB → dict thuần (tách tầng dữ liệu khỏi API/service)."""
from __future__ import annotations

import json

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
        # Phạm vi theo từng đoạn (chunk_scopes, ghi khi sửa metadata) ưu tiên hơn theo mục và theo tài liệu:
        # một bài báo trích nhiều đoạn chung một mục nhưng nói về các hiện vật khác nhau.
        scope = (details.get("chunk_scopes", {}).get(chunk.chunk_id)
                 or details.get("section_scopes", {}).get(chunk.section) or details)
        row = row_to_dict(chunk)
        if details:
            row.update({key: scope[key] for key in ("area_id", "zone_id", "topic_id", "item_id") if scope.get(key)})
        row.update(source_url=url, author=author, publisher=publisher, publication_date=date, accessed_at=accessed)
        result.append(row)
    return result


def load_images(db: Session) -> list[dict]:
    return [row_to_dict(i) for i in db.scalars(select(M.Image).order_by(M.Image.image_id)).all()]


# Siêu dữ liệu nhỏ của một lượt (nơi hỏi, lượt từ chối) nằm cuối `content` sau dấu phân cách này,
# để không phải đổi lược đồ bảng chat_messages (bảng có cả trong kho lưu trữ, không có migrate cột).
_META_SEP = "\n\x1f"


def recent_messages(db: Session, session_id: str, limit: int = 6) -> list[dict]:
    rows = db.scalars(select(M.ChatMessage).where(M.ChatMessage.session_id == session_id).order_by(M.ChatMessage.id.desc()).limit(limit)).all()
    out = []
    for r in reversed(rows):
        content, _, raw = r.content.partition(_META_SEP)
        try:
            meta = json.loads(raw) if raw else {}
        except ValueError:
            meta = {}
        out.append({**(meta if isinstance(meta, dict) else {}), "role": r.role, "content": content})
    return out


def save_message(db: Session, session_id: str, role: str, content: str, language: str | None,
                 meta: dict | None = None) -> None:
    """`meta` (tuỳ chọn, vd. {"place": "Cây cầu hai màu sơn"} hay {"insufficient": True}) được đọc lại qua recent_messages."""
    text = content[:4000].replace("\x1f", " ")
    if meta:
        text += _META_SEP + json.dumps(meta, ensure_ascii=False)[:400]
    db.add(M.ChatMessage(session_id=session_id, role=role, content=text, language=language))


def chunk_image_links(db: Session) -> dict[str, list[tuple[str, str]]]:
    """chunk_id -> [(image_id, link_basis)] cho quan hệ ảnh→đoạn (in trong sách / topic_corroborated)."""
    out: dict[str, list[tuple[str, str]]] = {}
    for r in db.scalars(select(M.Relation).where(M.Relation.from_type == "image", M.Relation.to_type == "chunk")).all():
        out.setdefault(r.to_id, []).append((r.from_id, r.basis))
    # ưu tiên liên kết trực tiếp
    for k in out:
        out[k].sort(key=lambda x: 0 if x[1] != "topic_corroborated" else 1)
    return out


def load_events(db: Session) -> list[dict]:
    """Dòng thời gian (bảng events) cho tool get_timeline, theo ngày."""
    rows = db.scalars(select(M.Event).order_by(M.Event.date_iso, M.Event.event_id)).all()
    keys = ("event_id", "date_iso", "date_label", "title_vi", "title_en", "title_zh", "summary_vi", "period", "source_id")
    return [{k: getattr(r, k) for k in keys} for r in rows]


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
