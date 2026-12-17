# YÊU CẦU TRIỂN KHAI CHO CODEX — HỆ THỐNG TRỢ LÝ BẢO TÀNG AI OFFLINE

> **Dự án:** Phần mềm trợ lý ảo và thuyết minh thông minh đa ngôn ngữ tại Khu di tích Vĩ tuyến 17 – Cầu Hiền Lương – sông Bến Hải  
> **Repository:** https://github.com/qphuc9405/Thuyetminhbaotang.git  
> **Môi trường:** Ubuntu 22.04  
> **Nhánh làm việc đề xuất:** `feature/offline-ai-rag`  
> **Mục tiêu:** Ollama Local + Kokoro TTS (hoặc TTS offline phù hợp từng ngôn ngữ) + Hybrid RAG 5 khối + chatbot nhận biết ngữ cảnh tham quan.

## 1. Vai trò và nguyên tắc làm việc

Bạn là Codex, có nhiệm vụ **đọc mã nguồn thực tế, sửa mã, cài/định nghĩa dependency, kiểm thử và tài liệu hóa**. Không chỉ đưa ra kế hoạch hay tạo placeholder. Làm việc theo từng giai đoạn, không phá vỡ các chức năng đang hoạt động.

- Kiểm tra `git status`, branch và remote trước khi sửa; bảo toàn mọi thay đổi chưa commit.
- Tạo nhánh `feature/offline-ai-rag` nếu thích hợp và chưa tồn tại; không ghi đè nhánh có sẵn.
- Đọc `README.md`, `run.sh`, cấu hình, test và API contract thực tế trước khi triển khai.
- Chỉ sửa **frontend đang chạy** tại `frontend/` và **FastAPI backend chính** tại `museum-guide/backend/`. Repository có thư mục cũ; không nhầm lẫn hai backend/frontend.
- Giữ nguyên nội dung lịch sử, tài liệu gốc, schema/trích dẫn hiện có, tính năng đa ngôn ngữ, giao diện tham quan, luồng điều hướng, ảnh và tính năng thuyết minh.
- Không tự ý push, force-push, tạo PR, xóa dữ liệu, thay đổi nhánh `main`, gửi API key lên GitHub hoặc gọi dịch vụ Cloud trả phí.
- Sau mỗi giai đoạn: chạy kiểm thử phù hợp, ghi kết quả thật, tạo commit riêng **chỉ nếu working tree và quy trình Git cho phép**. Nếu chưa thể kiểm thử do hạn chế môi trường, nêu rõ blocker, không tuyên bố hoàn thành.

## 2. Kiến trúc cần đạt

```text
React + TypeScript + Vite (frontend/)
  ├─ Bản đồ và 5 khu vực tham quan
  ├─ Nhà trưng bày / chủ đề / hiện vật
  ├─ ChatDock + nguồn + hình ảnh + nút nghe câu trả lời
  └─ NarrationBar / trình quản lý audio
           │
           ▼
FastAPI (museum-guide/backend/)
  ├─ POST /api/chat → Context Manager
  │     └─ RAG 5 khối:
  │        [1] Knowledge Processing: SQLite + chunks + metadata
  │        [2] Embedding: multilingual-e5-small + Chroma persistent
  │        [3] Hybrid Retrieval: BM25 + Dense + RRF
  │        [4] Reranking + Context Builder
  │        [5] Ollama Local → sinh câu trả lời → kiểm chứng citation
  │                      └─ ảnh / citations / insufficient evidence
  └─ POST /api/narration/generate
        └─ TTS Provider: Kokoro Local (hoặc engine offline có kiểm chứng)
             └─ Cache audio → GET /api/narration/{audio_id}
```

**Yêu cầu offline thật:** Sau setup và tải toàn bộ model/tài nguyên, luồng chat + thuyết minh có thể chạy khi ngắt Internet. Không tự tải model, gọi Ollama Cloud hoặc ElevenLabs Cloud khi vận hành offline. Không nhầm `speechSynthesis` của trình duyệt với bảo đảm offline: khả năng hoạt động và giọng có sẵn phụ thuộc trình duyệt/hệ điều hành.

## 3. Giai đoạn 0 — Khảo sát và baseline

1. Kiểm tra commit, nhánh, trạng thái Git, `run.sh`, `frontend/package.json`, `museum-guide/backend/requirements.txt`, `.env.example`, các service và test.
2. Xác định backend đang được khởi chạy, các route `/api/chat`, `/api/narration/generate`, `/api/narration/{audio_id}` và cơ chế Vite proxy `/mg`.
3. Xác định cấu trúc và khóa chính của chunks, source IDs, printed pages, image IDs, exhibits, topics, zones. Không phát minh ra ID hoặc field chưa tồn tại.
4. Kiểm tra RAM, CPU, GPU/VRAM, dung lượng đĩa; kiểm tra model Ollama đã có và môi trường Python hiện hành.
5. Chạy test và retrieval evaluation hiện có để ghi baseline (nếu môi trường cho phép). Không coi số liệu trong tài liệu cũ là kết quả test mới.
6. Lập danh sách file cần sửa; phát hiện xung đột dependency/port/thiếu phần cứng trước khi triển khai.

**Tiêu chí hoàn thành:** Có báo cáo baseline, cấu trúc file, API contract và kế hoạch thay đổi tối thiểu theo code thực tế.

## 4. Giai đoạn 1 — Ollama Local thay Ollama Cloud

- Tái sử dụng Ollama đã cài (bao gồm khả năng tại `~/.local/bin/ollama`) nếu có; tránh chạy hai instance trùng port 11434.
- Cấu hình ứng dụng kết nối `http://127.0.0.1:11434` và model mặc định `qwen2.5:3b`. Với máy yếu có thể chọn `qwen2.5:1.5b`; chỉ chọn 7B nếu tài nguyên đáp ứng.
- Giữ nguyên interface/chat contract mà `rag_service.py` dùng; không thay đổi ý nghĩa response, prompt lịch sử, history, JSON output, source labels, quy tắc chống hallucination.
- Xử lý khi service không chạy, model chưa tải, timeout, JSON lỗi, model trả lời rỗng. Không âm thầm quay về Cloud.
- Kiểm thử trực tiếp Ollama `/api/tags`, một lượt gọi model, sau đó `/api/chat` đầy đủ qua RAG.
- Giữ **extractive fallback** khi LLM lỗi và **evidence gate** khi không đủ bằng chứng.

Cấu hình dự kiến (điều chỉnh tên trường để tương thích với `config.py` thực tế):

```dotenv
LLM_PROVIDER=ollama
OLLAMA_HOST=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5:3b
LLM_TIMEOUT_S=120
```

**Tiêu chí hoàn thành:** Đặt máy offline sau khi tải model vẫn trả lời được qua pipeline RAG, không gửi request đến Ollama Cloud.

## 5. Giai đoạn 2 — Kokoro TTS Local thay ElevenLabs

### 5.1. Khảo sát

Đọc kỹ:

- `museum-guide/backend/app/services/tts_service.py`
- `museum-guide/backend/app/services/narration_service.py`
- `museum-guide/backend/app/api/narration.py`
- `frontend/src/audio.ts`
- `frontend/src/Narration.tsx`
- `frontend/src/Guide.tsx`

Đảm bảo giữ cơ chế `stopAll`, phát/tạm dừng, mute, đổi ngôn ngữ, tự phát khi vào khu vực và cache.

### 5.2. Chọn model có kiểm chứng

- Ưu tiên Kokoro chạy local, có HTTP API hoặc Python integration ổn định.
- **Không mặc định Kokoro chính thức có voice tiếng Việt.** Xác minh rõ checkpoint/voice thực tế, mức tương thích với tiếng Việt, Anh, Trung, giấy phép và khả năng hoạt động offline.
- Nếu Kokoro không đáp ứng **tiếng Việt** với chất lượng hoặc mức hỗ trợ tối thiểu có thể kiểm thử, dùng engine offline thay thế được chứng minh (ví dụ Piper + voice tiếng Việt thích hợp), và giữ Kokoro cho ngôn ngữ có checkpoint hợp lệ. Ghi lý do, các model/voice và kết quả kiểm thử. Không tuyên bố chạy đủ 3 ngôn ngữ khi chưa chứng minh được.
- Đo hiệu năng trên CPU/GPU hiện có; tránh tải model lại theo từng yêu cầu.

### 5.3. Tích hợp kỹ thuật

- Tạo abstraction `TTSProvider`, cấu hình chọn provider. Giữ ElevenLabs làm **tùy chọn không tự động gọi**, không xóa code cũ.
- Bảo toàn API:
  - `POST /api/narration/generate`
  - `GET /api/narration/{audio_id}`
- Nhận `text`, `language`, `voice_id`; kiểm tra ngôn ngữ/voice và độ dài; làm sạch citation `[S1]`, `[I1]` chỉ trên văn bản đem đọc.
- Chia đoạn văn bản dài; ghép âm thanh đúng chuẩn PCM/WAV hoặc encode về MP3; **không nối byte MP3/WAV tùy tiện**.
- Kiểm tra audio MIME type/định dạng endpoint phù hợp. Nếu có thay đổi format, frontend vẫn phát được.
- Cache theo **provider + model/version + voice + language + text + thiết lập liên quan**, không xung đột cache ElevenLabs cũ. Trả `cached` và URL ổn định.
- Tạo script pre-generate audio cho 5 khu, 4 chủ đề và hiện vật có thuyết minh (3 ngôn ngữ nếu có model tương ứng). Giữ lại MP3 đã có.
- TTS lỗi không được làm hỏng chatbot; UI có loading/error và fallback browser khi thật sự hỗ trợ.
- Thêm nút **nghe câu trả lời** ở `ChatDock.tsx`: chỉ chạy khi người dùng bấm, không tự đọc; dùng cùng audio controller để tránh nhiều giọng phát đồng thời.

Ví dụ cấu hình mục tiêu (không giả định server/voice này đã được cài):

```dotenv
TTS_PROVIDER=kokoro
TTS_LOCAL_URL=http://127.0.0.1:8880
TTS_CACHE_ENABLED=true
# TTS_VOICE_VI=...  # điền theo model thật
# TTS_VOICE_EN=...
# TTS_VOICE_ZH=...
```

**Tiêu chí hoàn thành:** Thuyết minh local được kiểm chứng ít nhất ở những ngôn ngữ có model, test rõ 3 ngôn ngữ, tạo cache/đọc lại/dừng đúng. Báo rõ ngôn ngữ nào chưa hỗ trợ nếu có.

## 6. Giai đoạn 3 — Hybrid RAG 5 khối

### Khối 1 — Knowledge Processing

- SQLite hiện tại là nguồn dữ liệu chuẩn; giữ chunks, nguồn, trang, ảnh, năm và các ghi chú mâu thuẫn nguồn.
- Khảo sát field metadata có sẵn: `source_id`, `chunk_id`, `page`, `zone_id`, `topic_id`, `item_id`, `language`; chỉ thêm mapping/migration an toàn nếu cần.
- Viết indexer chạy lặp lại không nhân bản chunks; phát hiện cập nhật/xóa; ghi trạng thái index, model/version và số lượng record.

### Khối 2 — Embedding + Vector Storage

- Ưu tiên `intfloat/multilingual-e5-small`; sử dụng `query:` cho câu hỏi và `passage:` cho văn bản khi model yêu cầu.
- ChromaDB chạy persistent trong thư mục cấu hình, khởi tạo một lần; không tính embedding của cả KB mỗi khi chạy ứng dụng.
- Vector record luôn giữ ID và metadata để trỏ ngược về đúng SQLite/source/page/image. Không xem Chroma là nguồn chuẩn thay cho SQLite.
- Không để model tự tải qua Internet khi hệ thống đang ở chế độ offline; có script setup/cache trước.

### Khối 3 — Hybrid Retrieval

- Giữ BM25 đang có.
- Thêm Dense Search; kết hợp với BM25 bằng RRF (Reciprocal Rank Fusion), có cấu hình top-k và `RRF_K`.
- Có chế độ `sparse`, `dense`, `hybrid`; rớt về lexical khi Chroma/model embedding lỗi.
- Bảo toàn logic metadata, tính đa dạng nguồn, ưu tiên ghi chú curator và kiểm tra bằng chứng.

### Khối 4 — Reranking + Context Building

- Ưu tiên `BAAI/bge-reranker-v2-m3`, chỉ khi điều kiện phần cứng đáp ứng; cho phép `RAG_RERANK_ENABLED=false`.
- Model tải một lần; xử lý thời gian chờ, batch và CPU blocking thích hợp.
- Rerank ứng viên rồi lấy top-k cuối, bảo toàn metadata/citation; không bỏ các nguồn quan trọng về bất đồng lịch sử chỉ vì điểm thấp.
- Giới hạn số token context, không làm sai đánh số nhãn `[S#]`/`[I#]`.

### Khối 5 — LLM + Validation

- Ollama Local sinh văn bản dựa trên context retrieval.
- Giữ prompt chuyên biệt cho bảo tàng, yêu cầu 3 ngôn ngữ, `used_sources`, `used_images`, `insufficient_evidence`, `confidence`.
- Validation thực thi tại backend: nhãn nguồn không có trong context phải bị loại; thiếu bằng chứng phải từ chối, không bịa năm/tên/sự kiện, giữ extractive fallback.
- API `/api/chat` tương thích ngược, frontend hiện tại tiếp tục hoạt động.

Cấu hình mục tiêu (chỉ thêm option đã thực sự implement và đã test):

```dotenv
EMBEDDING_BACKEND=sbert
EMBEDDING_MODEL=intfloat/multilingual-e5-small
VECTOR_STORE=chroma
VECTOR_DB_PATH=./data/chroma
RAG_RETRIEVAL_MODE=hybrid
RAG_SPARSE_TOP_K=20
RAG_DENSE_TOP_K=20
RAG_RRF_K=60
RAG_RERANK_ENABLED=true
RERANK_MODEL=BAAI/bge-reranker-v2-m3
RAG_FINAL_TOP_K=5
```

**Tiêu chí hoàn thành:** Index persistent được tạo và tái sử dụng; hybrid trả đúng chunk IDs/source IDs; có kiểm thử so sánh baseline, có fallback khi thành phần dense/rerank lỗi.

## 7. Giai đoạn 4 — Chatbot có ngữ cảnh tham quan (Context-Aware RAG)

- Theo dõi context thực ở frontend: khu vực đang xem (`zone_id`), chủ đề (`topic_id`), hiện vật (`item_id`). Sử dụng ID thật lấy từ data/API hiện tại.
- Mở rộng request `/api/chat` bằng **trường `context` tùy chọn**, không phá request cũ:

```json
{
  "message": "Hiện vật này có ý nghĩa gì?",
  "language": "vi",
  "session_id": "visitor-session",
  "context": {
    "zone_id": "museum",
    "topic_id": "<actual-topic-id>",
    "item_id": "<actual-item-id>"
  }
}
```

- Tạo Context Manager trên backend, xác thực ID và quan hệ giữa zone/topic/item; không tin metadata từ browser một cách mù quáng.
- Xử lý tham chiếu hội thoại như “hiện vật này”, “ở đây”, “sự kiện đó”, “vậy sau đó?”. Giới hạn lịch sử session phù hợp; không đưa lịch sử như bằng chứng nguồn.
- Ưu tiên mềm (soft boost) các tài liệu liên quan khu vực/hiện vật; **không lọc cứng toàn kho**, cho phép truy xuất mở rộng khi thiếu chứng cứ.
- Khi người dùng đổi khu vực, ngắt request cũ và không hiển thị câu trả lời thuộc khu vực trước.
- Trong `ChatDock.tsx` hiển thị ngữ cảnh hiện tại, câu hỏi gợi ý theo ngữ cảnh, nguồn và trạng thái thiếu bằng chứng.
- Không cho phép context override system prompt hoặc citation validation.

**Tiêu chí hoàn thành:** Test các câu hỏi “hiện vật này”, follow-up, đổi khu, ID sai, request cũ không có context và các câu hỏi ngoài nguồn.

## 8. Giai đoạn 5 — Lệnh chạy và chế độ offline

- Cập nhật `run.sh` hoặc script riêng theo phong cách repository; kiểm tra service Ollama, TTS, embedding, Chroma/index và startup của FastAPI/Vite.
- Không yêu cầu tải lại model sau reboot; không có dependency online khi offline runtime.
- Trạng thái thiếu model phải rõ ràng, có hướng dẫn khắc phục, không tự tải ẩn.
- TTS lỗi không làm backend/chat chết; RAG dense lỗi có lexical fallback; Ollama lỗi có extractive fallback.
- Viết tài liệu phân biệt `setup-online`, `precompute-audio`, `build-index`, `run-offline`, `run-tests`.
- Không tự đưa dữ liệu lịch sử hoặc thông tin người dùng sang dịch vụ Cloud.

## 9. Giai đoạn 6 — Kiểm thử, so sánh và benchmark

### Kiểm thử chức năng

- **Ollama:** service chạy, model không có, timeout, JSON lỗi, kết quả rỗng, offline.
- **TTS:** vi/en/zh, voice không tồn tại, audio đúng định dạng, chia đoạn/ghép, cache hit/miss, fallback, phát/dừng/đổi khu, đọc câu trả lời RAG.
- **Retrieval:** sparse-only, dense-only, hybrid, hybrid+rereanker, truy vấn theo metadata, lỗi Chroma, kiểm chứng source IDs.
- **Chatbot:** câu hỏi có bằng chứng, thiếu bằng chứng, khác ngôn ngữ, follow-up, context thay đổi, injection, citation không có trong context.
- **Frontend:** trang chủ và 5 khu, 4 chủ đề, điều hướng, mobile/responsive, ảnh, nguồn, autoplay, chat và audio.

### Báo cáo đo lường

- Recall@5, Hit@5, MRR; so sánh với baseline hiện tại bằng **cùng tập câu hỏi**.
- Độ hợp lệ citation và tỷ lệ từ chối phù hợp.
- Latency retrieval, reranking, LLM, tổng chatbot (median/p95 nếu đủ mẫu).
- Thời gian tạo audio, cache hit, RAM và GPU VRAM tiêu thụ khi chạy đồng thời.
- So sánh chất lượng TTS 3 ngôn ngữ bằng mẫu phát thực tế; ghi giới hạn cụ thể.
- Không làm giả kết quả; phân biệt **test đã chạy**, **test chưa chạy**, **test thất bại**.

## 10. Quy tắc bảo mật và Git

- Không commit `.env`, secret/API key, SQLite runtime chứa dữ liệu nhạy cảm, model weights, Chroma index, generated TTS audio hoặc thư mục cache.
- Kiểm tra `.gitignore`, không xóa dữ liệu nguồn lịch sử được version control nếu chưa đánh giá hệ quả.
- Giữ lịch sử Git; không `push --force`.
- Có thể commit theo từng giai đoạn nếu được phép và thay đổi an toàn; **không push lên GitHub khi chưa có yêu cầu rõ ràng**.
- Không tự động chuyển sang Cloud trả phí khi local lỗi.
- Tránh cài dependency thừa, tránh biến một chức năng hỏng thành lỗi startup toàn hệ thống.

## 11. Bàn giao bắt buộc

Khi kết thúc, cung cấp:

1. Danh sách file thay đổi, giải thích tác dụng.
2. Kiến trúc hiện tại và kiến trúc sau nâng cấp.
3. Hướng dẫn setup Ubuntu 22.04 theo từng bước, kiểm tra RAM/CPU/GPU và yêu cầu tài nguyên.
4. `.env.example` đầy đủ, không chứa secret.
5. Lệnh cài Ollama và tải model; lệnh chuẩn bị Kokoro/voice theo từng ngôn ngữ; lệnh tải embedding/reranker.
6. Lệnh build/update Chroma index và pre-generate narration audio.
7. Lệnh chạy trực tiếp/offline và kiểm tra từng service.
8. Các bài unit/integration tests và kết quả chạy thật.
9. Bảng benchmark RAG so với baseline.
10. Giới hạn đã biết, đặc biệt tiếng Việt Kokoro, tài nguyên máy và phát audio offline.
11. File Markdown mô tả kiến trúc, API, cách vận hành và cách xử lý lỗi.
12. Commit hash tương ứng các giai đoạn đã commit; chưa push nếu người dùng chưa yêu cầu.

## 12. Thứ tự triển khai — TUÂN THỦ

1. Khảo sát repository, cấu hình, tài nguyên máy và baseline.
2. Ollama Local hoạt động qua RAG cũ; test trước khi chuyển tiếp.
3. Kokoro/engine offline có chứng minh đủ ngôn ngữ khả dụng; cache và fallback; test.
4. E5-small + ChromaDB persistent; rebuild/restart test.
5. BM25 + Dense + RRF; test và đo.
6. Reranker có thể bật/tắt; test và đo.
7. Context Manager + frontend context; test theo hành trình tham quan.
8. Nút phát câu trả lời chatbot bằng TTS; test một bộ quản lý audio.
9. Chạy đồng thời toàn bộ hệ thống, test offline sau khi ngắt mạng.
10. Benchmark, sửa regression, cập nhật README và tài liệu.

**Yêu cầu quan trọng:** Đừng bỏ qua triển khai để chỉ tạo tài liệu. Nếu có vấn đề thực tế (không đủ RAM, checkpoint tiếng Việt không phù hợp, thiếu quyền cài đặt hoặc mạng không cho tải model), hãy hoàn thành tối đa phần có thể, ghi rõ blocker và cách tiếp tục. Không tự tuyên bố tính năng đã hoạt động nếu chưa kiểm chứng.

## 13. Phản hồi của Codex sau mỗi giai đoạn

Dùng cấu trúc ngắn gọn:

```text
GIAI ĐOẠN: ...
ĐÃ SỬA: [files]
ĐÃ TEST: [commands/results]
CHƯA TEST/BLOCKER: ...
CẤU HÌNH/LỆNH CHẠY: ...
COMMIT: ... hoặc chưa commit
BƯỚC TIẾP THEO: ...
```

Bắt đầu từ **Giai đoạn 0**. Sau đó tiến hành thực thi theo thứ tự, sửa lỗi phát hiện được, và ưu tiên bản chạy được trong môi trường phần cứng hiện tại.
