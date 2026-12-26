from __future__ import annotations

import asyncio
import json
import logging
from hashlib import sha256
from time import perf_counter

from fastapi import APIRouter, Depends, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from ..core.exceptions import AppError
from ..database import repository as R
from ..database.database import get_runtime_session, get_session
from ..schemas import ChatRequest
from ..services import app_state, chat_history
from fastapi import HTTPException

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["chat"])
# Đọc đủ lượt để còn tối đa 4 lượt hợp lệ sau khi RAG bỏ lời từ chối.
HISTORY_MESSAGES = 16


def _account_id(request, db: Session) -> str | None:
    """Tài khoản đang đăng nhập (None khi chạy không yêu cầu đăng nhập, ví dụ bản offline hoặc test)."""
    from .accounts import active_account
    try:
        return active_account(request, db).id
    except HTTPException:
        return None


def _prepare(req: ChatRequest, st, db: Session, archive: Session, account_id: str | None = None):
    """Phạm vi tham quan, session_id (băm theo ngữ cảnh) và lịch sử gần nhất."""
    scope = st.visits.resolve(req.context, req.language)
    session_id = req.session_id
    conv = chat_history.owned(db, account_id, req.conversation_id) if account_id and req.conversation_id else None
    if conv is not None:
        # Hỏi tiếp một cuộc trò chuyện cũ: dùng lại đúng phiên của cuộc đó để LLM có ngữ cảnh các lượt trước.
        history = R.recent_messages(db, conv.session_id, HISTORY_MESSAGES)
        db.rollback()
        return scope, conv.session_id, history
    if req.context is not None:
        # Một phiên cho mỗi khu: đổi hiện vật/chủ đề trong cùng khu vẫn thấy lịch sử; khu khác là phiên khác.
        # Phạm vi hiện vật vẫn dùng đầy đủ cho truy xuất qua `scope`.
        context_key = f"zone:{scope.ids.zone_id}" if scope else "invalid-context"
        session_id = sha256(f"{session_id}|{context_key}".encode()).hexdigest()
    if account_id:
        # Gắn phiên với tài khoản: đoán được mã phiên của người khác cũng không đọc được lịch sử của họ.
        session_id = sha256(f"{session_id}|account:{account_id}".encode()).hexdigest()
    history = R.recent_messages(db, session_id, HISTORY_MESSAGES) if scope or req.context is None else []
    db.rollback()
    if req.context is None and len(history) < HISTORY_MESSAGES and st.settings.runtime_db_path is not None:
        history = R.recent_messages(archive, session_id, HISTORY_MESSAGES - len(history)) + history
        archive.rollback()
    return scope, session_id, history


def _record(db: Session, req: ChatRequest, session_id: str, scope, payload: dict,
            account_id: str | None = None) -> str | None:
    """Lưu câu hỏi và câu trả lời CHÍNH THỨC (đã kiểm nguồn) vào lịch sử hội thoại.
    Có tài khoản thì gắn lượt này vào cuộc trò chuyện của tài khoản; trả về mã cuộc trò chuyện."""
    conversation_id = None
    if account_id and (scope or req.context is None or req.conversation_id):
        ctx = req.context.model_dump(exclude_none=True) if req.context is not None else None
        zone = scope.ids.zone_id if scope else None
        conversation_id = chat_history.record_turn(db, account_id, session_id, req.message, payload, zone, ctx)
    if scope or req.context is None or conversation_id:
        # Nhãn nơi hỏi giúp model biết câu trước hỏi ở hiện vật nào; lời từ chối được đánh dấu để
        # RAG bỏ khỏi lịch sử gửi model (câu hỏi của khách vẫn giữ để hiểu chủ thể câu nối tiếp).
        R.save_message(db, session_id, "user", req.message, payload["language"],
                       {"place": scope.label[:120], "ctx": scope.ids.model_dump(exclude_none=True)} if scope else None)
        R.save_message(db, session_id, "assistant", payload["answer"], payload["language"],
                       # Câu hỏi lại không phải lời thuyết minh: bỏ khỏi lịch sử gửi model, nhưng nhớ để ghép với lời đáp.
                       {"insufficient": True, "clarify": True} if payload.get("mode") == "clarify"
                       else {"insufficient": True} if payload.get("insufficient_evidence") else None)
        db.commit()
    return conversation_id


def _server_timing(trace: dict, start: float) -> dict | None:
    if trace.get("answer_cached"):
        return None
    rerank_ms = trace.get("rerank_ms", 0)
    timing = {"retrieval": max(0, trace.get("retrieval_ms", 0) - rerank_ms), "rerank": rerank_ms,
              "llm": trace.get("generation_ms", 0), "total": (perf_counter() - start) * 1000}
    if trace.get("rewrite_ms") is not None:  # chỉ khi bước viết lại câu nối tiếp thực sự chạy
        timing["rewrite"] = trace["rewrite_ms"]
    agent = trace.get("agent") or {}
    if agent:
        timing["agent"] = agent.get("ms", 0)
        timing["agent_rounds"] = agent.get("rounds", 0)
    # Tổng token (pha viết + sửa + pha tool) để đo chi phí; chỉ số, không có nội dung.
    tokens = sum((u or {}).get("total_tokens") or 0 for u in (trace.get("llm_usage"), agent.get("usage")))
    if tokens:
        timing["tokens"] = tokens
    return timing


@router.post("/chat")
async def chat(req: ChatRequest, request: Request, response: Response, db: Session = Depends(get_runtime_session),
               archive: Session = Depends(get_session)):
    start = perf_counter()
    st = request.app.state
    account_id = _account_id(request, db)
    scope, session_id, history = _prepare(req, st, db, archive, account_id)
    app_context = app_state.snapshot(db, account_id)
    result = await st.rag.answer(req.message, req.language, history, scope, app_context=app_context)
    p = dict(result.payload)
    conversation_id = _record(db, req, session_id, scope, p, account_id)
    if conversation_id:
        p["conversation_id"] = conversation_id
    timing = _server_timing(result.trace, start)
    if timing:
        response.headers["Server-Timing"] = (
            f"retrieval;dur={timing['retrieval']:.2f}, rerank;dur={timing['rerank']:.2f}, "
            f"llm;dur={timing['llm']:.2f}, total;dur={timing['total']:.2f}"
        )
    return p


def _sse(event: str, data) -> str:
    return f"event: {event}\ndata: {json.dumps(jsonable_encoder(data), ensure_ascii=False)}\n\n"


@router.post("/chat/stream")
async def chat_stream(req: ChatRequest, request: Request, db: Session = Depends(get_runtime_session),
                      archive: Session = Depends(get_session)):
    """Như /api/chat nhưng trả SSE: `status` là dòng trạng thái của pha tool (agentic RAG);
    `delta`/`reset` là bản nháp CHƯA kiểm nguồn để hiện dần;
    `done` mang payload chính thức giống hệt /api/chat (+ server_timing); `error` cùng dạng AppError.
    Lịch sử hội thoại chỉ lưu câu trả lời trong `done`."""
    start = perf_counter()
    st = request.app.state
    account_id = _account_id(request, db)
    scope, session_id, history = _prepare(req, st, db, archive, account_id)
    app_context = app_state.snapshot(db, account_id)
    queue: asyncio.Queue = asyncio.Queue()

    async def run():
        try:
            result = await st.rag.answer(req.message, req.language, history, scope,
                                         on_draft=lambda text: queue.put_nowait(("draft", text)),
                                         on_status=lambda text: queue.put_nowait(("status", text)),
                                         app_context=app_context)
        except Exception as exc:  # chuyển cho generator để gửi sự kiện error
            queue.put_nowait(("error", exc))
        else:
            queue.put_nowait(("result", result))

    def record(payload: dict) -> None:
        # Session riêng: session từ Depends không còn an toàn khi response đã bắt đầu.
        with st.runtime_sessions() as session:
            conversation_id = _record(session, req, session_id, scope, payload, account_id)
        if conversation_id:
            payload["conversation_id"] = conversation_id

    async def stream():
        task = asyncio.create_task(run())
        sent = ""
        try:
            while True:
                kind, value = await queue.get()
                if kind == "status":
                    # Dòng trạng thái ngắn khi pha tool đang chạy (vd. "Đang tìm trong kho tư liệu…"); không phải câu trả lời.
                    yield _sse("status", {"text": value})
                    continue
                if kind == "draft":
                    if value == sent:
                        continue
                    if value.startswith(sent):
                        yield _sse("delta", {"text": value[len(sent):]})
                    else:
                        yield _sse("reset", {"text": value})
                    sent = value
                    continue
                if kind == "result":
                    try:
                        payload = dict(value.payload)
                        await run_in_threadpool(record, payload)
                        timing = _server_timing(value.trace, start)
                        if timing:
                            payload["server_timing"] = timing
                    except Exception:
                        log.exception("Không lưu được lịch sử hội thoại")
                        yield _sse("error", {"error": {"code": "internal_error", "message": "Lỗi máy chủ."}})
                    else:
                        yield _sse("done", payload)
                    return
                if isinstance(value, AppError):
                    yield _sse("error", {"error": {"code": value.code, "message": value.message}})
                else:
                    log.error("Lỗi khi trả lời stream", exc_info=value)
                    yield _sse("error", {"error": {"code": "internal_error", "message": "Lỗi máy chủ."}})
                return
        finally:
            if not task.done():
                task.cancel()  # khách ngắt kết nối: dừng gọi model

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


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
