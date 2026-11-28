from __future__ import annotations

from hashlib import sha256
from time import perf_counter

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from ..database import repository as R
from ..database.database import get_runtime_session, get_session
from ..schemas import ChatRequest

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat")
async def chat(req: ChatRequest, request: Request, response: Response, db: Session = Depends(get_runtime_session),
               archive: Session = Depends(get_session)):
    start = perf_counter()
    st = request.app.state
    scope = st.visits.resolve(req.context, req.language)
    session_id = req.session_id
    if req.context is not None:
        context_key = scope.ids.model_dump_json() if scope else "invalid-context"
        session_id = sha256(f"{session_id}|{context_key}".encode()).hexdigest()
    history = R.recent_messages(db, session_id, 6) if scope or req.context is None else []
    db.rollback()
    if req.context is None and len(history) < 6 and st.settings.runtime_db_path is not None:
        history = R.recent_messages(archive, session_id, 6 - len(history)) + history
        archive.rollback()
    result = await st.rag.answer(req.message, req.language, history, scope)
    p = result.payload
    if scope or req.context is None:
        R.save_message(db, session_id, "user", req.message, p["language"])
        R.save_message(db, session_id, "assistant", p["answer"], p["language"])
        db.commit()
    trace = result.trace
    if not trace.get("answer_cached"):
        rerank_ms = trace.get("rerank_ms", 0)
        retrieval_ms = max(0, trace.get("retrieval_ms", 0) - rerank_ms)
        response.headers["Server-Timing"] = (
            f"retrieval;dur={retrieval_ms:.2f}, rerank;dur={rerank_ms:.2f}, "
            f"llm;dur={trace.get('generation_ms', 0):.2f}, total;dur={(perf_counter() - start) * 1000:.2f}"
        )
    return p


@router.get("/search")
def search(q: str, request: Request, k: int = 6, source_type: str | None = None, chapter: str | None = None,
           area_id: str | None = None, topic_id: str | None = None,
           zone_id: str | None = None, item_id: str | None = None):
    """Chỉ truy xuất (không gọi LLM) – dùng để kiểm tra/ debug retrieval."""
    if not q.strip() or len(q) > 400:
        from fastapi import HTTPException
        raise HTTPException(422, "q không hợp lệ")
    st = request.app.state
    flt = {}
    if source_type: flt["source_types"] = [source_type]
    if chapter: flt["chapter_ids"] = [chapter]
    if area_id: flt["area_id"] = area_id
    if topic_id: flt["topic_id"] = topic_id
    if zone_id: flt["zone_id"] = zone_id
    if item_id: flt["item_id"] = item_id
    hits, qp = st.index.search(q, k=min(max(k, 1), 20), flt=flt or None)
    out = []
    for h in hits:
        c = st.index.chunk(h.chunk_id)
        out.append({"chunk_id": h.chunk_id, "score": h.score, "coverage": h.coverage, "components": h.components, "source_id": c["source_id"], "source_title": c["source_title"],
                    "source_type": c["source_type"], "chapter": c["chapter"], "pdf_page": c["pdf_page"], "printed_page": c["printed_page"], "printed_page_end": c["printed_page_end"],
                    "provision": c.get("provision"), "section": c.get("section"),
                    "source_url": c.get("source_url"), "area_id": c.get("area_id"), "topic_id": c.get("topic_id"),
                    "zone_id": c.get("zone_id"), "item_id": c.get("item_id"),
                    "verification_status": c.get("verification_status"), "content": c["content"]})
    return {"query": q, "language": qp["language"], "glossary_hits": qp["glossary_hits"],
            "mode": qp.get("mode", "sparse"), "rerank_ms": qp.get("rerank_ms", 0), "results": out}
