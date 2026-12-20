"""Kiểm tra, nạp và kiểm duyệt tài liệu cho Knowledge Base SQLite."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.engine import URL

from .config import Settings
from .database import import_store as store, models as M
from .database.repository import load_chunks
from .services.embedding_service import dense_collection, fingerprint, update_vector_index
from .services.retrieval_service import create_retrieval


def reindex(settings: Settings) -> dict:
    path = store.database_path(settings.database_url)
    with store.maintenance_lock(path), store.read_store(path) as db:
        chunks = load_chunks(db)
        if settings.embedding_backend == "tfidf":
            return {"sqlite_chunks": len(chunks), "dense": "disabled", "restart_backend": True}
        if not chunks:
            raise ValueError("SQLite chưa có đoạn tư liệu đủ điều kiện truy xuất.")
        return {**update_vector_index(settings, chunks), "restart_backend": True}


def status(db, source_id: str | None, batch_id: str | None, limit: int) -> dict:
    result = {
        "sqlite_sources": db.scalar(select(func.count()).select_from(M.Source)),
        "sqlite_chunks": db.scalar(select(func.count()).select_from(M.Chunk)),
        "retrievable_chunks": len(load_chunks(db)),
        "batches": [],
    }
    documents = store.registry(db)
    if source_id:
        document, source = store.get_document(db, source_id)
        documents = [document]
    result["documents"] = []
    for document in documents:
        source = db.get(M.Source, document.source_id)
        result["documents"].append({
            "source_id": source.source_id, "title": source.title, "author": source.author, "publisher": source.publisher,
            "url": source.url, "language": source.language, "source_type": source.source_type,
            "accessed_at": source.accessed_date, "publication_date": source.document_date,
            "section_scopes": document.details.get("section_scopes", {}),
            "review_status": source.verification_status, "active_chunks": len(document.chunk_ids),
            "file_hash": document.file_hash, "content_hash": document.content_hash,
            **{k: document.details[k] for k in ("filename", "origin", "zone_id", "topic_id", "item_id", "review")},
            **({"pages": document.details["pages"], "chunk_ids": document.chunk_ids} if source_id else {}),
        })
    if store.tables_ready(db):
        query = select(M.ImportBatch).order_by(M.ImportBatch.sequence.desc()).limit(limit)
        if batch_id:
            query = query.where(M.ImportBatch.batch_id == batch_id)
        result["batches"] = [{**b.report, "operation": b.operation, "created_at": b.created_at,
                              "rolled_back_at": b.rolled_back_at, "rollback_backup": b.rollback_backup}
                             for b in db.scalars(query)]
    if batch_id and not result["batches"]:
        raise ValueError(f"Không tìm thấy lô: {batch_id}.")
    return result


def indexed(db, settings: Settings, source_id: str, query: str | None) -> tuple[dict, bool]:
    source = db.get(M.Source, source_id)
    if source is None:
        raise ValueError(f"Không tìm thấy nguồn: {source_id}.")
    chunks = load_chunks(db)
    selected = {c["chunk_id"]: c for c in chunks if c["source_id"] == source_id}
    result = {"source_id": source_id, "review_status": source.verification_status,
              "bm25_ready_on_start": bool(selected), "sqlite_chunk_ids": sorted(selected),
              "dense": "disabled", "dense_chunk_count": 0}
    ready = bool(selected)
    if settings.embedding_backend == "onnx":
        try:
            client, collection = dense_collection(settings, chunks)
            matching = 0
            ids = list(selected)
            for start in range(0, len(ids), 512):
                found = collection.get(ids=ids[start:start + 512], include=["metadatas"])
                matching += sum(
                    (record or {}).get("revision") == fingerprint(selected[cid])
                    for cid, record in zip(found["ids"], found["metadatas"])
                )
            result.update(dense="ready" if matching == len(selected) else "stale", dense_chunk_count=matching)
            ready &= matching == len(selected)
        except Exception as exc:  # Chroma unavailable/stale must still report the lexical state.
            result.update(dense="unavailable", dense_error=str(exc))
            ready = False
    if query and selected:
        index = create_retrieval(settings, chunks)
        hits, trace = index.search(query, k=10)
        result["query"] = {"text": query, "mode": trace.get("mode"), "rerank_ms": trace.get("rerank_ms", 0),
                           "reranker_available": index.neural is not None,
                           "hits": [{"chunk_id": hit.chunk_id, "source_id": index.chunk(hit.chunk_id)["source_id"],
                                     "rank": hit.rank, "pdf_page": index.chunk(hit.chunk_id).get("pdf_page"),
                                     "section": index.chunk(hit.chunk_id).get("section")} for hit in hits]}
        ready &= any(hit.chunk_id in selected for hit in hits)
    result["indexed"] = ready
    return result, ready


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", type=Path, help="Tệp SQLite (mặc định DATABASE_URL).")
    p.add_argument("--vector-db", type=Path, help="Thư mục chỉ mục vector numpy (mặc định VECTOR_DB_PATH).")
    p.add_argument("--backup-dir", type=Path, help="Mặc định: thư mục <tên-db>.kb-backups cạnh SQLite.")
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("check", "import"):
        c = sub.add_parser(name, help="Kiểm tra tài liệu." if name == "check" else "Nạp tài liệu vào SQLite.")
        c.add_argument("files", type=Path, nargs="+")
        c.add_argument("--max-chars", type=int, default=900)
    for name in ("review", "withdraw"):
        c = sub.add_parser(name, help="Kiểm duyệt nguồn." if name == "review" else "Rút nguồn khỏi truy xuất, giữ dữ liệu và liên kết.")
        c.add_argument("source_id")
        c.add_argument("--reviewer", required=True)
        c.add_argument("--note", default="")
        if name == "review":
            c.add_argument("--status", choices=("approved", "pending", "rejected"), required=True)
    s = sub.add_parser("status", help="Xem tài liệu, lô import và số liệu SQLite.")
    s.add_argument("--source")
    s.add_argument("--batch")
    s.add_argument("--limit", type=int, default=15)
    sub.add_parser("reindex", help="Đồng bộ tăng dần chỉ mục vector numpy từ SQLite khi backend đã dừng.")
    i = sub.add_parser("indexed", help="Đối chiếu ID của nguồn trong SQLite và chỉ mục.")
    i.add_argument("source_id")
    i.add_argument("--query")
    r = sub.add_parser("rollback", help="Hoàn tác lô ghi gần nhất, bảo toàn nguồn khác.")
    r.add_argument("batch_id")
    for name in ("import", "review", "withdraw", "reindex", "rollback"):
        sub.choices[name].add_argument("--apply", action="store_true", required=True, help="Xác nhận chạy thao tác ghi.")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    code = 0
    try:
        s = Settings()
        if args.db:
            target = args.db.resolve()
            s.database_url = URL.create("sqlite", database=str(target)).render_as_string(hide_password=False)
            s.vector_db_path = target.with_name(f"{target.name}.chroma")
        if args.vector_db:
            s.vector_db_path = args.vector_db.resolve()
        path = store.database_path(s.database_url)
        backup_dir = args.backup_dir.resolve() if args.backup_dir else path.with_name(f"{path.name}.kb-backups")
        cmd = args.command
        if cmd in {"check", "import"} and not 200 <= args.max_chars <= 2000:
            raise ValueError("--max-chars cần nằm trong khoảng 200–2000.")
        if cmd == "import":
            result = store.import_files(path, args.files, args.max_chars, backup_dir,
                                        Path(s.images_root) / "knowledge_base/zones.json")
        elif cmd in {"review", "withdraw"}:
            statuses = {"approved": store.APPROVED, "pending": store.PENDING, "rejected": store.REJECTED}
            value = store.WITHDRAWN if cmd == "withdraw" else statuses[args.status]
            if not args.reviewer.strip():
                raise ValueError("--reviewer không được để trống.")
            result = store.set_review(path, args.source_id, value, args.reviewer.strip(), args.note, backup_dir)
        elif cmd == "rollback":
            result = store.rollback_batch(path, args.batch_id, backup_dir)
        elif cmd == "reindex":
            result = reindex(s)
        else:
            with store.read_store(path) as db:
                if cmd == "check":
                    documents, report = store.plan(db, args.files, args.max_chars,
                                                   Path(s.images_root) / "knowledge_base/zones.json")
                    result = {"files": report, "would_write": len(documents)}
                elif cmd == "status":
                    result = status(db, args.source, args.batch, max(1, min(args.limit, 100)))
                else:
                    result, ready = indexed(db, s, args.source_id, args.query)
                    code = 0 if ready else 2
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except ValidationError as exc:
        for entry in exc.errors(include_input=False, include_url=False):
            print(f"{args.command}: {'.'.join(map(str, entry['loc']))}: {entry['msg']}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"{args.command}: {exc}", file=sys.stderr)
        return 1
    return code


if __name__ == "__main__":
    raise SystemExit(main())
