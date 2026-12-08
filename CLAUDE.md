# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Museum guide (cloud LLM, local retrieval and Piper TTS) for the Hiền Lương – Bến Hải (Vĩ tuyến 17) relic site: map of five zones, narration with TTS, RAG chatbot (vi/en/zh) with cited sources, plus visitor accounts, demo ticketing with single-use QR, and an admin panel. User-facing text, docs and reports are in Vietnamese.

## Which code is live

- **Live app:** `frontend/` (React 18 + Vite + TypeScript) and `museum-guide/backend/` (FastAPI + SQLAlchemy + SQLite).
- **Legacy, not used by the UI:** top-level `backend/` and `museum-guide/frontend/`. Do not edit them for features.
- Vite proxies `/mg/*` → FastAPI (default `http://127.0.0.1:8077`, override with `MG_API`), stripping the `/mg` prefix. Frontend code builds URLs via `mgUrl()` / `MG` in `frontend/src/mg.ts`.

Current `.env` selects Groq `openai/gpt-oss-120b` (Free), with `GROQ_API_KEY` stored only in ignored `museum-guide/backend/.env`. Ollama is optional. E5 retrieval and Piper remain local. See `GROQ_RUNTIME_REPORT.txt` for actual quality checks and free quota limits.

Current workspace: `/login` and `/register` are authentication routes; `/tickets` is the signed-in client dashboard; `/profile` manages personal information; `/admin` is the separate admin workspace. Museum `/` requires an active timed pass, not merely a paid ticket. Each paid unit grants one 300-second pass; activation begins at `/account/visit/start`, not payment. Mongo `visit_wallets` atomically decrements one credit and sets one active visit per account. Heartbeats may renew only after expiry, with auto_renew enabled and another eligible pass; otherwise redirect to tickets. SSE `/account/events` synchronizes owner and admin views. QR payment is demo-only and distinct from gate QR. See `WORKSPACE_FIVE_MINUTE_REPORT.txt`; older ticket-flow reports are historical. SQL operations remain only for regression compatibility; live configuration uses MongoDB.

Museum entry now creates an account-owned Mongo `journeys` document with empty visited zones; never use browser-global `tm-visited`. App progress is scoped to that entry. Page reload/new entry resets progress, billing rollover does not. `MuseumIntro.tsx` presents the personalized greeting and local 24-second MP4 with Piper narration/captions in vi/en/zh; intro time does not pause the server pass. `curated-galleries.css` restyles the four non-hall areas using existing assets. See `MUSEUM_INTRO_AND_JOURNEYS_REPORT.txt` and `build_welcome_video.py`.

GitHub downloads now include a sanitized knowledge snapshot at `museum-guide/data/published/museum-guide.db` (991 total chunks, 847 retrieval-eligible; updated 06/12/2026) and the formerly ignored 66th photo at `data/images/published/`. `.env.example` selects that snapshot. `setup-online` creates .env if missing, installs dependencies, reuses bundled models and builds Chroma without requiring MongoDB; stop backend first. Bash 3 cleanup must handle empty PIDS arrays under nounset. `compose.mongodb.yml` supplies local MongoDB on 127.0.0.1:27018 with a persistent Docker volume; users must set MONGODB_URI to that port. MongoDB server and private operational data are not embedded in Git/ZIP. See README beginner guide and GITHUB_BEGINNER_INSTALL_REPORT.txt.

## Commands

Python venv lives at the repo root: `.venv/bin/python`.

```bash
./run.sh check                 # verify provider configuration, voices, index
./run.sh run-online            # Groq cloud; Vite :5173 + FastAPI :8077 (MG_PORT / WEB_PORT to change)
./run.sh run-tests             # backend pytest + frontend vitest
./run.sh build-index           # rebuild Chroma from SQLite (backend must be stopped)
./run.sh precompute-audio      # backend must be running

# Backend (run from museum-guide/backend)
../../.venv/bin/python -m pytest -q
../../.venv/bin/python -m pytest tests/test_visitor_operations.py -q
../../.venv/bin/python -m pytest tests/test_api.py -k "chat" -q
../../.venv/bin/python -m app.account_admin admin@example.invalid   # create Admin (prompts for password)

# Frontend (run from frontend)
npx vitest run
npx vitest run src/__tests__/portal.test.tsx
npm run build                  # tsc --noEmit && vite build (also the typecheck)
```

There is no separate linter configured; `npm run build` is the TypeScript check.

## Backend architecture (`museum-guide/backend/app`)

- `main.py` `create_app(settings, llm=, tts=)` is the factory. The lifespan loads all eligible chunks/images from the **archive SQLite** once, then builds services on `app.state`: `index` (retrieval), `image_index`, `llm`, `tts`, `narration`, `visits` (`ContextManager` from `knowledge_base/zones.json`), `rag`, and `runtime_sessions`. Startup fails if the archive has no chunks.
- **Two SQLite databases:**
  - Archive (`DATABASE_URL`): sources, chunks, images, verification status. Read-mostly; changed only via the import CLI (`app/knowledge_import.py`, see `KNOWLEDGE_IMPORT_GUIDE.md`). Accessed via `get_session` / `session_scope`.
  - Runtime (`RUNTIME_DB_PATH`, default `museum-guide/data/runtime/state.db`): chat history, narration cache index, accounts, sessions, tickets, editorial entries. Accessed via `get_runtime_session`. Tables are created with `create_all`; `database.add_missing_columns` adds new **nullable** columns to existing files (no Alembic). New runtime columns must be nullable or they won't migrate.
  - Chroma (`VECTOR_DB_PATH`) holds E5 embeddings and is rebuilt from the archive SQLite.
- **RAG pipeline:** `visit_context.py` (validates zone/topic/item IDs and scopes chunk IDs) → `retrieval_service.py` (BM25 + char TF-IDF, optional dense E5/Chroma fused by RRF; `RAG_RETRIEVAL_MODE` sparse/dense/hybrid, falls back to lexical) → optional BGE rerank → `context_builder.py` → `llm_service.py` (Groq or Ollama, JSON output) → `rag_service.py` validates source/image labels, years and insufficient-evidence before answering. `answer_profiles.py` and `glossary.py` hold per-question-type rules.
- **TTS:** `tts_service.py` (Piper default; Kokoro / ElevenLabs optional) + `narration_service.py` cache.
- **Accounts/tickets/editorial** (`api/accounts.py`, `api/tickets.py`, `api/editorial.py`, models in `database/visitor_models.py`):
  - Opaque session cookie `museum_session` (HttpOnly, SameSite=strict); DB stores only its sha256. Deps: `active_account`, `admin_account`.
  - Every mutating request needs header `X-Museum-Action: 1` (`check_write`, CSRF guard). The frontend `portal()` helper in `visitPortalApi.ts` adds it.
  - Ticket states `pending → paid → used` (or `cancelled`). QR encodes only `museum-ticket:<random token>`; admission is an atomic conditional `UPDATE … WHERE status='paid'` and only on the booked date (Asia/Ho_Chi_Minh). Prices/types are in `TICKET_TYPES`.
  - Admin order ledger: `GET /api/tickets/orders` filters by `q` (ID/email), `visit_date`, `status`, with pagination. Only admins see buyer email; QR tokens are never listed. Client/admin lists refresh every 15 seconds while visible. See `TICKET_DEMO_FLOW_REPORT.txt` and `scripts/check_ticket_flow.py` for live proxy QA.
  - Published editorial `history`/`exhibit` entries must reference a `reviewed_verified` chunk within that zone's scope; the public endpoint returns the archive excerpt, not admin-typed text.
- Errors: `AppError` and validation errors return `{"error": {"code", "message"}}`; `HTTPException` returns `{"detail"}`. The frontend handles both.

## Frontend architecture (`frontend/src`)

- `App.tsx` is the map shell; `Zones.tsx` / `Museum.tsx` render zones and the exhibition hall (4 topics, items); `ChatDock.tsx` sends `context: {zone_id, topic_id, item_id}` to `/api/chat`; `Narration.tsx` + `audio.ts` handle playback; `i18n.tsx` provides `useLang()` and `ZONE_TEXT` (vi/en/zh).
- `VisitPortal.tsx` (visitor tickets) and `AdminPanel.tsx` (QR check, gate dashboard, editorial CRUD) use `visitPortalApi.ts`.
- Tests in `src/__tests__/` mock `fetch`; no backend is needed.

## Tests

- `tests/conftest.py` copies `museum-guide/data/museum.db` per session and sets `runtime_db_path=None` (runtime tables go in the copy). LLM/TTS calls go through `httpx.MockTransport`, so no Ollama is needed. Tests marked `integration` call real services and are skipped by default.
- Ticket/account tests (`test_visitor_operations.py`) build an app via `app_for()` with an isolated archive copy and `tmp_path/run.db`.
- RAG quality evals are scripts, not pytest: `museum-guide/scripts/eval_five_zones.py`, `run_retrieval_eval.py`, `run_llm_eval.py`. They need real Ollama/Chroma; write outputs to a temp dir so the stored acceptance records stay unchanged.

## Data and conventions

- Zone IDs: `bridge`, `flag`, `museum`, `monument`, `union`. The ferry landing is `museum/topic-3` with `area_id=ben_do`.
- Configure via `museum-guide/backend/.env` (template `.env.example`). Models, Chroma, audio cache, `.env` and runtime DB are gitignored. `HANDOFF.md` describes the current knowledge-base location under `museum-guide/data/imports/project-completion/knowledge/`.
- Chat answers must stay grounded: cite sources and refuse when evidence is missing. Don't weaken the evidence checks in `rag_service.py` to make an answer pass.
- Guide chat defaults to `RAG_GUIDE_MODE=true`: the LLM authors the answer and RAG supplies evidence. Do not replace model prose with stitched quotations or a fixed FAQ to hide generation errors. Preserve historical context, each actor's actions and date-event relationships. See `LLM_FIRST_GUIDE_REPORT.txt`; old extraction routes are legacy-only.
- The user commits, pulls and pushes themselves. Don't run these unless asked.

## Handoff package

- `README_BAN_GIAO.md` (Vietnamese) lists where every book, document, image and source link lives, the current RAG backlog (section 5.3) and what the account/ticket/admin flow already implements (section 6). Read it before starting RAG or ticketing work.
- `tai_lieu_bo_sung/` holds requirement prompts, design scripts (draw.io UML/DB), UI mock-ups and the source-link catalog. It is reference material, not code.

## Sub agent

- Việc giao diện trong `frontend/` → `frontend-react`.
- API, tài khoản, MongoDB, vé, thanh toán demo, QR, TTS → `backend-api`.
- Truy hồi, prompt, LLM, kiểm chứng câu trả lời, nhập/duyệt kho, eval chất lượng → `rag-chatbot`.
- Tìm, đọc, đối chiếu tư liệu lịch sử (không sửa code) → `tai-lieu-kiem-chung`.
- Việc chạm hai mảng (ví dụ thêm trường API mới hiển thị trên UI): `backend-api` làm trước, trả về hợp đồng API (đường dẫn, request, response, mã lỗi); sau đó `frontend-react` làm theo hợp đồng đó.
- Kết quả `tai-lieu-kiem-chung` chỉ là đề xuất; nhập kho do `rag-chatbot` làm sau khi tôi duyệt.
