# Thuyết minh bảo tàng Vĩ tuyến 17

## Chạy trên Ubuntu 22.04

Ứng dụng dùng Vite tại `frontend/` và FastAPI tại `museum-guide/backend/`. Chat chạy Ollama cục bộ. Piper đọc tiếng Việt, Anh và Trung. Chỉ bước chuẩn bị cần Internet.

1. Kiểm tra máy và công cụ.

   ```bash
   lscpu
   free -h
   df -h .
   lspci | grep -Ei 'VGA|3D|display'
   nvidia-smi
   python3 --version
   node --version
   ```

   Cần Git, curl, Python ≥ 3.10 có `venv` và Node.js ≥ 18 có npm. Nếu thiếu gói nền trên Ubuntu, dùng `sudo apt install git curl python3-venv` và cài Node.js theo trình quản lý phiên bản đang dùng. Máy kiểm thử dùng Ryzen 5 7535HS với 12 luồng, RAM 14 GiB khả dụng cho hệ điều hành, Python 3.12 và inference CPU. Dự trù ít nhất 6 GB đĩa cho môi trường, model và cache. RAM 16 GB phù hợp với bộ model đã kiểm thử. Trên máy hạn chế RAM có thể chọn `qwen2.5:1.5b` và tắt reranker.

2. Dùng bản Ollama đã cài nếu `ollama list` chạy được. Khi chưa có, dùng trình cài Linux chính thức. Chỉ một tiến trình Ollama được dùng trên cổng 11434. `run.sh` nhận cả `~/.local/bin/ollama` và đặt `OLLAMA_NO_CLOUD=1` nếu nó tự khởi động Ollama. Với dịch vụ Ollama sẵn có, có thể bật tùy chọn này trong cấu hình dịch vụ rồi khởi động lại theo hướng dẫn chính thức. [Hướng dẫn Ollama cho Linux và chế độ local-only](https://docs.ollama.com/faq)

   ```bash
   curl -fsSL https://ollama.com/install.sh -o /tmp/ollama-install.sh
   sh /tmp/ollama-install.sh
   ollama list
   curl -fsS http://127.0.0.1:11434/api/tags
   ```

3. Nếu chưa có `.env`, có thể sao chép cấu hình mẫu. Với `.env` cũ, cập nhật `OLLAMA_HOST=http://127.0.0.1:11434`, `OLLAMA_MODEL=qwen2.5:3b`, `TTS_PROVIDER=piper` và `EMBEDDING_BACKEND=onnx`. Các tham số còn lại có mặc định trong backend. [Cấu hình mẫu](museum-guide/backend/.env.example)

   ```bash
   cp -n museum-guide/backend/.env.example museum-guide/backend/.env
   ./run.sh setup-online
   # Thêm bộ reranker tùy chọn trong quá trình chuẩn bị
   ./run.sh setup-online --reranker
   ```

   Lệnh này cài thư viện, tải Qwen, ba giọng Piper, ONNX E5, tokenizer và tùy chọn ONNX BGE, rồi đồng bộ Chroma từ SQLite. Từng bước có thể chạy lại. Kho chỉ upsert đoạn mới hoặc thay đổi và xóa ID đã bỏ. Phần cài đặt có thể giới hạn ở thư viện bằng `./run.sh --setup`.

4. Chạy offline và kiểm tra từng dịch vụ.

   ```bash
   ./run.sh check
   ./run.sh run-offline
   # Khi các cổng mặc định đang có ứng dụng khác
   MG_PORT=9077 WEB_PORT=5180 ./run.sh run-offline
   ```

   Mở `http://127.0.0.1:5173` với cổng mặc định. Bấm Ctrl+C để dừng tiến trình do script khởi động. Sau khi sửa `.env`, khởi động lại backend. Vite chuyển `/mg/*` sang FastAPI cổng 8077. Khi dùng cổng khác, truyền cùng `MG_PORT` vào các lệnh vận hành liên quan.

   ```bash
   curl -fsS http://127.0.0.1:8077/api/health
   curl -fsS http://127.0.0.1:8077/api/chat \
     -H 'Content-Type: application/json' \
     -d '{"message":"Hiện vật này có ý nghĩa gì?","language":"vi","session_id":"local-demo","context":{"zone_id":"museum","topic_id":"topic-1","item_id":"hiep-dinh"}}'
   curl -fsS http://127.0.0.1:8077/api/narration/generate \
     -H 'Content-Type: application/json' \
     -d '{"text":"Cầu Hiền Lương bắc qua sông Bến Hải.","language":"vi"}'
   ```

## Vé demo, tài khoản và biên tập

Trên bản đồ, mở **Vé và tài khoản**. Khách có thể đăng ký, đặt ngày và số người, mô phỏng thanh toán rồi tải vé QR. Giá là dữ liệu demo. Vé nhóm có hiệu lực vào ngày đã đặt và được ghi nhận vào cửa một lần.

Tạo Admin bằng lệnh vận hành local. Lệnh yêu cầu nhập mật khẩu hai lần trong terminal và lưu tài khoản trong SQLite runtime hiện có.

```bash
cd museum-guide/backend
../../.venv/bin/python -m app.account_admin admin@example.invalid
```

Đăng nhập tài khoản này để mở **Quản trị**. Admin có thể kiểm tra mã QR qua ảnh, ghi nhận vào cửa, xem thống kê và biên tập mục bổ sung cho năm khu. Nội dung lịch sử và hiện vật xuất bản trích từ đoạn tư liệu đã xác minh. Kho gốc tiếp tục được cập nhật theo quy trình nhập và duyệt riêng. [Báo cáo hoàn thiện dự án](PROJECT_COMPLETION_REPORT.md)

## Model giọng đọc

Piper chạy trong FastAPI và giữ model đã nạp theo từng giọng. `setup-online` chuẩn bị `vi_VN-vais1000-medium`, `en_US-lessac-medium` và `zh_CN-huayan-medium`. Ba giọng trả PCM WAV 22.050 Hz. Dự án Piper dùng GPL-3.0. Model card ghi bộ dữ liệu VAIS1000 theo CC BY 4.0, Lessac theo điều khoản của Blizzard Challenge và bộ dữ liệu HuaYan chưa xác định giấy phép. Nếu phân phối giọng hoặc dùng ngoài phạm vi kiểm thử, xem điều khoản từng nguồn. [Piper](https://github.com/OHF-Voice/piper1-gpl) · [VAIS1000](https://huggingface.co/rhasspy/piper-voices/blob/v1.0.0/vi/vi_VN/vais1000/medium/MODEL_CARD) · [Lessac](https://huggingface.co/rhasspy/piper-voices/blob/v1.0.0/en/en_US/lessac/medium/MODEL_CARD) · [HuaYan](https://huggingface.co/rhasspy/piper-voices/blob/v1.0.0/zh/zh_CN/huayan/medium/MODEL_CARD)

Kokoro-82M có trọng số Apache 2.0 và có giọng tiếng Anh, tiếng Quan thoại. Cấu hình `TTS_PROVIDER=kokoro` dùng `af_sarah` cho Anh, `zf_xiaobei` cho Trung và giữ Piper cho Việt. Adapter HTTP đã kiểm thử với phản hồi giả lập. Máy kiểm thử chạy Piper cho cả ba ngôn ngữ. Có thể chuẩn bị server Kokoro-FastAPI CPU trên máy có Docker bằng các lệnh sau. Kiểm tra `/v1/audio/speech` cho từng giọng trước khi sử dụng. [Model card Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) · [Cấu hình Kokoro-FastAPI](https://github.com/remsky/Kokoro-FastAPI/blob/master/docs/configuration.md)

```bash
# Khi còn Internet
docker pull ghcr.io/remsky/kokoro-fastapi-cpu:latest
# Dùng ảnh đã tải khi chạy offline
docker run --pull never --rm -p 127.0.0.1:8880:8880 ghcr.io/remsky/kokoro-fastapi-cpu:latest
curl -fsS http://127.0.0.1:8880/health
```

`run.sh` ép chế độ offline. Giao diện dùng giọng cục bộ của trình duyệt khi dịch vụ giọng lỗi và trình duyệt có giọng phù hợp. Micro chat cần tính năng nhận dạng cục bộ và gói ngôn ngữ tương ứng của trình duyệt. ElevenLabs là tùy chọn riêng khi trực tiếp chạy FastAPI với `OFFLINE_MODE=false`, `TTS_PROVIDER=elevenlabs` và khóa người quản trị cung cấp.

## Kiến trúc và API

Trước nâng cấp, SQLite cấp dữ liệu cho BM25 + TF-IDF ký tự. Luồng sinh trả lời và thuyết minh chủ yếu dựa vào Ollama Cloud và ElevenLabs, với cấu hình Ollama cục bộ có sẵn.

1. **Dữ liệu.** SQLite lưu `chunk_id`, `source_id`, chương/trang in, ngôn ngữ, ảnh và trạng thái kiểm chứng. `zones.json` cung cấp ID điểm xem và liên kết nguồn. Hội thoại mới và chỉ mục âm thanh lưu riêng trong `museum-guide/data/runtime/state.db`.
2. **Embedding.** `multilingual-e5-small` chạy ONNX với tiền tố `passage:` và `query:`. Chroma chứa vector, ID và metadata, đối chiếu phiên bản model và dấu vân tay kho trước khi phục vụ. Dữ liệu nguồn vẫn đọc từ SQLite. [E5 multilingual small](https://huggingface.co/intfloat/multilingual-e5-small)
3. **Truy xuất.** BM25 và TF-IDF giữ điểm từ khóa. Chế độ `hybrid` thêm kết quả ngữ nghĩa bằng RRF. Có thể chọn `sparse`, `dense` hoặc `hybrid`. Khi Chroma/E5 lỗi, dùng lexical.
4. **Rerank và ngữ cảnh.** BGE reranker ONNX tùy chọn xếp lại ứng viên, có giới hạn thời gian và giữ ghi chú đối chiếu. Context Manager xác thực quan hệ khu vực/chủ đề/hiện vật, ưu tiên nguồn liên quan khi khách hỏi về điểm đang xem và cho phép tìm trong toàn kho. Câu hỏi kiểu “hiện vật này” cần ít nhất một trích dẫn gắn với hiện vật đó. [BGE reranker](https://huggingface.co/BAAI/bge-reranker-v2-m3)
5. **Sinh và kiểm tra trả lời.** Ollama xác nhận trọng số model cục bộ rồi sinh JSON. Backend kiểm tra nhãn nguồn, nhãn ảnh, năm và tình trạng thiếu bằng chứng. Khi model lỗi, giao diện hiển thị trích đoạn đã truy xuất. Ảnh nối theo metadata và quan hệ ID.

- `POST /api/chat` giữ request cũ `message`, `language`, `session_id` và thêm `context` tùy chọn chứa `zone_id`, `topic_id`, `item_id`. ID sai quan hệ được bỏ qua. Lịch sử theo phiên và điểm xem, tối đa 6 tin nhắn đưa vào prompt. Response giữ `answer`, `sources`, `images`, `mode`, `confidence` và `insufficient_evidence`. `Server-Timing` có thời gian truy xuất, rerank, LLM và tổng.
- `POST /api/narration/generate` nhận `text`, `language`, `voice_id` tùy chọn. Trả `audio_id`, `audio_url`, `provider` và `cached`. Nhãn như `[S1]` được bỏ khỏi văn bản đọc. `GET /api/narration/{audio_id}` trả WAV hoặc MP3 tương ứng với cache. Trình phát dùng chung cho thuyết minh và nút **Nghe câu trả lời**.
- `GET /api/health` báo thành phần đã nạp vào FastAPI. `GET /api/search?q=...` kiểm tra truy xuất và tìm nguồn mà không gọi model sinh câu trả lời.

## Cập nhật và xử lý lỗi

```bash
# Khi đã dừng FastAPI và kho SQLite có thay đổi
./run.sh build-index
# Khi FastAPI đang chạy
./run.sh precompute-audio
./run.sh precompute-audio --zone museum --languages vi en zh
./run.sh run-tests
(cd frontend && npm run build)
```

| Triệu chứng | Cách kiểm tra |
| --- | --- |
| Ollama không khả dụng hoặc thiếu model | `curl -fsS http://127.0.0.1:11434/api/tags`. Khi online chạy `ollama pull qwen2.5:3b`. Chat còn trích đoạn từ SQLite nếu có bằng chứng. |
| `dense_ready=false` | Kiểm tra `EMBEDDING_BACKEND=onnx`, vị trí model và Chroma. Chạy `./run.sh build-index` khi backend đã dừng. |
| Reranker không nạp | Chuẩn bị `setup-online --reranker`, rồi đặt `RAG_RERANK_ENABLED=true` nếu muốn dùng. Khi lỗi, kết quả giữ thứ hạng truy xuất. |
| Thiếu giọng, hoặc Kokoro chưa chạy | `./run.sh check` kiểm tra từng ngôn ngữ. Chạy lại bước chuẩn bị khi online hoặc chọn Piper. Thư viện tư liệu và chatbot vẫn sử dụng được. |
| Cổng 8077 hoặc 5173 bận | Dừng instance cũ do bạn quản lý hoặc đổi `MG_PORT` và `WEB_PORT`. Script dùng lại Ollama hiện có. |

Model, Chroma, cache âm thanh, thumbnail, `.env` và DB runtime được Git bỏ qua. `./run.sh --build` đồng bộ chỉ mục từ SQLite hiện có rồi chạy ứng dụng. `backend/` và `museum-guide/frontend/` là các ứng dụng cũ có lệnh khởi động riêng.

Để nhập PDF, DOCX, TXT, Markdown hoặc JSON vào kho đang dùng, xem [Hướng dẫn Import Knowledge Base trên Ubuntu](KNOWLEDGE_IMPORT_GUIDE.md). CLI hỗ trợ kiểm tra trước, nạp tăng dần, sao lưu, kiểm duyệt, đồng bộ Chroma và hoàn tác.

## Đo kiểm trên máy triển khai

Cùng 60 câu trong `museum-guide/tests/evaluation/rag_test_dataset.json`, gồm 49 câu có đáp án và 11 câu ngoài nguồn. Tỷ lệ từ chối trong bảng đo cổng bằng chứng của retrieval. Reranker để tắt mặc định do chi phí trên CPU.

| Chế độ | Recall@5 | Hit@5 | MRR | Từ chối đúng ngoài nguồn | Trung vị / p95 truy xuất |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline BM25 + TF-IDF | 0,787 | 0,837 | 0,609 | 54,5% | 7,65 ms trung bình / 11,33 ms |
| Sparse sau nâng cấp | 0,787 | 0,837 | 0,609 | 54,5% | 7,23 / 10,32 ms |
| Dense E5 + Chroma | 0,629 | 0,694 | 0,562 | 63,6% | 14,37 / 18,99 ms |
| Hybrid | 0,767 | 0,837 | 0,619 | 63,6% | 15,84 / 21,52 ms |
| Hybrid + BGE | 0,832 | 0,898 | 0,655 | 54,5% | 6.286 / 8.042 ms |

Lần dựng Chroma đầu tiên ghi 683 đoạn trong khoảng 65 giây. Lần chạy lại và lần nạp qua tiến trình khác giữ đủ 683 đoạn với 0 upsert. Đánh giá reranker riêng cho thấy trung vị 6.272 ms và p95 8.019 ms.

Baseline có 117/118 test backend đạt và 11/11 test frontend đạt. Test backend còn lại khi đó coi sự tồn tại của `.env` cục bộ là lỗi. Test sau nâng cấp kiểm tra các tệp có thể vào Git. Bản triển khai đạt 129/129 test backend, 13/13 test frontend và build TypeScript/Vite thành công.

Kiểm thử offline dùng Linux network namespace chỉ có loopback. Chromium kiểm tra trang chủ, 5 khu, 4 chủ đề, ảnh, nguồn và bố cục 390 px. Câu hỏi trỏ vào tủ Hiệp định trả nguồn `DOC001` qua Ollama thật trong 30,9 giây và trình duyệt giải mã được WAV câu trả lời. Câu hỏi World Cup được từ chối. Piper tạo mẫu ngắn tiếng Việt, Anh và Trung trong 0,41–0,43 giây mỗi mẫu, cache hit trong 2,98–3,91 ms. Phép đo xác nhận định dạng, thời lượng và phát qua trình duyệt. Độ tự nhiên, phát âm tên riêng và giọng vùng miền chưa có đánh giá nghe mù.

Mẫu đo chatbot thật gồm 8 câu vi/en/zh trong cùng bộ câu hỏi, 5 câu có đáp án và 3 câu ngoài nguồn. Hệ thống xử lý từ chối đúng 8/8, gồm từ chối 3/3 câu ngoài nguồn. Tỷ lệ nguồn trùng trang hoặc chunk kỳ vọng là 73,3%. Mọi nhãn nguồn trả về đều hợp lệ trong context. Truy xuất trung vị/p95 là 17,86/24,89 ms, thời gian LLM của 6 lượt gọi là 15,63/33,55 giây, tổng API là 14,53/33,62 giây. Khi Piper tạo WAV đồng thời với chat, FastAPI dùng khoảng 1,17 GiB RSS. Ollama báo model khoảng 2,25 GiB và 0 byte VRAM. Mẫu nhỏ này dùng để đo vận hành. Việc chấm tính đúng đắn của từng mệnh đề cần đánh giá riêng.

Đã tạo trước 141 bản WAV cho 5 khu, gồm 47 nội dung mỗi ngôn ngữ. Lượt chạy lại riêng Nhà trưng bày lấy đủ 60 bản từ cache. Thư mục cache trên máy kiểm thử khoảng 182 MiB.

```bash
.venv/bin/python museum-guide/scripts/run_retrieval_eval.py --mode hybrid --out /tmp/vi-tuyen-hybrid.json
.venv/bin/python museum-guide/scripts/run_retrieval_eval.py --mode hybrid --rerank --out /tmp/vi-tuyen-rerank.json
.venv/bin/python museum-guide/scripts/run_llm_eval.py --base http://127.0.0.1:8077 --limit 10
```

## Tệp triển khai

- `run.sh`, `museum-guide/backend/.env.example`, `requirements.txt`, `app/config.py` và `app/offline.py` quản lý cấu hình, tải model, làm chỉ mục và tạo trước thuyết minh.
- `embedding_service.py`, `retrieval_service.py`, `context_builder.py`, `rag_service.py` và `llm_service.py` thực thi RAG 5 khối. `visit_context.py`, `schemas/__init__.py` và `api/chat.py` xác thực điểm xem, giữ phiên và phục vụ chat.
- `tts_service.py`, `narration_service.py`, `api/narration.py`, `api/health.py`, `database/` và `app/main.py` tích hợp dịch vụ giọng đọc, cache, DB runtime và chẩn đoán.
- `frontend/src/` dùng điểm xem thực, gửi context, hủy chat cũ, nghe câu trả lời và hiển thị tình trạng nguồn. Test mở rộng trong hai bộ test hiện có. Hai script đánh giá giữ trong `museum-guide/scripts/`.

## Nối với kho tư liệu museum-guide (cập nhật 06/11/2026)

Giao diện bản đồ giữ nguyên; nội dung các khu vực, ảnh tư liệu và chatbot nay lấy từ backend **museum-guide** (kho tư liệu có trích trang sách/bài viết, chatbot RAG). Vite chuyển tiếp `/mg/*` tới `http://127.0.0.1:8077` (đổi bằng biến `MG_API`).

```bash
# 1) backend museum-guide
cd museum-guide/backend && uvicorn app.main:app --port 8077
# 2) giao diện này
cd frontend && npm run dev        # hoặc: MG_API=http://host:port npm run dev
```

| Bấm trên bản đồ | Hiển thị | API museum-guide |
|---|---|---|
| Cầu Hiền Lương | Câu chuyện cây cầu (4 mẩu chuyện), dòng thời gian 10 mốc, 13 ảnh | `GET /api/zones/bridge` |
| Nhà trưng bày | Gian trưng bày số: ảnh trong khung, panel thuyết minh + nguồn + thanh đọc, dải 56 hiện vật chia 5 nhóm | `GET /api/exhibits` |
| Kỳ đài (lá cờ) | Chọi cờ, may cờ, Mẹ Vĩnh Linh vá cờ, đêm cột cờ gãy; dòng thời gian cột cờ | `GET /api/zones/flag` |
| Tượng đài, Nhà liên hợp | Ảnh khu vực + lịch sử hình thành (nguồn web + sách) | `GET /api/zones/monument`, `/union` |
| Ô hỏi đáp | Chatbot RAG có trích nguồn và ảnh | `POST /api/chat` |

Hiệu ứng: bấm ghim trên bản đồ → bản đồ phóng to vào đúng ghim rồi mờ sang khu vực (0,9 s); quay lại → thu nhỏ về toàn cảnh. Ảnh nền chuyển động chậm (Ken Burns); đổi hiện vật thì khung ảnh và chữ chuyển dần. Tôn trọng `prefers-reduced-motion`. Mã mới: `src/mg.ts`, `src/Zones.tsx`, `src/Narration.tsx`, `src/zones.css`. Backend mẫu (`backend/`) không còn được giao diện dùng.

Lưu ý: ảnh Tượng đài/Nhà liên hợp là ảnh có sẵn trong repo (chưa rõ nguồn gốc); thanh đọc dùng giọng của trình duyệt, thời lượng là ước tính.

## Thêm tư liệu

Mỗi tài liệu JSON cần `id`, `title`, `content`. Gán `zone_id` bằng `bridge`, `museum`, `flag`, `monument` hoặc `union`; dùng `null` cho tư liệu tổng quan (chỉ tìm được khi không lọc địa điểm). Có thể thêm `source` và `category` để ghi nguồn và phân loại. Ví dụ lưu nội dung sau vào `tai-lieu.json`:

```json
{
  "id": "cau-hien-luong-nguon-1",
  "zone_id": "bridge",
  "title": "Cầu Hiền Lương",
  "content": "Nội dung tư liệu đã được kiểm chứng...",
  "source": "Tên tài liệu hoặc đường dẫn nguồn",
  "category": "Di tích"
}
```

Nhập một tài liệu hoặc một mảng tài liệu bằng lệnh:

```bash
python3 backend/manage.py import tai-lieu.json
python3 backend/manage.py list
```

Có thể thêm trực tiếp qua API:

```bash
curl -X POST http://127.0.0.1:8000/api/documents \
  -H 'Content-Type: application/json' \
  -d '{"id":"vi-du","zone_id":"bridge","title":"Tư liệu mới","content":"Nội dung cần tra cứu","source":"Nguồn tư liệu"}'
```

API còn có `GET /api/health`, `GET /api/documents`, `GET /api/search?q=...` và `POST /api/chat` với body `{"question":"..."}`.

Khi đang khám phá một điểm đến, giao diện gửi thêm `zone_id` (`bridge`, `museum`, `flag`, `monument` hoặc `union`) để câu trả lời chỉ lấy tư liệu của địa điểm đó. API tìm kiếm cũng nhận `zone_id` tùy chọn.

## Hiệu ứng camera khi chọn địa điểm

Bấm thẻ hoặc ghim trên bản đồ để zoom tới địa điểm trong 900 ms, sau đó mở trang chi tiết với hiệu ứng hiện dần. Nút **Bản đồ** và Back của trình duyệt đưa về bản đồ đang zoom ở địa điểm vừa xem rồi thu nhỏ về toàn cảnh. Forward khôi phục địa điểm trong URL; liên kết trực tiếp `#bridge`, `#museum`, `#flag`, `#monument`, `#union` vẫn mở được.

Cấu hình `href` và `camera: { x, y, zoom }` của từng địa điểm nằm trong `frontend/src/data.ts`; `x`, `y` là phần trăm trên ảnh gốc. Thời lượng, easing và thời gian hiện trang chi tiết nằm trong `CAMERA_MOTION` tại `frontend/src/useZoneNavigation.ts`. Component `MapCamera.tsx` tính tọa độ theo kích thước ảnh thực, `object-fit` và `object-position`, kể cả phần ảnh bị cắt trên điện thoại. Hiệu ứng dùng CSS transform/opacity, không thêm thư viện.

Khi chuyển cảnh, giao diện khóa thao tác lặp; đổi URL hoặc unmount hủy timer và animation frame còn chờ. Thao tác bàn phím dùng các nút HTML hiện có; sau khi quay về, focus trở lại thẻ địa điểm. Nếu bật `prefers-reduced-motion`, giao diện chuyển nội dung ngay và không chạy zoom.

## Tư liệu theo địa điểm

`GET /api/narration?zone_id=bridge` là API dữ liệu văn bản có sẵn, trả toàn bộ tư liệu thuộc địa điểm. Giao diện hiển thị `content` và nguồn để đọc, không chuyển văn bản thành giọng nói. Tài liệu có `id` trùng địa điểm được ưu tiên làm phần giới thiệu; những tài liệu khác có thể mở trong Mô tả tổng quan. Chat tìm trên các đoạn từ cùng kho tư liệu.

Khi chưa có tư liệu hoặc mất kết nối, giao diện thông báo và cho phép **Tải lại tư liệu**. Chuyển địa điểm hoặc về bản đồ sẽ hủy yêu cầu cũ và xóa trạng thái chat của địa điểm trước. Dữ liệu cũ chưa gán `zone_id` vẫn được giữ; có thể nhập lại với địa điểm rõ ràng bằng API hoặc CLI.

## Cách tìm kiếm hoạt động

`backend/vector_store.py` chia tài liệu dài thành đoạn, tạo vector từ từ tiếng Việt và cụm ký tự, rồi lưu vector cùng đoạn văn trong `backend/data/knowledge.sqlite3`. Khi tìm kiếm, backend tính độ tương đồng cosine và trả về đoạn phù hợp cùng nguồn. Phương pháp này chạy hoàn toàn ngoại tuyến và phù hợp bản demo; nó ưu tiên sự trùng khớp từ ngữ, chưa hiểu ngữ nghĩa sâu như mô hình embedding chuyên dụng. Câu trả lời là trích nội dung tìm được, chưa có mô hình ngôn ngữ sinh câu trả lời.

Dữ liệu mẫu ở `backend/data/seed.json` được tạo từ nội dung giao diện trước đó và **chưa được kiểm duyệt lịch sử**. Hãy thay bằng tư liệu có nguồn đáng tin cậy trước khi sử dụng công khai. Tệp SQLite được bỏ qua trong Git; chạy `seed` để tạo lại ở máy khác.

## Kiểm tra

```bash
python3 -m unittest discover -s backend/tests -v
cd frontend
npm run build
```

## Giao diện hiện có

- Màn hình chính đặt Nhà trưng bày ở tiền cảnh bên trái đường chính, đối diện khu Kỳ đài theo bố cục ảnh tham khảo. Hướng dẫn viên nằm ngay dưới logo; thanh công cụ và năm điểm tham quan vẫn dùng được.
- Các khu vực dùng nền ảnh toàn màn hình, cùng các widget chat, Hình ảnh và Mô tả tổng quan. Nội dung chi tiết chỉ mở khi chọn widget.
- Nhân vật hướng dẫn vẫn hiển thị; ứng dụng không phát lời thuyết trình, MP3 hoặc giọng tổng hợp.
- Ô chat tra cứu backend theo địa điểm và hiển thị nguồn tư liệu.
- Thư viện ảnh hiển thị ảnh tư liệu từ API museum-guide.
- Điều khiển toàn màn hình, tiếng Việt, chia sẻ, sao chép liên kết và quay về bản đồ.

Thanh công cụ có bốn nút: Màn hình thường/Toàn màn hình, Tiếng Việt, Chia sẻ và Sao chép liên kết. Biểu tượng cập nhật theo trạng thái; Esc đồng bộ lại nút toàn màn hình. Micro trong chat chỉ dùng để nhập câu hỏi bằng tiếng Việt, không phát lời thuyết trình.

Liên kết chia sẻ tới từng điểm đến sử dụng `#bridge`, `#museum`, `#flag`, `#monument` hoặc `#union`.

Ảnh trang chủ hiện tại là `frontend/public/home-map-clean-toolbar.png` (1672×941). Các khung địa điểm và ghim vẽ sẵn đã được xóa khỏi ảnh để thay bằng năm nút HTML thống nhất: ảnh thu nhỏ, tên, mô tả ngắn và mũi tên. Ghim vàng nhấn được nằm tại công trình tương ứng. Vị trí ghim dùng `hotspot` trong `frontend/src/data.ts`; vị trí thẻ nằm trong `frontend/src/style.css`. Nút Cầu Hiền Lương nằm bên trái, thấp hơn icon ghim một chút, dùng cùng kích thước, chữ và bố cục với các thẻ địa điểm khác. Nút Nhà trưng bày nằm góc dưới bên trái bản đồ; công trình được thu nhỏ khoảng 15–18% để thoáng hơn. Ghim và camera Nhà trưng bày cùng tọa độ `x: 13.2, y: 60.5`; nhân vật đứng dưới logo ở `top: 12.6%`.

Nhà liên hiệp có đường dẫn `#union`, bộ lọc tư liệu `zone_id=union` và dùng chung nhân vật chú bộ đội của màn hình chính. Ảnh do bạn cung cấp tại `frontend/public/union-reference.png` được dùng cho ảnh thu nhỏ của nút và nền trang chi tiết. Thư viện ảnh lấy tư liệu từ API. Chưa có tư liệu riêng cho điểm này; có thể nhập bằng API hoặc CLI như các điểm khác.

Ảnh được chỉnh bằng image_gen tích hợp; prompt chỉnh khung địa điểm lưu tại `assets/reference/home-map-landmarks-prompt.txt`. Sân khấu mái xanh ở tiền cảnh đã được xóa, thay bằng sân lát gạch và cảnh quan liền mạch; prompt lưu tại `assets/reference/home-map-no-stage-prompt.txt`. Bãi đỗ xe cạnh Nhà trưng bày đã được xóa và nối lại bằng thảm cỏ, lối đi; prompt lưu tại `assets/reference/home-map-no-parking-prompt.txt`. Bản `home-map-sharp.png` đã được làm rõ chi tiết bằng image_gen; prompt tại `assets/reference/home-map-sharp-prompt.txt`. Một bản đồ trước đây được chỉnh bằng image_gen tích hợp để chuyển Nhà trưng bày sang vị trí tiền cảnh bên trái, đồng thời nối lại cảnh quan ở vị trí cũ. Prompt tại `assets/reference/home-map-museum-relocated-prompt.txt`; ảnh vị trí thực tế bạn cung cấp lưu tại `assets/reference/museum-location-aerial-reference.png`. Nhà trưng bày trong bản mới được xoay song song đường chính, mặt tiền hướng ra đường. Sân lát hình chữ nhật, lối đi thẳng chính giữa và hai mảng cỏ hai bên được vẽ theo `assets/reference/museum-forecourt-reference.png`; prompt hai bước tại `assets/reference/home-map-museum-parallel-prompts.txt`. Bản `home-map-museum-compact.png` thu nhỏ riêng công trình Nhà trưng bày, giữ hướng song song đường và bố cục sân; prompt tại `assets/reference/home-map-museum-compact-prompt.txt`. Bản đồ trước đây được chỉnh bằng imagegen để xóa hàng rào trước Nhà trưng bày, nối sân ra vỉa hè và làm rõ chi tiết; prompt tại `assets/reference/home-map-open-forecourt-sharp-prompt.txt`. Kích thước ảnh thực vẫn là 1672×941. Trang chủ bỏ bộ lọc tăng tương phản và bão hòa màu. Prompt và ảnh tham khảo của các lần chỉnh sửa được lưu trong `assets/reference/`.

## Không gian Nhà trưng bày

`#museum` sử dụng nguyên ảnh giao diện bạn cung cấp tại `frontend/public/museum/exhibition-room-topics.png`. Có thể bấm vào icon vị trí của bốn chủ đề hoặc bốn thẻ hành trình phía dưới:

1. Hiệp định Giơ-ne-vơ và giới tuyến tạm thời (1954): `#museum/topic-1`.
2. Vĩnh Linh, lũy thép nơi tuyến đầu: `#museum/topic-2`.
3. Khát vọng thống nhất của đồng bào bờ Nam: `#museum/topic-3`.
4. Ngày chiến thắng và hồi sinh: `#museum/topic-4`.

Ba hiện vật mở riêng gồm **Mẹ Vĩnh Linh và cờ** (`#museum/mother-and-flag`), **Loa phát thanh** (`#museum/loudspeaker`) và **Ngôi sao** (`#museum/bronze-star`). Các vùng bấm dùng tọa độ theo ảnh, co giãn cùng ảnh để không lệch khi đổi kích thước cửa sổ. Hover và focus bàn phím chỉ làm sáng vòng tròn nhỏ quanh icon vị trí. Trên điện thoại, các thẻ chủ đề hiện thành danh sách có chữ và có thể cuộn; nút **Mở lộ trình tham quan** liệt kê đủ bảy mục.

Trang chi tiết phóng tới đúng khu vực trong ảnh; các chủ đề mở sẵn mô tả. **Về Nhà trưng bày**, Back/Forward và tải lại URL giữ đúng trang. Nút **Hình ảnh tư liệu**, chat, thanh công cụ và **Về bản đồ** vẫn hoạt động. Nhân vật trong ảnh vẫn được giữ; các trang chi tiết dùng chung ảnh nhân vật hướng dẫn, không có thao tác phát lời nói. Mô tả theo bố cục ảnh minh họa, còn tư liệu backend giữ nguyên nội dung và nguồn.

`frontend/src/museumExhibits.ts` chứa bảy mục, nội dung và các vùng ảnh. `MuseumExhibition.tsx` kết hợp với `DestinationScene.tsx` để dùng chung dialog ảnh và mô tả. Các ảnh nền và ảnh tham khảo cũ vẫn được lưu trong `frontend/public/museum/` và `assets/reference/`.

## Nhân vật hướng dẫn

`NarratorWidget.tsx` giữ nguyên ảnh chú bộ đội tại `/soldier-guide-present.png`: trang chủ đặt ngay dưới logo, các trang địa điểm và hiện vật đặt ở tiền cảnh. Nhà trưng bày giữ nhân vật có sẵn trong ảnh nền bạn cung cấp. Nhân vật chỉ hiển thị hình ảnh, không có nút nghe, chuyển động miệng theo âm thanh, phát MP3 hay giọng đọc tự động. Các tệp âm thanh và ảnh nhân vật cũ vẫn được lưu làm tài nguyên gốc, không được ứng dụng tải hoặc phát.

## Responsive và adaptive UI

Các quy tắc trong `frontend/src/responsive.css` và `destination-scene.css` điều chỉnh bố cục bằng CSS media queries, không tải lại trang hoặc đặt lại trạng thái khi đổi kích thước:

- Màn hình rộng giữ bố cục ảnh nền cũ với các vùng chạm tương ứng trên nhãn và thanh công cụ.
- Khi chiều rộng ≤ 1100px, tỷ lệ màn hình ≤ 4:3 hoặc chiều cao ≤ 600px, trang chủ chuyển sang bố cục cuộn với bản đồ tổng quan, thẻ chọn địa điểm, công cụ có nhãn và khung chat hiển thị đầy đủ. Bản đồ tổng quan dùng để xem; chọn địa điểm bằng các thẻ bên dưới.
- Thẻ địa điểm ở trang chủ dùng hai cột trên tablet và một cột khi chiều rộng ≤ 600px. Các khu vực và hiện vật dùng khung `100dvh`; nền giữ tỷ lệ gốc, nhân vật đứng ở tiền cảnh và ba widget gọn ở bên dưới. Ở chiều rộng ≤ 760px, ô chat lên một hàng riêng, Hình ảnh và Mô tả tổng quan chia hàng bên dưới. Màn hình ngang thấp thu gọn nhân vật. Nội dung widget cuộn bên trong dialog, không gây tràn trang.
- Nút thao tác trên bố cục nhỏ có vùng chạm tối thiểu 44px; ô nhập dùng cỡ chữ 16px. Giao diện có khoảng đệm safe area và tắt hiệu ứng khi thiết bị bật giảm chuyển động.

Khi thay đổi giao diện, kiểm tra cả trang chủ và trang địa điểm ở 320×740, 390×844, 768×1024, 1024×768, 1440×900, 1920×1080 và 844×390. Kiểm tra chọn địa điểm, thanh công cụ, tư liệu và chat; không được có cuộn ngang toàn trang.

Các cảnh 3D là hình minh họa, không phải ảnh tư liệu lịch sử hay mô hình 3D có thể xoay. Ảnh Wikimedia Commons trong thư viện ghi tên tác giả, nguồn và giấy phép CC BY-SA 3.0 ngay dưới ảnh.


## Lịch sử phiên bản Nhà trưng bày số ngày 08/11/2026

**Nhà trưng bày** (`frontend/src/Hall.tsx`, `hall.css`)
- Toàn cảnh phòng (`public/museum-hall.webp`) có 15 hiện vật bấm được (ghim phát sáng + nhãn), dải thẻ hiện vật ở đáy, nút *Hình ảnh tư liệu* và *Câu chuyện lịch sử*.
- Bấm hiện vật → camera phóng tới hiện vật (0,9 s), viền tối quanh, biển tên gỗ, panel câu chuyện (2 đoạn đầu + *Đọc tiếp*), ảnh tư liệu liên quan (bấm để xem lớn), nguồn, thanh thuyết minh. Phím ← → đổi hiện vật, Esc quay lại gian.
- Nội dung hiện vật lấy từ museum-guide: `GET /api/zones/museum` → `hall` (biên soạn ở `museum-guide/scripts/curation_hall.py`, trích dẫn có anchor được kiểm tra khi build).
- Ảnh phòng là **hình minh hoạ**; ảnh và lời kể trong từng hiện vật mới là tư liệu có nguồn. Hiện vật nào không có tư liệu riêng (điện thoại, vali, huân chương trong tủ…) được ghi rõ là minh hoạ và gắn với sự kiện có trong sách.
- Ảnh nền được làm sạch bằng `tools/hall_background/clean.py` (OpenCV inpaint). Vùng xoá hơi nhoè, đã được nhân vật/nhãn che.

**Người hướng dẫn ở mọi khu** (`Guide.tsx`): nhân vật nhún và mấp máy môi khi đang thuyết minh; bong bóng lời hướng dẫn hiện chữ dần, thu gọn được. Trên điện thoại ở các khu Cầu/Kỳ đài/Tượng đài/Nhà liên hợp, nhân vật thu thành avatar tròn để không che chữ.

**Âm thanh** (`audio.ts`): một bộ phát dùng chung cho mọi giọng. Lối thoát khu vực và đổi ngôn ngữ dừng tiếng đang phát. Cấu hình giọng hiện hành nằm ở mục chạy offline bên trên.

**Chat ở mọi khu** (`ChatDock.tsx`): gợi ý câu hỏi theo khu/hiện vật, lịch sử thu gọn được, ảnh trong câu trả lời hiện lớn kèm tên; bấm ảnh → `Lightbox.tsx` (phóng to bằng cuộn chuột / chụm hai ngón / nút, kéo để xem, trước–sau, Esc).

**Đa ngôn ngữ vi / en / zh** (`i18n.tsx`): menu chọn ngôn ngữ ở thanh công cụ, lưu lựa chọn; toàn bộ chữ giao diện, tên khu, gợi ý câu hỏi, nội dung hiện vật, mẩu chuyện, sự kiện, Tượng đài, Nhà liên hợp đều có 3 bản (bản en/zh là bản dịch của nhóm). Chatbot trả lời theo ngôn ngữ đã chọn.

**Kiểm thử**: `npm test` (vitest + Testing Library – 7 kịch bản: chữ đủ 3 ngôn ngữ, lùi giọng khi không có ElevenLabs, một tiếng tại một thời điểm, mở/đóng hiện vật, tắt tiếng khi thoát, đổi tiếng Trung, ảnh chat + lightbox, Back trình duyệt).

## Cập nhật 10/11/2026 – Nhà trưng bày theo 4 chủ đề (gộp với bản aa87812)

- Giữ bản đồ trang chủ mới và camera phóng (`MapCamera`, `useZoneNavigation`) của bản cập nhật; thêm lại giọng đọc ElevenLabs, 3 ngôn ngữ, chat có ảnh, người hướng dẫn.
- Nhà trưng bày (`src/Museum.tsx`, `src/museum-topics.css`):
  - Phòng chính `/museum-room.webp` (đã xoá giao diện vẽ sẵn, sửa bảng chủ đề 4 thành "Vĩ tuyến 17 sau giải phóng Quảng Trị (1972)", sửa chú thích loa). Có 4 ghim chủ đề, Gian khánh tiết và 3 hiện vật lớn.
  - Bấm chủ đề → camera phóng vào → trang chủ đề: danh sách hiện vật bên trái, panel lời kể + thuyết minh + ảnh tư liệu + nguồn bên phải, thanh hành trình 5 mục ở dưới, chat, người hướng dẫn. Chủ đề 1 dùng ảnh cảnh Hiệp định (`/museum/topic-1-geneva.webp`).
  - Đường dẫn: `#museum`, `#museum/gioi-thieu`, `#museum/topic-N`, `#museum/topic-N/<hiện-vật>`. Back/Esc về phòng, rời khu nào cũng tắt tiếng.
  - Hiện vật chưa có tư liệu gốc được gắn nhãn "Cần bổ sung nguồn".
- Nội dung lấy từ museum-guide (`scripts/curation_topics.py` → `zones.json` → `museum.topics`).
- Công cụ làm sạch ảnh: `tools/museum_room/`.
