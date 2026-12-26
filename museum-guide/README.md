# Multimodal AI Museum Guide – Cầu Hiền Lương, vĩ tuyến 17 (1954–1967)

Trợ lý ảo & thuyết minh đa ngôn ngữ (vi/en/zh): hỏi đáp dựa trên sách *Đôi bờ giới tuyến (1954–1967)* (TS. Hoàng Chí Hiếu) + 34 ảnh tư liệu + văn kiện Genève; có nguồn/số trang, ảnh liên quan, dòng thời gian, chủ đề và thuyết minh bằng giọng nói.

**Kiến trúc:** OCR/ingestion → Knowledge Base (SQLite) → hybrid retrieval (BM25 + char-TF-IDF, RRF) → context builder → LLM (Qwen3 4B chạy Ollama trên máy GPU thuê nếu có cấu hình; dự phòng Groq `openai/gpt-oss-120b`, rồi Gemini) → **xác thực citation bằng code** → UI React + giọng đọc TinyVoca (tiếng Việt) và Piper (tiếng Anh, tiếng Trung, dự phòng).

> **Trung thực về năng lực:** retrieval ảnh là *metadata-based* (KHÔNG có image embedding); trạng thái kho tư liệu, kiến trúc hiện hành và kết quả kiểm thử xem [DAC_TA_YEU_CAU.md](../DAC_TA_YEU_CAU.md).

> **Cập nhật 31/10/2026:** đã bổ sung 3 bài viết lịch sử và 16 ảnh từ Archive_4.zip vào kho tư liệu và pipeline RAG. Xem `docs/SUPPLEMENT_INTEGRATION_REPORT.md`.

> **Cập nhật 22/12/2026:** trợ lý có agent biết danh mục bảo tàng (`RAG_AGENT_MODE=first`). Agent đọc bản đồ 6 khu, 8 câu chuyện, 4 chủ đề và 27 hiện vật trước khi tra tư liệu bằng 5 tool. Xem `docs/AGENT_DANH_MUC_BAO_TANG.md`.

## Cấu trúc
```
backend/   FastAPI (app/api, services, database, core), tests/, requirements.txt, .env.example
frontend/  React + Vite + TypeScript + Tailwind, Vitest
scripts/   ingest_pdf, detect_figures, match_images, build_knowledge_base, verify_extraction, run_retrieval_eval, eval_chunking
data/      raw/ (PDF, ZIP, ảnh giải nén), processed/ (OCR JSON, ảnh trang), images/book, museum.db
knowledge_base/  bản xuất JSON của toàn bộ KB (sources, chunks, images, events, relations…)
docs/      DATASET_DOCUMENTATION, RAG_EVALUATION_REPORT, CHUNKING_EVALUATION, TEST_REPORT, API_DOCUMENTATION, screenshots
tests/evaluation/rag_test_dataset.json   bộ câu hỏi đánh giá độc lập
```

## Cài đặt cho người mới (Ubuntu/macOS/Windows WSL)
1. **Python 3.11+** (`python3 --version`) và **Node.js 20+** (`node -v`) – tải từ python.org / nodejs.org. Không cần cài Ollama local, không cần GPU.
2. **Groq:** tạo API key tại <https://console.groq.com>. Nên có thêm key Gemini (<https://aistudio.google.com>) để dự phòng khi Groq lỗi hoặc hết hạn mức.
3. Cấu hình:
   ```bash
   cd backend && cp .env.example .env     # điền GROQ_API_KEY, có thể thêm GEMINI_API_KEY (không commit .env)
   pip install -r requirements.txt
   ```
   Có máy GPU thuê chạy Ollama thì đặt thêm `LLM_GPU_HOST`; hệ thống gọi máy này trước, không kết nối được thì tự chuyển sang Groq/Gemini. Xem [HUONG_DAN_MAY_GPU.md](../deploy/HUONG_DAN_MAY_GPU.md).
4. **Dữ liệu:** repo đã kèm `data/museum.db` (đã nạp). Để tái tạo từ nguồn (cần `data/raw/DoiBoGioi…pdf`, `Archive_2.zip` giải nén vào `data/raw/archive2`; cài `tesseract-ocr` + dữ liệu ngôn ngữ `vie`):
   ```bash
   python scripts/ingest_pdf.py            # OCR 130 trang (~2 phút)
   python scripts/detect_figures.py && python scripts/match_images.py
   python scripts/build_knowledge_base.py --output data/rebuilds/kho-goc-kiem-tra
   python scripts/verify_extraction.py --write-doc
   ```
   Lệnh dựng xuất SQLite và JSON vào một thư mục mới. Để bổ sung tài liệu vào kho đang dùng hoặc đồng bộ chỉ mục vector, xem [Nạp và duyệt tư liệu vào kho](#nạp-và-duyệt-tư-liệu-vào-kho).
5. **Chạy:**
   ```bash
   cd frontend && npm install && npm run build      # backend sẽ phục vụ frontend/dist
   cd ../backend && uvicorn app.main:app --port 8077  # mở http://localhost:8077
   # dev: terminal 2: cd frontend && npm run dev  (http://localhost:5173, proxy /mg → :8077)
   ```
   Docker: `docker compose up --build` (cần `backend/.env`). *Chưa được build thử trong môi trường phát triển.*
6. **Test:** `cd backend && python -m pytest` (496 test, mock LLM/TTS, không tốn quota) · `cd frontend && npm test` (161 test) · đánh giá retrieval: `python scripts/run_retrieval_eval.py`, chunking: `python scripts/eval_chunking.py`.
   Test tích hợp với dịch vụ thật: đặt khoá rồi gọi thủ công `curl -X POST localhost:8077/api/chat -H 'Content-Type: application/json' -d '{"message":"Cầu Hiền Lương bị chia đôi mỗi bên dài bao nhiêu?","language":"vi"}'` (đánh dấu `@pytest.mark.integration`, chưa có test tự động vì chưa có khoá).

## Giọng đọc TinyVoca (tiếng Việt, giọng nữ và nam)
Giọng mặc định của `backend/.env.example`. Model không nằm trong repo này (kể cả repo GitHub của TinyVoca), tải về trước:
```bash
git clone https://github.com/datmt/tiny-voca-vi.git ~/tinyvoca_ws/tiny-voca-vi   # mã nguồn, cần thư mục src (G2P)
cd ~/tinyvoca_ws/tiny-voca-vi && mkdir -p models
# model trên Hugging Face (Apache-2.0), mỗi file khoảng 14 MB
curl -L -o models/tiny-voca-v0.2.2.onnx https://huggingface.co/datmt24/tiny-voca-vi/resolve/main/onnx/tiny-voca-vi-v0.2.2-hnvocos-fp16.onnx
curl -L -o models/tiny-voca-vi-v0.2.4-hnvocos-fp16.onnx https://huggingface.co/datmt24/tiny-voca-vi/resolve/main/onnx/tiny-voca-vi-v0.2.4-hnvocos-fp16.onnx
```
Không có model thì app vẫn chạy, giọng đọc tự chuyển sang Piper.
Đặt trong `backend/.env`:
```bash
TTS_PROVIDER=tinyvoca
TINYVOCA_MODEL=~/tinyvoca_ws/tiny-voca-vi/models/tiny-voca-v0.2.2.onnx   # repo TinyVoca-Vi trên máy
# TINYVOCA_SRC=~/tinyvoca_ws/tiny-voca-vi/src   # mặc định: thư mục src cạnh thư mục models
# TINYVOCA_VOICE_ID=0                           # v0.2.2: 0 Mai Anh (mặc định), 1 Quỳnh Anh, 2 Trúc Ly
TINYVOCA_MODEL_MALE=~/tinyvoca_ws/tiny-voca-vi/models/tiny-voca-vi-v0.2.4-hnvocos-fp16.onnx  # giọng nam (voice 0)
# TTS_VOICE_VI_MALE=                            # giọng Piper cho nhân vật nam (trống = TTS_VOICE_VI)
```
Nhân vật nữ đọc tiếng Việt bằng TinyVoca; nhân vật nam đọc bằng model TinyVoca giọng nam nếu đặt TINYVOCA_MODEL_MALE, không thì bằng Piper; tiếng Anh/Trung đọc bằng Piper. Thiếu model TinyVoca hoặc lỗi khi đọc thì tự chuyển sang Piper.

## Ảnh minh hoạ bổ sung cho các thẻ hiện vật
`knowledge_base/anh_bo_sung_web.json` liệt kê ảnh tìm trên Internet (Wikimedia Commons và báo chí) kèm tác giả, nguồn, giấy phép.
Chạy `python scripts/bo_sung_anh_web.py` để tải ảnh về `data/images/web/`, nạp vào SQLite và gắn vào `knowledge_base/zones.json`
(`--kiem-tra` để xem trước). Đây là ảnh minh hoạ, không phải hiện vật của nhà trưng bày; ảnh báo chí thuộc bản quyền của báo.

## Nạp và duyệt tư liệu vào kho
Dùng công cụ `app.knowledge_import` (chạy từ `museum-guide/backend`, xem đủ tùy chọn bằng `../../.venv/bin/python -m app.knowledge_import --help`):
- **Kiểm tra & nạp tệp mới** (cần tệp `.meta.json` đi kèm trong `research_sources/`; PDF bản scan cần cài `tesseract-ocr` và gói ngôn ngữ `vie`/`eng`/`chi_sim`):
  ```bash
  ../../.venv/bin/python -m app.knowledge_import check <tệp_hoặc_thư_mục>
  ../../.venv/bin/python -m app.knowledge_import import <tệp_hoặc_thư_mục>
  ```
- **Duyệt nguồn, xem trạng thái hoặc rút nguồn:** dùng các lệnh con `review`, `status`, `withdraw`, `rollback`. Chỉ các đoạn không ở trạng thái `pending_review` mới được nạp vào chỉ mục truy xuất.
- **Đồng bộ chỉ mục vector** (dừng backend trước): chạy `./run.sh build-index` ở thư mục gốc hoặc `../../.venv/bin/python -m app.knowledge_import reindex`, sau đó khởi động lại backend.

## Trợ lý hiểu bảo tàng (MUSEUM_CONCIERGE)
Câu hỏi về bảo tàng, vé, lượt tham quan, lịch sử trò chuyện và chào hỏi do `app/services/museum_concierge.py` xử lý: model đọc bản đồ bảo tàng (6 khu, gian khánh tiết, 4 chủ đề, mọi hiện vật kèm mô tả), trạng thái ứng dụng (giá vé, thời lượng lượt, số lượt đang tham quan, vé và thời gian còn lại của chính khách), thông tin thực tế về khu di tích (`knowledge_base/site_status.json`, có nguồn báo chí) và các lượt trò chuyện trước của chính khách, rồi **tự viết** câu trả lời. Code chỉ kiểm tra: mã nút điều hướng phải có trên bản đồ, mọi con số phải có trong dữ liệu đưa cho model, không lộ mã nội bộ. Câu hỏi dữ kiện lịch sử vẫn đi luồng tư liệu có trích nguồn. Model lỗi thì dùng mẫu câu cũ làm dự phòng. Tắt bằng `MUSEUM_CONCIERGE=off`.

Bộ câu hỏi đánh giá: `tests/evaluation/concierge_cases.json` (105 câu, 12 nhóm). Chạy với LLM thật: `python ../scripts/eval_concierge_live.py > eval.md`; trên server dùng `deploy/compose.eval.yml` (xem chú thích trong tệp).

## Khắc phục lỗi thường gặp
| Triệu chứng | Cách xử lý |
|---|---|
| `mode: extractive_fallback`, `llm_error:groq_key_missing` | Chưa đặt `GROQ_API_KEY` trong `backend/.env`; khởi động lại backend |
| `llm_auth_error` | Khoá sai/hết hạn; kiểm tra khoá Groq bằng `curl -H "Authorization: Bearer $GROQ_API_KEY" https://api.groq.com/openai/v1/models` |
| `llm_model_not_found` | Kiểm tra tên model trong `GROQ_MODEL`, `GEMINI_MODEL` |
| `llm_rate_limited` | Groq và Gemini đều hết hạn mức hoặc quá tải; chờ rồi thử lại, hoặc thêm `GEMINI_API_KEY` nếu chưa có |
| `tts_voice_unavailable` | Thiếu model giọng đọc: kiểm tra `TINYVOCA_MODEL` và các tệp giọng Piper trong `TTS_VOICE_DIR` |
| Ảnh/trang trống | Kiểm tra `data/raw/archive2` có 34 ảnh và đối chiếu bản dựng riêng theo hướng dẫn Import Knowledge Base |
| OCR sai dấu | Hiện tượng bình thường của bản scan độ phân giải thấp; văn bản gốc được giữ nguyên, tìm kiếm chịu lỗi dấu |
