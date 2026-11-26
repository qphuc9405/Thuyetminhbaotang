# Bàn giao dự án Thuyết minh bảo tàng Vĩ tuyến 17

Rà soát ngày 26/11/2026 trên nhánh `feature/offline-ai-rag`, tại commit `c8940ed` cùng các thay đổi local.

## 1. Mục tiêu và đầu ra

Bàn giao ứng dụng tham quan số Đôi bờ Hiền Lương – Bến Hải, chạy trên Ubuntu qua loopback sau khi chuẩn bị model và phụ thuộc. Khách chọn điểm trên bản đồ, đọc/nghe thuyết minh, xem ảnh và dòng thời gian, hỏi đáp theo ngữ cảnh khu/chủ đề/hiện vật bằng tiếng Việt, Anh hoặc Trung giản thể. Câu trả lời cần dẫn được nguồn tới trang, dòng hoặc điều khoản và báo thiếu bằng chứng khi cần. Hồ sơ bàn giao gồm kho tư liệu có thể cập nhật, hướng dẫn vận hành và kết quả kiểm thử đủ để tái lập.

## 2. Trạng thái hiện tại

- **Đã xác minh trong phiên này.** Frontend chính đạt 16/16 test Vitest và build TypeScript/Vite trên bản sao tạm. Backend đạt 11/11 ca chọn lọc về nhập liệu và xác thực RAG. Bộ đầy đủ thu thập 144 ca nhưng lần chạy bị treo tại fixture Starlette `TestClient` của ca health đầu tiên. Phép thử `socketpair` riêng gặp `PermissionError` trong sandbox. Mốc 144/144 nằm trong báo cáo bổ sung kho. Hai SQLite đều qua `quick_check`. Kho gốc có 35 nguồn, 683 đoạn, 65 ảnh. Kho local mở rộng có 52 nguồn, 731 đoạn, 66 ảnh, SHA-256 khớp báo cáo Cầu và Chroma có 731 bản ghi embedding.
- **Có kết quả chạy thật đã lưu.** [README chính](README.md) ghi nhận lần chạy Chromium chỉ có loopback, trả lời qua Ollama và phát WAV Piper, với mẫu tạo giọng vi/en/zh. [Báo cáo bổ sung kho](BAO_CAO_BO_SUNG_KNOWLEDGE_BASE.md) ghi 150 truy vấn qua năm khu nghiên cứu, có bằng chứng top 5 ở 134/140 câu có đáp án khi dùng ngữ cảnh chat và có smoke test API trên kho 731 đoạn. [Báo cáo Cầu](BRIDGE_RAG_TEST_REPORT.md) ghi 30 câu chạy với Qwen local, điểm tổng 65,8%, độ phủ bằng chứng top 5 là 82,7%, từ chối đúng 1/4 và từ chối nhầm 2/26. Trace 30 câu và dòng metadata còn trên máy.
- **Đã viết, còn thiếu kiểm thử tích hợp hiện hành.** Bốn hộp thoại giới thiệu chủ đề có lời đọc, ảnh, nguồn và liên kết tới mục trưng bày. Chat khu giữ ID ngữ cảnh và tự mở lịch sử khi gửi, giao diện bỏ gợi ý ở trang khu. Backend bổ sung metadata theo mục tài liệu, lọc tìm kiếm theo khu nghiên cứu/chủ đề và nối bằng chứng từ sự kiện. Phiên này chưa chạy lại trình duyệt thật với Ollama/Piper, benchmark đủ 30 câu, cài sạch, Docker hay Kokoro thật. Ollama CLI hiện có nhưng `ollama --version` báo không kết nối được tiến trình server.
- **Còn dở.** BR-25 lấy nhầm mã chú thích làm mã bản vẽ, BR-29 suy diễn vị trí loa, BR-30 lọt câu hỏi số khách và trả văn bản mẫu. BR-12 có đoạn đúng trong top 5 nhưng rơi khỏi prompt, BR-14 bị cổng bằng chứng chặn dù đoạn đúng ở hạng 2. Chín mục trưng bày vẫn có `needs_source`. Vị trí hiện trạng Nhà trưng bày, hồ sơ kỹ thuật cầu và quyền dùng lại một số ảnh còn chờ đối chiếu. [Rà soát hiện vật](EXHIBIT_VERIFICATION_REPORT.md) · [Kiểm toán kho gốc](DATA_AUDIT_REPORT.md)

## 3. File quan trọng

| Đường dẫn | Vai trò |
| --- | --- |
| `README.md`, `DAC_TA_YEU_CAU.md`, `CODEX_TRIEN_KHAI_OFFLINE_AI_RAG.md` | Vận hành hiện hành, đặc tả và yêu cầu nâng cấp offline. |
| `run.sh`, `museum-guide/backend/app/{config,offline,main}.py` | Khởi chạy, cấu hình, chuẩn bị model/chỉ mục và lắp ghép FastAPI. |
| `frontend/src/{App,Museum,Zones,ChatDock}.tsx`, `frontend/src/mg.ts` | Tuyến bản đồ, Nhà trưng bày, chat theo ngữ cảnh và hợp đồng API qua proxy `/mg`. |
| `museum-guide/backend/app/services/{visit_context,retrieval_service,context_builder,rag_service,llm_service,tts_service}.py` | Chọn ngữ cảnh, truy xuất, dựng prompt, kiểm tra câu trả lời, gọi Ollama và tạo giọng. |
| `museum-guide/knowledge_base/zones.json`, `museum-guide/scripts/{curation_topics,build_knowledge_base}.py` | Dữ liệu tuyến tham quan, biên soạn và dựng lại kho gốc. |
| `KNOWLEDGE_IMPORT_GUIDE.md`, `museum-guide/backend/app/knowledge_import.py`, `app/database/import_store.py` trong backend | CLI kiểm tra, nhập, duyệt, hoàn tác và đồng bộ dữ liệu. |
| `museum-guide/scripts/{ingest_five_areas,run_bridge_rag_eval}.py`, `museum-guide/tests/evaluation/rag_test_dataset_bridge.json` | Nạp kho mở rộng theo lô và tái lập đánh giá Cầu. |

## 4. Chạy và kiểm thử

Máy rà soát dùng Ubuntu 22.04.5, Python 3.12.16 trong `.venv` (Python hệ thống 3.10.12), Node 22.23.4, npm 10.9.9, Ollama CLI 0.40.16, Vite 6.4.5, Vitest 2.1.9 và pytest 9.2.0. `run.sh` kiểm tra Python ≥3.10 và Node ≥18. Chưa kiểm thử các phiên bản tối thiểu. OCR PDF scan cần Tesseract với `vie`, `eng` hoặc `chi_sim` theo tài liệu. Phiên này không tìm thấy `tesseract` trên PATH.

```bash
# Từ thư mục gốc, cấu hình theo .env.example ở mục dưới trước khi chuẩn bị
./run.sh setup-online                    # khi có mạng, thêm --reranker nếu cần
./run.sh check
./run.sh run-offline                     # Vite :5173, FastAPI :8077, Ollama :11434
curl -fsS http://127.0.0.1:8077/api/health

# Từ thư mục gốc, với môi trường đã cài
./run.sh run-tests                       # backend pytest và frontend Vitest
(cd frontend && npm run build)
# Khi FastAPI đã dừng và cần tạo lại Chroma cho SQLite đã chọn
./run.sh build-index
# Khi FastAPI đang chạy, có thể chuẩn bị trước audio
./run.sh precompute-audio
# Đánh giá Cầu, với Ollama đang chạy và kho mở rộng đã có chỉ mục
.venv/bin/python museum-guide/scripts/run_bridge_rag_eval.py --out /tmp/bridge-rag-run.jsonl

# Riêng từ museum-guide/backend/
../../.venv/bin/python -m pytest
../../.venv/bin/python -m app.knowledge_import --help
```

Tạo `museum-guide/backend/.env` từ `.env.example`. Để dùng snapshot mở rộng, đặt `DATABASE_URL` dạng `sqlite:///<đường-dẫn-tuyệt-đối>` tới SQLite ở mục 5 và `VECTOR_DB_PATH` tới `deploy/chroma/` tương ứng. Cấu hình đã đo dùng `OLLAMA_HOST=http://127.0.0.1:11434`, `OLLAMA_MODEL=qwen2.5:3b`, `EMBEDDING_BACKEND=onnx`, `RAG_RETRIEVAL_MODE=hybrid`, `RAG_RERANK_ENABLED=false`, `TTS_PROVIDER=piper`. `run.sh` đặt `OFFLINE_MODE=true`. Tùy đường dẫn máy mới có thể đặt `EMBEDDING_PATH`, `RERANK_PATH`, `TTS_VOICE_DIR`, `IMAGES_ROOT`, `RUNTIME_DB_PATH` và `AUDIO_CACHE_DIR`. Đổi cổng bằng `MG_PORT`, `WEB_PORT`, hoặc đặt `MG_API` khi chạy Vite riêng. `OLLAMA_API_KEY` và `ELEVENLABS_API_KEY` chỉ dành cho cấu hình dịch vụ cloud tùy chọn.

## 5. Git và những gì cần chuyển

`c8940ed` cao hơn ref local `origin/main` (`e5dce19`) một commit. Nhánh hiện tại chưa có upstream và chưa có ref remote-tracking cùng tên. Chưa xác minh trực tiếp trạng thái trên máy chủ. Trước khi tạo bàn giao có 30 đường dẫn tracked thay đổi, 37 file untracked và không có thay đổi staged.

- **Chuyển checkpoint và toàn bộ thay đổi tracked** từ `git diff`. Các cụm chính gồm UI/chat và test ở `frontend/src/`, importer/RAG và test ở `museum-guide/backend/`, `zones.json`, `curation_topics.py`, `supplement_ingest.py` và hướng dẫn nhập. Giữ nguyên kiểu symlink của một PDF và ba TXT trong `museum-guide/data/raw/` khi chuyển cùng các tệp đích trong `museum-guide/research_sources/`.
- **Chuyển các file untracked** theo `git ls-files --others --exclude-standard`. Gồm toàn bộ `museum-guide/research_sources/`, `museum-guide/knowledge_base/tai_lieu_5_khu_vuc/` (kể cả `verified/01.json`–`05.json` và `source_audit.json`), hai script và dataset Cầu ở mục 3, bốn báo cáo ở gốc, `museum-guide/docs/CHUNKING_EXPERIMENT_REPORT.md` và file bàn giao này.
- **Chuyển dữ liệu bị Git bỏ qua để tái lập kết quả.** Lấy `museum-guide/data/imports/five-areas/deploy/museum-five-areas.db` và `deploy/chroma/` bên cạnh, cùng ảnh `museum-guide/data/imports/five-areas/originals/cong-cau-2010.jpg` tại đúng đường dẫn tương đối để API ảnh phục vụ được. Lưu `deploy/api-smoke.json`, `deploy/stage-*.json` và `museum-guide/data/runtime/bridge-rag-eval/traces.jsonl` nếu cần đối chiếu kết quả. Khi cần dựng lại từ nguồn, giữ thêm `captures/`, `originals/` cùng hồ sơ đã chuẩn bị trong `deploy/prepared/`. Chroma có thể dựng lại từ SQLite. Với máy đích offline, chuẩn bị model Ollama, `museum-guide/data/models/` và phụ thuộc trước khi ngắt mạng. Tạo lại `.env` theo máy đích và bỏ qua các bản backup cấu hình, khóa bí mật, cache và `state.db` chứa hội thoại.

## 6. Quyết định đã chốt và điểm tài liệu cũ lệch mã

- Dùng `frontend/` và `museum-guide/backend/` cho luồng chính. `backend/` và `museum-guide/frontend/` phục vụ các ứng dụng cũ. README con mô tả Ollama Cloud/ElevenLabs và dense chưa kiểm thử. Cấu hình hiện hành dùng Qwen local, Piper vi/en/zh, hybrid BM25/TF-IDF + E5 ONNX/Chroma, BGE tùy chọn và tắt mặc định. Kokoro có adapter cho en/zh, tiếng Việt vẫn dùng Piper. Ảnh được tìm từ metadata.
- Bản đồ giữ năm tuyến `bridge`, `flag`, `museum`, `monument`, `union`. Năm khu nghiên cứu bổ sung dùng Bến đò thay cho Nhà liên hợp. Bến đò nằm trong `museum/topic-3` và lọc bằng `area_id=ben_do`. Nhà trưng bày dùng Gian khánh tiết + bốn chủ đề, 19 mục theo nhóm 4/4/6/5. Các mô tả 15 hoặc 56 mục trong tài liệu cũ thuộc những cấu trúc dữ liệu khác.
- Đặc tả cũ ghi chat chưa gửi ngữ cảnh khu. Mã hiện truyền `zone_id/topic_id/item_id`, giữ hội thoại theo phiên và điểm xem. `run.sh --build` cập nhật chỉ mục rồi chạy app, còn dựng kho gốc dùng `build_knowledge_base.py --output` vào thư mục riêng.
- Giữ SQLite gốc trong Git. Tài liệu nhập thường cần duyệt trước khi được truy xuất, dùng bản làm việc và backup riêng. Giữ chunking 900/150 cho sách, theo [báo cáo thử nghiệm](museum-guide/docs/CHUNKING_EXPERIMENT_REPORT.md). Mốc sách 1954–1967 và phần 1972/hồi sinh trong ứng dụng cần nguồn tương ứng. Phạm vi lịch sử chính thức, ngưỡng nghiệm thu RAG và chất lượng giọng đọc vẫn cần xác nhận.

## 7. Việc ưu tiên tiếp theo

Sửa việc BR-30 trả dữ liệu hiện thời ngoài phạm vi kho. Bắt đầu ở `museum-guide/backend/app/services/rag_service.py` (nhận diện “bao nhiêu khách” và bộ xác thực đầu ra mẫu), bổ sung ca hồi quy trong `museum-guide/backend/tests/test_rag_pipeline.py` và chạy lại bằng `run_bridge_rag_eval.py` trên snapshot 731 đoạn. Hoàn thành khi BR-30 trả `mode=abstain`, `insufficient_evidence=true`, không có nguồn gán sai hay văn bản mẫu. Chạy lại cả 30 câu, lưu trace mới và kiểm tra mốc kiến thức cơ bản BR-01–05 vẫn đạt 5/5.
