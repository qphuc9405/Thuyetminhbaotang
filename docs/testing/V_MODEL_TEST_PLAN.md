# Kế hoạch Kiểm thử theo Mô hình V-Model — Vĩ tuyến 17 · Di sản số

Tài liệu này quy định cấu trúc kiểm thử theo **V-Model** cho toàn bộ hệ thống (Frontend React/TypeScript, Backend FastAPI/RAG/TTS, PostgreSQL 17 và hạ tầng Docker/CI/CD). Mọi hoạt động kiểm thử được tổ chức song hành với các giai đoạn đặc tả và thiết kế, bảo đảm **không làm ảnh hưởng đến logic chạy thực tế hay chất lượng câu trả lời của chatbot**.

- **Sơ đồ kiến trúc V-Model (dùng cho báo cáo):** [v_model_architecture.png](../diagrams/uml/v_model_architecture.png) · nguồn [v_model_architecture.drawio](../diagrams/uml/v_model_architecture.drawio)
- **Ma trận truy vết yêu cầu (RTM):** [RTM.md](RTM.md)
- **Checklist nghiệm thu người dùng (UAT):** [UAT_CHECKLIST.md](UAT_CHECKLIST.md)

---

## 1. Tổng quan ánh xạ 2 nhánh V-Model

| Nhánh trái (Verification — Đặc tả & Thiết kế) | Tài liệu / Hiện vật nguồn | Nhánh phải (Validation — Kiểm thử) | Công cụ & Phạm vi |
|---|---|---|---|
| **1. Requirement Gathering** | [DAC_TA_YEU_CAU.md](../../DAC_TA_YEU_CAU.md) (`US-01..10`, `FR-01..15`, `BR-01..11`, `NFR-01..09`), Use Case | **4. Acceptance Testing (UAT)** | Kịch bản `AC-01..AC-13`, bộ đánh giá nghiệp vụ & chất lượng chatbot (`museum-guide/tests/evaluation/`), nghiệm thu thực tế trên VPS HTTPS |
| **2. System Analysis** | Kiến trúc tổng quan hệ thống, [NOI_DUNG_TONG_QUAN_5_KHU_VUC.md](../NOI_DUNG_TONG_QUAN_5_KHU_VUC.md), luồng nghiệp vụ 6.1–6.3 | **3. System Testing** | `pytest -m system` (luồng đầu–cuối đặt vé → QR → tham quan → hành trình → hiệu năng cục bộ) + kiểm tra `compose.yml` / `compose.prod.yml` |
| **3. Software Design** | Thiết kế CSDL (SQLite + PostgreSQL), sơ đồ lớp/hoạt động, hợp đồng API `/mg/api/*`, kiến trúc RAG & TTS | **2. Integration Testing** | `pytest -m integration` (FastAPI + RAG pipeline + SSE stream + PostgreSQL 17 thật) và `npm run test:integration` (luồng SPA `app.test.tsx`) |
| **4. Module Design** | Từng module/component trong `frontend/src/*` và `museum-guide/backend/app/*` | **1. Unit Testing** | `pytest -m unit` (hàm chuẩn hóa văn bản, prompt, failover, QR, TTS, ngữ cảnh) và `npm run test:unit` (Vitest + jsdom) |
| **Đáy chữ V — Coding** | Mã nguồn `frontend/`, `museum-guide/backend/`, `Dockerfile`, `compose*.yml` | **CI/CD Gate** | GitHub Actions ([ci.yml](../../.github/workflows/ci.yml) → [cd.yml](../../.github/workflows/cd.yml)) |

---

## 2. Phân tầng bộ kiểm thử trong mã nguồn

### 2.1. Tầng 1 — Unit Testing (`unit`)
- **Mục tiêu:** Kiểm tra đúng đắn logic từng hàm, service và UI component ở mức cô lập, tốc độ nhanh, không cần PostgreSQL hay mạng ngoài.
- **Backend (`pytest -m unit`, 16 file):**
  `test_answer_plain_text.py`, `test_gemini_failover.py`, `test_guide_response.py`, `test_historical_context.py`, `test_image_dossier.py`, `test_llm_service.py`, `test_place_qr.py`, `test_prompts.py`, `test_query_plan.py`, `test_setup_models.py`, `test_speech_text.py`, `test_speed_429.py`, `test_storytelling.py`, `test_tinyvoca.py`, `test_tts.py`, `test_visit_context.py`.
- **Frontend (`npm run test:unit`, 10 file):**
  `design.test.ts`, `mg.test.ts`, `pwa.test.ts`, `speechText.test.ts`, `camera.test.tsx`, `entry.test.tsx`, `intro.test.tsx`, `portal.test.tsx`, `workspace.test.tsx`, `zone-layout.test.tsx`.
- **Exit Criteria:** 100% test pass, TypeScript `tsc --noEmit` và `vite build` không lỗi.

### 2.2. Tầng 2 — Integration Testing (`integration`)
- **Mục tiêu:** Kiểm chứng sự phối hợp giữa các thành phần: FastAPI ↔ SQLite kho tư liệu ↔ RAG Retrieval ↔ SSE Chat Stream ↔ PostgreSQL 17 thật (`TEST_OPERATIONS_DATABASE_URL`, mỗi test một schema riêng), và phối hợp nhiều màn hình SPA trên Frontend.
- **Backend (`pytest -m integration`, 11 file):**
  `test_admin_roles.py`, `test_agent_rag.py`, `test_api.py`, `test_chat_feedback.py`, `test_chat_stream.py`, `test_knowledge_import.py`, `test_operations_sql.py`, `test_precompute_audio.py`, `test_rag_pipeline.py`, `test_retrieval_and_data.py`, `test_supplement.py`.
- **Frontend (`npm run test:integration`, 1 file):**
  `app.test.tsx` (kiểm thử luồng SPA đầy đủ qua các route, trạng thái phiên, bản đồ, thuyết minh và chat dock).
- **Exit Criteria:** Toàn bộ test tích hợp pass (trên CI chạy với PostgreSQL thật, không chỉ SQLite).

### 2.3. Tầng 3 — System Testing (`system`)
- **Mục tiêu:** Kiểm thử các kịch bản nghiệp vụ đầu–cuối ở cấp toàn hệ thống, ràng buộc thời gian/hiệu năng (`NFR-08`) và tính hợp lệ của hạ tầng triển khai Docker (`NFR-09`).
- **Backend (`pytest -m system`, 4 file):**
  - `test_visitor_operations.py`: Luồng đăng ký → đặt vé → thanh toán QR mô phỏng → vào tham quan nguyên tử → soát vé → thao tác quản trị.
  - `test_timed_visits.py`: Luồng đếm giờ phiên tham quan, tự động nối lượt kế tiếp hoặc thu hồi khi hết lượt/hết giờ.
  - `test_journeys.py`: Luồng ghi nhận hành trình mở 6 khu vực tham quan.
  - `test_local_latency.py`: Kiểm chứng độ trễ phản hồi cục bộ đáp ứng ngưỡng `NFR-08`.
- **Hạ tầng:** `docker compose -f compose.yml config --quiet` và `docker compose -f compose.prod.yml config --quiet`.
- **Exit Criteria:** Toàn bộ luồng hệ thống & cấu hình Docker hợp lệ, sẵn sàng chuyển sang `cd.yml` build image lên GHCR.

### 2.4. Tầng 4 — Acceptance Testing (UAT & Đánh giá Chatbot)
- **Mục tiêu:** Xác nhận hệ thống đáp ứng đầy đủ nhu cầu thực tế của khách tham quan và quản trị viên theo `DAC_TA_YEU_CAU.md`.
- **Thành phần:**
  1. **Nghiệm thu chức năng & phi chức năng (`AC-01` đến `AC-13`):** Theo dõi tại [UAT_CHECKLIST.md](UAT_CHECKLIST.md).
  2. **Đánh giá chất lượng truy xuất & chatbot AI:** Bộ dữ liệu trong `museum-guide/tests/evaluation/` (`rag_q200_dataset.json`, `five_zones_cases.json`, `first_visit_cases.json`, `conversation_cases.json`, `guide_answer_rubric.json`).
- **Chính sách bảo vệ chất lượng & quota LLM:** Các bài test tự động trên CI (Tầng 1–3) luôn dùng `httpx.MockTransport` (offline) để chạy ổn định, không tốn quota Groq/Gemini. Các bài đánh giá gọi LLM thật chạy thủ công trước mỗi đợt release hoặc khi thay đổi prompt/kho tư liệu.

---

## 3. Lệnh chạy kiểm thử theo từng tầng

```bash
# Tầng 1: Unit Testing
cd frontend && npm run build && npm run test:unit
cd ../museum-guide/backend && pytest -m unit

# Tầng 2: Integration Testing (đặt TEST_OPERATIONS_DATABASE_URL để chạy trên PostgreSQL; bỏ trống thì dùng SQLite)
cd frontend && npm run test:integration
cd ../museum-guide/backend && TEST_OPERATIONS_DATABASE_URL=postgresql+psycopg://museum:museum-local-dev@127.0.0.1:5433/museum_guide pytest -m integration

# Tầng 3: System Testing
cd museum-guide/backend && TEST_OPERATIONS_DATABASE_URL=postgresql+psycopg://museum:museum-local-dev@127.0.0.1:5433/museum_guide pytest -m system
docker compose -f compose.yml config --quiet && docker compose -f compose.prod.yml config --quiet

# Chạy toàn bộ bộ test (giữ tương thích lệnh cũ)
cd frontend && npm test
cd ../museum-guide/backend && pytest
```

---

## 4. Tích hợp vào CI/CD Pipeline

Trong [.github/workflows/ci.yml](../../.github/workflows/ci.yml), các job chạy tuần tự theo đúng nhánh phải của V-Model:

```text
[1. Unit Testing]              [2. Integration Testing]              [3. System Testing]         [CD & 4. UAT]
├─ unit-frontend     ──▶       ├─ integration-frontend    ──┐
│                                                           ├──▶     system-tests (flows    ──▶  Build GHCR → Deploy VPS
└─ unit-backend      ──▶       └─ integration-backend     ──┘        + latency + compose)        → UAT trên HTTPS thật
                                  (kèm PostgreSQL 17)
```
