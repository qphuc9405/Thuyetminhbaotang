"""FastAPI app factory. Chạy: uvicorn app.main:app --reload --port 8000 (từ thư mục backend/)."""
from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from pymongo.errors import PyMongoError

from .api import accounts, chat, documents, editorial, feedback, health, images, narration, place_qr, story, tickets, timeline, topics
from .config import Settings, get_settings
from .core.exceptions import AppError
from .core.logging import setup_logging
from .database import repository as R
from .database.database import get_engine, runtime_sessions, session_scope
from .services.llm_service import LLMService
from .services.narration_service import NarrationService
from .services.rag_service import RagService
from .services.retrieval_service import ImageIndex, create_retrieval
from .services.tts_service import TTSService
from .services.visit_context import ContextManager

log = logging.getLogger(__name__)


def create_app(settings: Settings | None = None, *, llm: LLMService | None = None, tts: TTSService | None = None) -> FastAPI:
    setup_logging()
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        source_engine = get_engine(settings.database_url)
        with session_scope() as db:
            chunks, imgs, links = R.load_chunks(db), R.load_images(db), R.chunk_image_links(db)
            event_links = R.event_chunk_links(db)
            events = R.load_events(db)
        if not chunks:
            raise RuntimeError("SQLite chưa có tư liệu đủ điều kiện truy xuất. Xem KNOWLEDGE_IMPORT_GUIDE.md.")
        app.state.settings = settings
        app.state.account_limits = accounts.AccountLimits()
        app.state.runtime_sessions = runtime_sessions(settings.runtime_db_path, source_engine)
        app.state.mongo = None
        if settings.operations_backend == 'mongo':
            from .database.mongo_operations import MongoOperations
            app.state.mongo = MongoOperations(settings)
        app.state.index = create_retrieval(settings, chunks)
        app.state.image_index = ImageIndex(imgs)
        app.state.llm = llm or LLMService(settings)
        app.state.tts = tts or TTSService(settings)
        app.state.narration = NarrationService(settings, app.state.tts)
        app.state.visits = ContextManager(Path(settings.images_root) / "knowledge_base/zones.json", chunks, links, event_links)
        app.state.rag = RagService(settings, app.state.index, app.state.image_index, app.state.llm, {i["image_id"]: i for i in imgs}, links,
                                   visits=app.state.visits, events=events, event_links=event_links)
        log.info("Sẵn sàng: %d chunk, %d ảnh, retrieval=%s", len(chunks), len(imgs), app.state.index.backend)
        warm = None
        if settings.chat_prewarm and settings.chat_cache_ttl_s:
            from .services.prewarm import prewarm
            warm = asyncio.create_task(prewarm(app, Path(settings.images_root) / "knowledge_base/prewarm_questions.json"))
        app.state.prewarm_task = warm
        try:
            yield
        finally:
            if warm is not None and not warm.done():
                warm.cancel()
            if app.state.mongo is not None:
                app.state.mongo.client.close()
            app.state.runtime_sessions.kw["bind"].dispose()
            if settings.runtime_db_path is not None:
                source_engine.dispose()

    app = FastAPI(title="Multimodal AI Museum Guide", version="1.0.0", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()], allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

    @app.middleware("http")
    async def limit_body(request: Request, call_next):
        public = ('/api/health', '/api/account/', '/api/tickets', '/api/admin/')
        if settings.require_ticket_access and request.url.path.startswith('/api/') and not request.url.path.startswith(public):
            def allowed():
                with app.state.runtime_sessions() as db:
                    return accounts.access_state(request, db)
            try:
                state = await run_in_threadpool(allowed)
            except PyMongoError:
                return JSONResponse({'error': {'code': 'database_unavailable', 'message':
                    'Không kết nối được MongoDB. Vui lòng thử lại sau.'}}, status_code=503)
            if not state['allowed']:
                code = 401 if state['account'] is None else 403
                return JSONResponse({'error': {'code': state['reason'], 'message':
                    'Vui lòng đăng nhập và mua vé hợp lệ cho hôm nay tại trang mua vé.'}}, status_code=code)
        cl = request.headers.get("content-length")
        limit = settings.max_narration_request_bytes if request.url.path == "/api/narration/generate" else settings.max_request_bytes
        if request.url.path == "/api/tickets/scan":
            limit = tickets.UPLOAD_LIMIT + 4096
        if cl and cl.isdigit() and int(cl) > limit:
            return JSONResponse({"error": {"code": "request_too_large", "message": "Yêu cầu quá lớn."}}, status_code=413)
        return await call_next(request)

    @app.exception_handler(AppError)
    async def app_error(_: Request, e: AppError):
        return JSONResponse({"error": {"code": e.code, "message": e.message}}, status_code=e.status_code)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, e: RequestValidationError):
        errs = [{"loc": [str(x) for x in er["loc"]], "msg": er["msg"]} for er in e.errors()]
        message = 'Dữ liệu không hợp lệ.'
        if _.url.path in ('/api/account/register', '/api/account/login'):
            if any('password' in er['loc'] for er in errs):
                message = 'Mật khẩu cần từ 10 đến 128 ký tự.'
            elif any('email' in er['loc'] for er in errs):
                message = 'Email không hợp lệ. Vui lòng kiểm tra lại.'
        return JSONResponse({"error": {"code": "validation_error", "message": message, "details": errs}}, status_code=422)

    @app.exception_handler(PyMongoError)
    async def mongo_error(_: Request, e: PyMongoError):
        return JSONResponse({'error': {'code': 'database_unavailable', 'message': 'Không kết nối được MongoDB. Vui lòng thử lại sau.'}}, status_code=503)

    for r in (health.router, chat.router, images.router, topics.router, timeline.router, documents.router, narration.router, story.router,
              accounts.router, editorial.router, place_qr.router, feedback.router):
        app.include_router(r)
    if settings.operations_backend == 'mongo':
        from .api.mongo_tickets import router as ticket_router
        from .api.visitor_workspace import router as workspace_router
        from .api.admin_operations import router as admin_operations_router
        app.include_router(workspace_router)
        app.include_router(admin_operations_router)
        app.include_router(ticket_router)
    else:
        app.include_router(tickets.router)

    # Production: phục vụ frontend đã build (frontend/dist) cùng origin -> không cần CORS/proxy. Dev dùng `npm run dev`.
    dist = Path(settings.images_root) / "frontend/dist"
    if dist.is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        async def spa(path: str):
            if path.startswith("api/"):
                return JSONResponse({"error": {"code": "not_found", "message": "Không tìm thấy."}}, status_code=404)
            f = (dist / path).resolve()
            if path and dist.resolve() in f.parents and f.is_file():
                return FileResponse(f)
            return FileResponse(dist / "index.html")
    return app


app = create_app()
