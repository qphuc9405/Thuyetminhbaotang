"""SQLite là nguồn chuẩn. Mọi thao tác ghi KB đi qua snapshot và một giao dịch."""
from __future__ import annotations

import os
import sqlite3
import uuid
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from fcntl import LOCK_EX, flock
from pathlib import Path

from sqlalchemy import create_engine, delete, inspect, or_, select
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import Session

from ..config import ROOT
from ..services.document_import import Parsed, chunk_rows, parse, read_input
from ..services.visit_context import ContextManager
from . import models as M
from .repository import row_to_dict

ZONES_PATH = ROOT / "knowledge_base/zones.json"
RESEARCH_ROOT = ROOT / "research_sources"

PENDING = "pending_review"
APPROVED = "reviewed_verified"
REJECTED = "rejected"
WITHDRAWN = "withdrawn"
SUPERSEDED = "superseded"


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def database_path(url: str) -> Path:
    parsed = make_url(url)
    if parsed.drivername not in {"sqlite", "sqlite+pysqlite"} or not parsed.database or parsed.database == ":memory:" or parsed.query:
        raise ValueError("Cần đường dẫn tới một tệp SQLite trên đĩa.")
    path = Path(parsed.database).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Không có SQLite: {path}")
    return path


def tables_ready(db: Session) -> bool:
    return inspect(db.connection()).has_table(M.ImportedDocument.__tablename__)


def _engine(path: Path, *, readonly: bool):
    url = URL.create("sqlite", database=path.as_uri(), query={"mode": "ro" if readonly else "rw", "uri": "true"})
    return create_engine(url, connect_args={"timeout": 30})


@contextmanager
def read_store(path: Path):
    engine = _engine(path, readonly=True)
    try:
        with Session(engine) as db:
            # Explicit transaction keeps status, plan and index snapshots on one SQLite revision.
            db.connection().exec_driver_sql("BEGIN")
            yield db
    finally:
        engine.dispose()


@contextmanager
def maintenance_lock(path: Path):
    # Shared by the importer and both index entry points, even with separate backup directories.
    with path.with_name(f"{path.name}.kb.lock").open("a") as lock:
        flock(lock, LOCK_EX)
        yield


def backup(path: Path, directory: Path, backup_id: str) -> Path:
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = directory / f"{backup_id}.sqlite3"
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=30)) as source, \
             closing(sqlite3.connect(target)) as destination:
            source.backup(destination)
            if destination.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                raise ValueError("Backup SQLite không vượt qua quick_check.")
        return target
    except BaseException:
        target.unlink()
        raise


@contextmanager
def write_store(path: Path):
    with maintenance_lock(path):
        engine = _engine(path, readonly=False)
        try:
            with engine.connect() as connection:
                connection.exec_driver_sql("PRAGMA foreign_keys=ON")
                connection.exec_driver_sql("BEGIN IMMEDIATE")
                with Session(bind=connection) as db:
                    yield db
                    db.flush()
                    connection.commit()
        finally:
            engine.dispose()


def _schema(db: Session):
    M.Base.metadata.create_all(db.connection(), tables=[M.ImportedDocument.__table__, M.ImportBatch.__table__])


def registry(db: Session) -> list[M.ImportedDocument]:
    return list(db.scalars(select(M.ImportedDocument).order_by(M.ImportedDocument.source_id))) if tables_ready(db) else []


def plan(db: Session, paths: list[Path], max_chars: int, zones_path: Path = ZONES_PATH) -> tuple[list[Parsed], list[dict]]:
    current = registry(db)
    identities = {doc.identity: doc for doc in current}
    hashes = {doc.content_hash: doc.source_id for doc in current}
    inputs = {doc.details["input_hash"]: doc for doc in current}
    batch_urls: dict[str, str] = {}
    prepared: list[Parsed] = []
    seen: dict[str, Parsed] = {}
    seen_sources: set[str] = set()
    report: list[dict] = []
    scopes = None

    def validate_scope(path: Path, zone: str | None, topic: str | None, item: str | None) -> None:
        nonlocal scopes
        if zone is None:
            return
        if scopes is None:
            scopes = ContextManager(zones_path, [], {})
        if not scopes.has_scope(zone, topic, item):
            location = "/".join(value for value in (zone, topic, item) if value)
            raise ValueError(f"{path.name}: vị trí tham quan không hợp lệ ({location}) trong {zones_path.name}.")

    def validate_sections(path: Path, sections: dict) -> None:
        for scope in sections.values():
            validate_scope(path, scope["zone_id"], scope.get("topic_id"), scope.get("item_id"))

    for path in paths:
        resolved = path.resolve()
        if resolved.is_relative_to(RESEARCH_ROOT) and (
            "originals" in resolved.relative_to(RESEARCH_ROOT).parts or resolved.name in {"README.md", "SOURCES.md"}
        ):
            raise ValueError(f"{path.name}: mục lục hoặc bản gốc đã có mã nguồn, hãy dùng nguồn hiện có.")
        data = read_input(path, max_chars)
        if same := inputs.get(data[3]):
            # Same bytes, overrides and parser: bypass OCR even when the file has been copied.
            validate_scope(path, same.details.get("zone_id"), same.details.get("topic_id"), same.details.get("item_id"))
            validate_sections(path, same.details.get("section_scopes", {}))
            source = db.get(M.Source, same.source_id)
            report.append({"file": path.name, "source_id": same.source_id, "action": "unchanged",
                           "title": source.title, "language": source.language, "chunks": len(same.chunk_ids),
                           "review_status": source.verification_status, "pdf_pages": same.details["pages"]})
            continue
        doc = parse(path, data, max_chars)
        meta = doc.metadata
        validate_scope(path, meta.zone_id, meta.topic_id, meta.item_id)
        validate_sections(path, meta.model_dump()["section_scopes"])
        old = identities.get(doc.identity)
        if old and old.source_id != doc.source_id:
            raise ValueError(f"{path.name}: không thể đổi mã nguồn của định danh đã nhập.")
        if meta.existing_source_id:
            source = db.get(M.Source, doc.source_id)
            if not source or not meta.url or source.url != meta.url:
                raise ValueError(f"{path.name}: mã nguồn hiện có phải khớp chính xác URL và định danh.")
            if not old and (any(row.source_id == doc.source_id for row in current) or db.scalar(
                select(M.Chunk.chunk_id).where(M.Chunk.source_id == doc.source_id).limit(1)
            )):
                raise ValueError(f"{path.name}: nguồn hiện có đã chứa đoạn văn hoặc do lô khác quản lý.")
        if prev := seen.get(doc.identity):
            if prev.revision != doc.revision:
                raise ValueError(f"Hai phiên bản dùng cùng mã nguồn trong một lô: {doc.source_id}.")
            report.append({**doc.summary(), "action": "duplicate"})
            continue
        if doc.source_id in seen_sources:
            raise ValueError(f"Hai định danh dùng cùng mã nguồn trong một lô: {doc.source_id}.")
        duplicate = hashes.get(doc.content_hash)
        if duplicate and duplicate != doc.source_id:
            if old:
                raise ValueError(f"{doc.source_id}: nội dung trùng nguồn {duplicate}.")
            report.append({**doc.summary(), "source_id": duplicate, "action": "duplicate"})
            continue
        if doc.metadata.url:
            known = batch_urls.get(doc.metadata.url) or db.scalar(
                select(M.Source.source_id).where(M.Source.url == doc.metadata.url, M.Source.source_id != doc.source_id).limit(1))
            if known:
                if old:
                    raise ValueError(f"{doc.source_id}: URL đã thuộc nguồn {known}.")
                report.append({**doc.summary(), "source_id": known, "action": "duplicate_url"})
                continue
        if not old and not meta.existing_source_id and db.get(M.Source, doc.source_id):
            raise ValueError(f"ID đã tồn tại ngoài importer: {doc.source_id}.")
        if old and old.revision == doc.revision:
            report.append({**doc.summary(), "action": "unchanged"})
            continue
        seen[doc.identity] = doc
        seen_sources.add(doc.source_id)
        hashes[doc.content_hash] = doc.source_id
        if doc.metadata.url:
            batch_urls[doc.metadata.url] = doc.source_id
        prepared.append(doc)
        action = "update" if old else "enrich" if meta.existing_source_id else "add"
        report.append({**doc.summary(), "action": action})
    return prepared, report


def _snapshot(db: Session, source_id: str) -> dict | None:
    document = db.get(M.ImportedDocument, source_id)
    source = db.get(M.Source, source_id)
    if source is None:
        return None
    chunks = db.scalars(select(M.Chunk).where(M.Chunk.source_id == source_id))
    return {"document": row_to_dict(document) if document else None,
            "source": row_to_dict(source), "chunks": [row_to_dict(c) for c in chunks]}


def _apply_doc(db: Session, doc: Parsed) -> dict:
    sid, meta = doc.source_id, doc.metadata
    row = db.get(M.ImportedDocument, sid)
    existing = {chunk.chunk_id: chunk for chunk in db.scalars(select(M.Chunk).where(M.Chunk.source_id == sid))}
    rows = chunk_rows(doc, sid)
    retired = set(row.chunk_ids if row else ()) - rows.keys()
    for cid in retired:
        existing[cid].verification_status = SUPERSEDED
        existing[cid].needs_review = True
    source = db.get(M.Source, sid) or M.Source(source_id=sid)
    source.title = meta.title
    source.source_type = meta.source_type
    source.classification = meta.classification
    source.language = meta.language
    source.access_status = "local_import"
    source.verification_status = PENDING
    for key, value in {"author": meta.author, "publisher": meta.publisher, "url": meta.url,
                       "document_date": meta.document_date, "accessed_date": meta.accessed_at,
                       "notes": meta.origin}.items():
        if value is not None or not meta.existing_source_id:
            setattr(source, key, value)
    db.add(source)
    db.flush()
    for values in rows.values():
        old_chunk = existing.get(values["chunk_id"])
        if old_chunk is not None:
            values["image_ids"] = old_chunk.image_ids
            values["keywords"] = old_chunk.keywords
        db.merge(M.Chunk(**values))
    details = {"filename": doc.path.name, "input_hash": doc.input_hash, "origin": meta.origin,
               "zone_id": meta.zone_id, "topic_id": meta.topic_id, "item_id": meta.item_id,
               "pages": doc.pages, "review": None}
    if meta.section_scopes:
        details["section_scopes"] = meta.model_dump()["section_scopes"]
    db.merge(M.ImportedDocument(source_id=sid, identity=doc.identity, file_hash=doc.file_hash,
                                 content_hash=doc.content_hash, revision=doc.revision,
                                 chunk_ids=list(rows), details=details))
    return {"source_id": sid, "chunks_added": len(rows.keys() - existing.keys()), "chunks_retired": len(retired),
            "chunks_reused": len(rows.keys() & existing.keys()), "active_chunks": len(rows), "review_status": PENDING}


def _journal(db, batch_id, operation, report, before):
    db.add(M.ImportBatch(batch_id=batch_id, operation=operation, created_at=now(), report=report, before=before))


def import_files(path: Path, files: list[Path], max_chars: int, backup_dir: Path, zones_path: Path = ZONES_PATH) -> dict:
    with write_store(path) as db:
        documents, listing = plan(db, files, max_chars, zones_path)
        report = {"files": listing, "sources_added": sum(x["action"] == "add" for x in listing),
                  "sources_updated": sum(x["action"] in {"update", "enrich"} for x in listing), "chunks_added": 0,
                  "chunks_retired": 0, "chunks_reused": 0, "batch_id": None}
        if documents:
            batch_id = uuid.uuid4().hex
            report.update(batch_id=batch_id, backup=str(backup(path, backup_dir, batch_id)))
            _schema(db)
            before = {doc.source_id: _snapshot(db, doc.source_id) for doc in documents}
            report["documents"] = [_apply_doc(db, doc) for doc in documents]
            for key in ("chunks_added", "chunks_retired", "chunks_reused"):
                report[key] = sum(doc[key] for doc in report["documents"])
            _journal(db, batch_id, "import", report, before)
    return report


def get_document(db: Session, source_id: str) -> tuple[M.ImportedDocument, M.Source]:
    doc = db.get(M.ImportedDocument, source_id) if tables_ready(db) else None
    if doc is None:
        raise ValueError(f"Không tìm thấy nguồn do importer quản lý: {source_id}.")
    return doc, db.get(M.Source, source_id)


def set_review(path: Path, source_id: str, status: str, reviewer: str, note: str, backup_dir: Path) -> dict:
    with write_store(path) as db:
        document, source = get_document(db, source_id)
        batch_id = uuid.uuid4().hex
        report = {"batch_id": batch_id, "source_id": source_id, "review_status": status,
                  "chunks_affected": len(document.chunk_ids), "backup": str(backup(path, backup_dir, batch_id))}
        before = {source_id: _snapshot(db, source_id)}
        source.verification_status = status
        document.details = {**document.details, "review": {"status": status, "reviewer": reviewer, "note": note, "at": now()}}
        for chunk_id in document.chunk_ids:
            chunk = db.get(M.Chunk, chunk_id)
            chunk.verification_status = status
            chunk.needs_review = status != APPROVED
            chunk.confidence = "high" if status == APPROVED else "unreviewed"
        _journal(db, batch_id, "withdraw" if status == WITHDRAWN else "review", report, before)
    return report


def _assert_safe_to_remove(db: Session, source_id: str, chunk_ids: set[str], remove_source: bool) -> None:
    targets = chunk_ids | ({source_id} if remove_source else set())
    # Polymorphic relations and Image.source_id do not have foreign keys.
    for value in sorted(targets):
        kind = "source" if value == source_id else "chunk"
        relation = db.scalar(select(M.Relation.id).where(or_(
            (M.Relation.from_type == kind) & (M.Relation.from_id == value),
            (M.Relation.to_type == kind) & (M.Relation.to_id == value))).limit(1))
        if relation is not None:
            raise ValueError(f"Không rollback vì {value} đã được liên kết trong relations.")
    if remove_source:
        for model in (M.Image, M.Event, M.Page):
            if db.scalar(select(model.source_id).where(model.source_id == source_id).limit(1)) is not None:
                raise ValueError(f"Không rollback vì {source_id} đang được dùng trong {model.__tablename__}.")


def rollback_batch(path: Path, batch_id: str, backup_dir: Path) -> dict:
    with write_store(path) as db:
        latest = db.scalar(select(M.ImportBatch).where(M.ImportBatch.rolled_back_at.is_(None))
                           .order_by(M.ImportBatch.sequence.desc()).limit(1)) if tables_ready(db) else None
        if latest is None or latest.batch_id != batch_id:
            raise ValueError("Chỉ rollback được lô gần nhất chưa hoàn tác. Xem lệnh status.")
        report = {"batch_id": batch_id, "sources_restored": [], "sources_removed": [],
                  "backup": str(backup(path, backup_dir, f"rollback-{uuid.uuid4().hex}"))}
        for source_id, snapshot in latest.before.items():
            current = {cid for cid in db.scalars(select(M.Chunk.chunk_id).where(M.Chunk.source_id == source_id))}
            wanted = {c["chunk_id"] for c in snapshot["chunks"]} if snapshot else set()
            removed = current - wanted
            _assert_safe_to_remove(db, source_id, removed, snapshot is None)
            for cid in removed:
                db.execute(delete(M.Chunk).where(M.Chunk.chunk_id == cid))
            if snapshot is None:
                db.execute(delete(M.ImportedDocument).where(M.ImportedDocument.source_id == source_id))
                db.execute(delete(M.Source).where(M.Source.source_id == source_id))
                report["sources_removed"].append(source_id)
            else:
                db.merge(M.Source(**snapshot["source"]))
                if snapshot["document"] is None:
                    db.execute(delete(M.ImportedDocument).where(M.ImportedDocument.source_id == source_id))
                else:
                    db.merge(M.ImportedDocument(**snapshot["document"]))
                for chunk in snapshot["chunks"]:
                    db.merge(M.Chunk(**chunk))
                report["sources_restored"].append(source_id)
        latest.rolled_back_at = now()
        latest.rollback_backup = report["backup"]
    return report
