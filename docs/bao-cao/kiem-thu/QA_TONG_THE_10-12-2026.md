# Báo cáo kiểm thử tổng thể – 10/12/2026

Người thực hiện: sub agent `kiem-thu-tong-the` (chỉ đọc và chạy kiểm thử, không sửa code, không commit).
Phạm vi: cây làm việc hiện tại trên nhánh `main` (có nhiều thay đổi chưa commit, xem `git status`), gồm `frontend/`, `museum-guide/backend/`, Docker, tài liệu gốc.

## 1. Tóm tắt

- Phần mềm ở trạng thái tốt: **backend 300 pass / 12 skip / 0 fail** (76,5 giây), **vitest 99/99 pass** (9 file), **`npm run build` đạt** (không lỗi TypeScript), `./run.sh check` đạt, `docker compose config -q` hợp lệ.
- 12 test bị skip mặc định là **toàn bộ test MongoDB**, tức đúng luồng tài khoản/vé/lượt 300 giây/journeys đang chạy thật. Khi chạy riêng với `RUN_MONGO_TESTS=1` trên MongoDB 127.0.0.1:27018 (DB tạm, tự xoá): **12/12 pass**. `./run.sh run-tests` không chạy các test này.
- Ba vấn đề quan trọng nhất:
  1. Bản Docker: nginx nối thêm `X-Forwarded-For` còn uvicorn tin mọi proxy (`--forwarded-allow-ips=*`), nên client tự đặt IP giả và vượt giới hạn đăng nhập 20 lần/5 phút; trần chung 200 lần/5 phút còn cho phép một người chặn đăng nhập của mọi người.
  2. Luồng nghiệp vụ live (Mongo) không có trong bộ test mặc định. Test RAG chạy trên kho cũ `data/museum.db` (683 chunk), không phải kho live `published/museum-guide.db` (1007 chunk), và mặc định `rag_guide_mode=False`, ngược với cấu hình chạy thật.
  3. `/api/chat`, `/api/chat/stream`, `/api/narration/generate` không giới hạn tần suất theo tài khoản. Một người có lượt hợp lệ có thể tiêu hết quota Groq Free và làm đầy đĩa cache audio (văn bản tuỳ ý tới 8000 ký tự, không xoá cache cũ).

## 2. Kết quả kiểm thử

| Lệnh | Kết quả | Ghi chú |
|---|---|---|
| `./run.sh check` | Đạt (exit 0) | `ollama: không dùng (Groq API)`, TTS vi/en/zh = true, `embedding_files`/`chroma_file` = true, `reranker_file: false` (đúng vì `RAG_RERANK_ENABLED=false`), Groq key đã cấu hình. Không gọi Groq. |
| `cd museum-guide/backend && ../../.venv/bin/python -m pytest -q` | **300 passed, 12 skipped, 1 warning**, 76,48 giây | Warning: `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2`. 12 skip đều là `Requires real local MongoDB` (`test_mongo_operations.py` 4, `test_timed_visits.py` 5, `test_journeys.py` 3). |
| `RUN_MONGO_TESTS=1 MONGODB_URI=mongodb://127.0.0.1:27018 pytest -q tests/test_mongo_operations.py tests/test_timed_visits.py tests/test_journeys.py` | **12 passed**, 9,69 giây | Fixture dùng DB `museum_guide_test_<uuid>` và drop sau khi chạy. Đã kiểm tra lại: không còn DB `museum_guide_test_*` nào sót. Không đụng DB vận hành `museum_guide_operations`. |
| `cd frontend && npx vitest run` | **9 file, 99 test pass**, 6,45 giây | `app.test.tsx` 57 test, `entry.test.tsx` 16, `mg.test.ts` 8, `intro.test.tsx` 5, `portal.test.tsx` 4, các file còn lại 1–3 test. |
| `cd frontend && npm run build` | Đạt, 1,81 giây | `tsc --noEmit` sạch. Cảnh báo Vite: `dist/assets/index-*.js 508.40 kB (gzip 170.21 kB)`, vượt ngưỡng 500 kB; CSS 153,84 kB. Lệnh build ghi lại `frontend/dist/` (thư mục đã gitignore). |
| `docker compose config -q` | Hợp lệ | Không build hay chạy container (tốn thời gian tải model khoảng 650 MB; không cần cho rà soát tĩnh). |
| Test `integration` gọi Groq thật, eval RAG | Bỏ qua | Đúng nguyên tắc: không tiêu quota Groq khi chưa được yêu cầu. |

## 3. Phát hiện

### P1. Giới hạn đăng nhập bị vượt qua bằng `X-Forwarded-For` giả trong bản Docker
- **Mức:** Cao · **Mảng:** bảo mật / triển khai
- **Bằng chứng:**
  - `docker/nginx.conf:12` dùng `proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;`, tức nối IP thật vào sau giá trị client gửi.
  - `Dockerfile:70` chạy uvicorn với `--proxy-headers --forwarded-allow-ips=*`.
  - Uvicorn 0.55 (`.venv/.../uvicorn/middleware/proxy_headers.py:176-177`): khi `always_trust` thì `return _parse_host_port(x_forwarded_for_hosts[0])`, tức lấy IP **đầu tiên**, là IP do client tự đặt.
  - `museum-guide/backend/app/api/accounts.py:53`: `if len(self._recent) >= 200 or sum(ip == address ...) >= 20`.
- **Tác động:** dò mật khẩu không bị giới hạn theo IP. Ngược lại, kẻ tấn công gửi 200 request trong 5 phút là chặn đăng nhập, đăng ký và thiết lập admin của **mọi** người, vì trần 200 tính chung.
- **Đề xuất:** trong nginx đặt `proxy_set_header X-Forwarded-For $remote_addr;`, hoặc `X-Real-IP` kèm đổi `--forwarded-allow-ips` thành dải mạng Docker. Cân nhắc bỏ trần chung 200, hoặc khoá theo email/tài khoản thay vì toàn cục. Thêm test giả lập header XFF.
- **Sub agent:** `backend-api` · **Công:** S

### P2. Luồng nghiệp vụ MongoDB (live) không nằm trong bộ test mặc định
- **Mức:** Cao · **Mảng:** backend / test
- **Bằng chứng:** `tests/test_mongo_operations.py:14` có `pytestmark = pytest.mark.skipif(os.getenv('RUN_MONGO_TESTS') != '1', ...)`, `test_timed_visits.py` và `test_journeys.py` cũng vậy. 12/12 test bị skip trong lần chạy mặc định. `run.sh run-tests` không bật biến này. `.env.example` live: `OPERATIONS_BACKEND=mongo`, `REQUIRE_TICKET_ACCESS=true`.
- **Tác động:** số liệu "300 pass" không bao phủ tài khoản Mongo, ví lượt 300 giây, heartbeat/auto-renew, journeys hay admin setup. Hồi quy ở các phần này chỉ lộ ra khi demo.
- **Đề xuất:** trong `run.sh run-tests`, nếu ping được `MONGODB_URI` thì tự đặt `RUN_MONGO_TESTS=1`; nếu không thì in cảnh báo rõ "bỏ qua 12 test Mongo". Có CI thì thêm service `mongo:8.0`. Hiện đã xác nhận 12/12 pass với 27018.
- **Sub agent:** `backend-api` · **Công:** S

### P3. Không giới hạn tần suất cho chat và TTS; cache audio không có giới hạn
- **Mức:** Trung bình · **Mảng:** bảo mật / độ tin cậy
- **Bằng chứng:** `app/api/chat.py:74` (`/chat`) và `:96` (`/chat/stream`), `app/api/narration.py:14` (`/generate`) không có limiter nào; chỉ có cổng vé ở `main.py:82-95`. `app/schemas/__init__.py:33`: `text` tối đa 8000 ký tự, nhận văn bản tuỳ ý. `services/narration_service.py:78-93` ghi file theo hash văn bản, không có cơ chế dọn cache. `llm_max_concurrency=2` (`config.py`) chỉ giới hạn song song, không giới hạn tổng số.
- **Tác động:** một tài khoản có lượt có thể tiêu hết quota Groq Free của cả hệ thống (xem `GROQ_RUNTIME_REPORT.txt`) và làm phình `audio_cache`.
- **Đề xuất:** limiter theo `account.id` (ví dụ 20 câu/phút, 200 câu/ngày) cho chat. `narration/generate` chỉ cho đọc văn bản thuộc kho/câu trả lời đã sinh (hoặc giới hạn số lần/phút), kèm dọn cache theo dung lượng/LRU.
- **Sub agent:** `backend-api` (limiter, cache TTS); `rag-chatbot` thống nhất thông điệp 429 ở chat · **Công:** M

### P4. Giới hạn đăng nhập dùng chung một "IP" khi chạy `run-online`
- **Mức:** Trung bình · **Mảng:** backend / triển khai
- **Bằng chứng:** `frontend/vite.config.ts:9` proxy `/mg` không bật `xfwd`, nên mọi request đến FastAPI đều từ 127.0.0.1. `accounts.py:145,152,171` gọi `account_limits.check(request.client.host ...)`.
- **Tác động:** khi demo trên mạng LAN, cả lớp chỉ có tổng cộng 20 lần đăng nhập/đăng ký mỗi 5 phút, người sau nhận 429 "Quá nhiều lượt thử".
- **Đề xuất:** thêm `xfwd: true` vào proxy Vite (uvicorn mặc định tin `127.0.0.1`), đồng thời sửa P1 để hai đường chạy nhất quán.
- **Sub agent:** `frontend-react` (vite.config) phối hợp `backend-api` · **Công:** S

### P5. Test RAG chạy trên kho cũ và tắt guide mode
- **Mức:** Trung bình · **Mảng:** RAG / test
- **Bằng chứng:** `tests/conftest.py:22` có `DB = ROOT / "data/museum.db"`, kho này có 683 chunk và còn 58 dòng `chat_messages`. Kho live `data/published/museum-guide.db` có 1007 chunk (`.env.example`: `DATABASE_URL=sqlite:///../data/published/museum-guide.db`). `conftest.py:72` đặt `rag_guide_mode=False`; chỉ 3 file test bật guide mode (`test_agent_rag.py`, `test_prompts.py`, `test_speed_429.py`).
- **Tác động:** thay đổi ở kho đang phục vụ (WEB021/022, Q200-008/025…) và đường trả lời mặc định `RAG_GUIDE_MODE=true` không được bộ pytest bảo vệ.
- **Đề xuất:** thêm một nhóm smoke test dùng bản sao `published/museum-guide.db` với `rag_guide_mode=True` (LLM qua `MockTransport`), kiểm tra nhãn nguồn, từ chối khi thiếu bằng chứng và kiểm tiền tệ mới (`money_facts`).
- **Sub agent:** `rag-chatbot` · **Công:** M

### P6. Bộ eval Q200-144 chấp nhận đáp án sai "3万亿"; RAG-028/047 chưa đo lại
- **Mức:** Trung bình · **Mảng:** RAG
- **Bằng chứng:** `museum-guide/tests/evaluation/rag_q200_dataset.json:5936-5941`: `answer_keywords` là `[["30亿", "3 tỷ", "3万亿"]]`. "3万亿" bằng 3 nghìn tỷ, chính lỗi mà `vnd_translation_note` trong `rag_service.py` (diff chưa commit) đang chặn. `docs/lo-trinh-nhat-ky/CHATBOT_WORKLOG.md:586` ghi "đo lại RAG-028/047 vì ACTOR_PROMPT đổi"; `:754` ghi còn mở "tên người kể trong câu zh (RAG-028)".
- **Tác động:** eval có thể báo pass cho câu trả lời sai bậc tiền. Trạng thái RAG-028/047 chưa xác nhận.
- **Đề xuất:** bỏ "3万亿" khỏi `answer_keywords`, có thể thêm vào danh sách cấm. Chạy lại `run_llm_eval.py` cho Q200-144, RAG-028, RAG-047 (tốn quota Groq, cần người dùng đồng ý) và ghi kết quả vào thư mục tạm.
- **Sub agent:** `rag-chatbot` · **Công:** S

### P7. Tài liệu bàn giao mâu thuẫn và lỗi thời
- **Mức:** Trung bình · **Mảng:** tài liệu
- **Bằng chứng:**
  - `CLAUDE.md:86` nói `README_BAN_GIAO.md` có "RAG backlog (section 5.3)" và "section 6", nhưng `README_BAN_GIAO.md` chỉ còn 37 dòng, 3 tiêu đề, không có mục 5.3/6.
  - `README_BAN_GIAO.md:37` ghi "224 test backend, 79 test frontend" (01/12); hiện là 312 test backend (300 pass + 12 Mongo) và 99 test frontend.
  - `README_BAN_GIAO.md:10` hướng dẫn `cp BUNDLE_ENV.example ...`, nhưng file này bị `.gitignore:17` loại khỏi Git; người tải từ GitHub sẽ gặp lỗi (README.md:84/87 đã giải thích đúng, README_BAN_GIAO thì chưa).
  - `README_BAN_GIAO.md:3` ghi "Cập nhật ngày 01/12/2026".
- **Đề xuất:** sửa `CLAUDE.md:86` trỏ backlog RAG sang `docs/lo-trinh-nhat-ky/LO_TRINH_CAI_THIEN_RAG.md` (hoặc khôi phục mục 5.3/6). Cập nhật số test và ngày. Tách rõ hai lối vào: ZIP (`BUNDLE_ENV.example`) và GitHub (`.env.example`).
- **Sub agent:** phiên chính (tài liệu, không cần sub agent code); số liệu RAG do `rag-chatbot` xác nhận · **Công:** S

### P8. Trang tài khoản/vé chỉ có tiếng Việt trong khi bảo tàng hỗ trợ vi/en/zh
- **Mức:** Trung bình · **Mảng:** frontend / UX-i18n
- **Bằng chứng:** không dùng `useLang` nhưng chứa nhiều chuỗi tiếng Việt cứng: `AuthView.tsx` (47 dòng), `ClientDashboard.tsx` (23), `ProfilePanel.tsx` (5), `MuseumAccount.tsx` (5), `VisitMeter.tsx` (2), `PaymentPage.tsx` (2). Ngược lại, `i18n.tsx` đầy đủ cả ba ngôn ngữ cho phần bảo tàng (không có khoá nào thiếu en/zh).
- **Tác động:** khách nói tiếng Anh/Trung phải qua trang đăng nhập và mua vé tiếng Việt mới vào được bảo tàng.
- **Đề xuất:** đưa chuỗi của AuthView/ClientDashboard/Payment/Profile/VisitMeter vào `i18n.tsx` và thêm bộ chọn ngôn ngữ ở trang đăng nhập. Trang admin có thể giữ tiếng Việt.
- **Sub agent:** `frontend-react` · **Công:** M

### P9. Kho archive trong Git còn dữ liệu vận hành; thư mục agent bị gỡ khỏi Git
- **Mức:** Thấp · **Mảng:** tài liệu / repo
- **Bằng chứng:**
  - `museum-guide/data/museum.db` (được Git theo dõi, cả bản `HEAD`) còn 58 dòng `chat_messages` và 3 `narrations`, ví dụ "Dịch vụ mô hình AI hiện không khả dụng…". Bản published đã làm sạch (0/0).
  - `.gitignore:22` thêm `.claude/` và `git status` cho thấy `D .claude/agents/{backend-api,frontend-react,rag-chatbot,tai-lieu-kiem-chung}.md` đã staged xoá, trong khi mục "Sub agent" của `CLAUDE.md` vẫn giao việc cho các agent này. Người nhận bàn giao từ GitHub sẽ không có định nghĩa agent.
- **Đề xuất:** xoá `chat_messages`/`narrations` trong `museum.db` (kiểm tra lại test vì conftest dùng file này). Quyết định rõ: hoặc giữ `.claude/agents/` trong Git (chỉ ignore `settings.local.json`), hoặc ghi chú trong `CLAUDE.md` rằng agent là cấu hình cục bộ.
- **Sub agent:** `rag-chatbot` (DB archive); phiên chính (`.gitignore`, `CLAUDE.md`) · **Công:** S

### P10. Bundle JS vượt 500 kB, chưa tách mã theo route
- **Mức:** Thấp · **Mảng:** frontend
- **Bằng chứng:** build ra `index-*.js 508.40 kB`; không có `lazy(` hay `chunkSizeWarningLimit` trong `frontend/src` và `vite.config.ts`.
- **Tác động:** khách trên mạng di động tải cả mã admin, camera QR và thanh toán ngay từ trang đầu.
- **Đề xuất:** dùng `React.lazy` cho `AdminWorkspace`/`AdminPanel`/`AdminTicketOrders`, `QrCamera`, `PaymentPage`, `MuseumIntro`; xem thêm `manualChunks` cho thư viện QR.
- **Sub agent:** `frontend-react` · **Công:** S

### Phát hiện phụ (Thấp)
- **Thiếu test:**
  - SSE `/api/account/events` (`visitor_workspace.py:113-138`) không có test nào; vòng lặp gửi keepalive mỗi 0,5 giây cho mỗi kết nối, nên cân nhắc 10–15 giây.
  - Frontend chưa có test cho `PaymentPage`, `ProfilePanel`, `AdminSetup`, `Guide`, `Lightbox`.
  - `/api/qr/place` và `/api/admin/feedback` chỉ được test gián tiếp.
- **Giới hạn kích thước body:** `main.py:96-101` chỉ dựa trên header `Content-Length`, request chunked không bị chặn. Pydantic vẫn giới hạn độ dài trường nên tác động thấp. (`backend-api`)
- **`/api/health` công khai:** lộ tên DB Mongo, provider/model/host LLM (`health.py:16-31`). Nên rút gọn khi bật `REQUIRE_TICKET_ACCESS`. (`backend-api`)
- **Code lớn hoặc legacy:**
  - `services/rag_service.py` dài 1734 dòng, khó review. Nên tách phần kiểm chứng (`validate_llm_output`/`validate_guide_output`, money/year facts) ra module riêng. (`rag-chatbot`, M)
  - Nhánh SQL trong `accounts.access_state` (`accounts.py:221-227`) vẫn theo luật cũ "vé đã trả tiền hôm nay", khác luật lượt 300 giây. Được giữ vì hồi quy, nên ghi chú rõ là legacy.
- **TypeScript:** `App.tsx:397,402` dùng `event: any` cho SpeechRecognition. Có thể khai báo type tối thiểu. (`frontend-react`)
- **Phụ thuộc:** `StarletteDeprecationWarning` về `httpx` trong TestClient. Theo dõi khi nâng FastAPI/Starlette. (`backend-api`)
- **Repo:**
  - `.git` 291 MB.
  - Tài liệu bị trùng: `data/raw/Archive_2.zip`, `Archive_4.zip` được theo dõi song song với bản đã giải nén `archive2/`, `archive4/`. PDF `DoiBoGioiTuyen19541967_HoangChiHieu.pdf` nằm cả trong `data/raw/` lẫn `research_sources/shared/originals/` (25 MB).
- **Cấu hình:**
  - `LLM_TIMEOUT_S=120` cùng `LLM_MAX_RETRIES=2` (`.env.example`) nghĩa là một câu có thể chờ tới vài phút trước khi báo lỗi.
  - Mặc định trong `config.py` (`llm_provider="ollama"`, `operations_backend="sqlite"`, `database_url=data/museum.db`) khác `.env.example` (groq/mongo/published), dễ nhầm khi chạy thiếu `.env`.
- **Accessibility/responsive:** không tìm thấy `<img>` thiếu `alt`. Chưa đo tương phản màu hay kiểm tra trên thiết bị thật (ngoài phạm vi lần này).

## 4. Lộ trình đề xuất

**Sửa ngay**
1. P1: sửa XFF trong nginx/uvicorn, bỏ hoặc đổi trần đăng nhập toàn cục (`backend-api`, S).
2. P2: `run-tests` tự chạy 12 test Mongo khi có MongoDB (`backend-api`, S).
3. P6: bỏ "3万亿" khỏi dataset Q200-144 (`rag-chatbot`, S).
4. P7: sửa `CLAUDE.md:86` và cập nhật `README_BAN_GIAO.md` (phiên chính, S).

**Nên làm trước bàn giao**
5. P3: limiter theo tài khoản cho chat/TTS, dọn cache audio (`backend-api`, M).
6. P4: `xfwd` cho proxy Vite (`frontend-react` + `backend-api`, S).
7. P5: smoke test trên kho published với guide mode (`rag-chatbot`, M).
8. P9: làm sạch `chat_messages` trong `museum.db`, chốt chính sách `.claude/agents` (S).
9. Đo lại RAG-028/047/Q200-144 bằng Groq khi người dùng đồng ý (`rag-chatbot`).

**Nâng cấp chuyên nghiệp**
10. P8: i18n cho trang tài khoản/vé (`frontend-react`, M).
11. P10: tách bundle theo route (`frontend-react`, S).
12. Tách `rag_service.py`, test SSE/PaymentPage/ProfilePanel, rút gọn `/api/health`, CI có MongoDB.

## 5. Những gì đã làm tốt

- Bộ test lớn và xanh: 312 test backend (gồm 12 Mongo chạy tay đều đạt), 99 test frontend, typecheck sạch, `docker compose config` hợp lệ.
- Phiên đăng nhập làm đúng:
  - Token ngẫu nhiên, DB chỉ lưu sha256; cookie HttpOnly, SameSite=strict.
  - Hash mật khẩu bằng scrypt (n=32768); đăng nhập vẫn hash khi email không tồn tại để tránh lộ email qua thời gian phản hồi.
  - Mọi route POST/PUT/PATCH/DELETE nghiệp vụ đều có `check_write` (37 chỗ). Ngoại lệ chỉ có chat/narration, vốn được cổng vé chặn và có cookie SameSite.
- Thiết lập admin đầu tiên bằng token dùng một lần, có hạn (`accounts.py:168-186`). Admin được tách bằng `admin_account`.
- MongoDB có `serverSelectionTimeoutMS=3000`. Lỗi Mongo trả 503 có cấu trúc (`main.py:89-91, 118-120`). LLM có timeout, xử lý 429 và fallback.
- RAG giữ nguyên các lớp kiểm chứng (`validate_llm_output`, `validate_guide_output`, actor check); diff chưa commit còn bổ sung kiểm số tiền/tiền tệ và giữ đoạn nguồn đã duyệt cho câu "vì sao" thay vì nới lỏng.
- Docker:
  - Image API chạy user không phải root, có healthcheck.
  - `.dockerignore` loại `.env`, dữ liệu vận hành và model.
  - MongoDB không mở cổng ra host trong `compose.yml`; web chỉ bind 127.0.0.1.
- Không có `.env`, key hay DB vận hành nào bị Git theo dõi; README hướng dẫn cài đặt chi tiết và khớp lệnh `run.sh` thật.
