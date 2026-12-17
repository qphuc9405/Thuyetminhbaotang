# Chạy toàn bộ ứng dụng bằng Docker

Bản Docker gồm ba container, khai báo trong `compose.yml` ở gốc repo:

| Container | Image | Việc làm |
|---|---|---|
| `web` | `Dockerfile`, target `web` (nginx) | Phục vụ giao diện đã build từ `frontend/`, chuyển `/mg/*` sang `api` và bỏ tiền tố `/mg`, giống proxy của Vite khi chạy dev |
| `api` | `Dockerfile`, target `api` (Python 3.12) | FastAPI `museum-guide/backend`, kho tư liệu đã làm sạch `museum-guide/data/published/museum-guide.db`, 66 ảnh, model E5 + giọng Piper và chỉ mục Chroma dựng sẵn |
| `mongodb` | `mongo:8.0` | Tài khoản, vé, lượt tham quan, hành trình |

Chỉ `web` mở cổng ra máy, và chỉ trên `127.0.0.1`. `api` và `mongodb` chỉ nói chuyện trong mạng nội bộ của Compose.

## Chạy

1. Cài Docker Engine (hoặc Docker Desktop) có Compose v2.
2. Tạo `museum-guide/backend/.env` từ `museum-guide/backend/.env.example`, rồi điền `GROQ_API_KEY`. File này chỉ được đọc lúc chạy, không được chép vào image.
3. Ở gốc repo:

   ```bash
   docker compose up -d --build
   docker compose ps          # đợi api và web ở trạng thái healthy/running
   ```

   Lần build đầu tải khoảng 650 MB model và dựng Chroma, nên mất vài phút. Các lần sau chỉ build lại phần code thay đổi.
4. Mở `http://localhost:8080`. Muốn đổi cổng: `WEB_PORT=9000 docker compose up -d`.
5. Tạo tài khoản admin (lệnh hỏi mật khẩu):

   ```bash
   docker compose exec api python -m app.account_admin admin@example.invalid
   ```

## Dừng, cập nhật, xem log

```bash
docker compose logs -f api      # log backend
docker compose stop             # dừng, giữ dữ liệu
docker compose up -d --build    # cập nhật sau khi sửa code
docker compose down             # xoá container, GIỮ volume dữ liệu
docker compose down -v          # xoá luôn tài khoản, vé, lịch sử chat và cache âm thanh
```

Dữ liệu cần giữ nằm trong các volume `mongodb_data` (tài khoản, vé), `api_runtime` (lịch sử chat, mục biên tập), `api_audio` (cache thuyết minh) và `api_thumbs` (ảnh thu nhỏ).

## Cấu hình

- `compose.yml` ghi đè các đường dẫn trong `.env`: kho, Chroma, model, runtime và `MONGODB_URI=mongodb://mongodb:27017`. Nhờ vậy dùng chung một `.env` với `run.sh` được. Các biến khác (model Groq, mức suy luận, chế độ RAG, `REQUIRE_TICKET_ACCESS`…) lấy từ `.env`.
- Image dùng **kho đã xuất bản** trong Git (`data/published/`), không dùng kho làm việc ngoài Git `data/imports/`. Sau khi duyệt và nhập tư liệu mới, chạy `tools/publish_knowledge.py` để cập nhật kho xuất bản, rồi `docker compose up -d --build`.
- Mã QR thanh toán demo chỉ được tạo cho địa chỉ web nằm trong `CORS_ORIGINS`. Compose tự đặt `http://localhost:<WEB_PORT>` và `http://127.0.0.1:<WEB_PORT>`. Nếu mở từ máy khác hoặc qua tên miền, đặt thêm, ví dụ `PUBLIC_ORIGINS=http://192.168.1.10:8080,http://localhost:8080 docker compose up -d`.
- Đổi giọng Piper (`TTS_VOICE_*` trong `.env`) thì build lại với cùng tên giọng, ví dụ `docker compose build --build-arg TTS_VOICE_VI=<tên-giọng> api`.
- Ollama cục bộ (`LLM_PROVIDER=ollama`) không chạy được trong bản Docker này, vì backend chỉ cho Ollama ở địa chỉ loopback. Dùng Groq, hoặc chạy bằng `run.sh`.
- Cookie đăng nhập không bật `Secure` (`ACCOUNT_SECURE_COOKIES=false`). Muốn đưa lên Internet thì đặt HTTPS phía trước `web` và đặt `ACCOUNT_SECURE_COOKIES=true`.

## Khác với `run.sh`

`run.sh` chạy Vite dev server và FastAPI trực tiếp trên máy, dùng `.venv` và `compose.mongodb.yml` (chỉ MongoDB, cổng 27018). Hai cách chạy độc lập: tên dự án Compose khác nhau (`thuyetminhbaotang-app` và `thuyetminhbaotang`), volume MongoDB khác nhau, nên tài khoản tạo ở bên này không thấy ở bên kia.
