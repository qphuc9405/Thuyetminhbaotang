# Bàn giao hệ thống bảo tàng Vĩ tuyến 17

Cập nhật ngày 01/12/2026. Đọc [README.md](README.md) để biết kiến trúc, luồng khách/admin, cấu hình và lệnh chạy hiện hành. Các báo cáo cũ ghi lại từng giai đoạn phát triển, không thay thế README hiện tại.

## Giải nén và chạy

```bash
unzip Thuyetminhbaotang_ban_giao_updated.zip
cd Thuyetminhbaotang
cp BUNDLE_ENV.example museum-guide/backend/.env
# Điền GROQ_API_KEY của bạn vào .env.
./run.sh setup-online
./run.sh run-online
```

MongoDB server **không nằm trong gói ZIP**. Gói có `compose.mongodb.yml` để tải/chạy MongoDB bằng Docker. Đọc mục **Cài đặt từng bước** trong README: hướng dẫn phần mềm nền, WSL cho Windows, khởi động MongoDB, cấu hình key, tạo admin và xử lý lỗi. Nếu dùng Docker, đặt `MONGODB_URI=mongodb://127.0.0.1:27018` trong `.env`, mở Docker rồi chạy `docker compose -f compose.mongodb.yml up -d --wait` trước khi chạy web. Cần Python 3.10+, Node.js 18+ và MongoDB. Mở http://localhost:5173; admin ở `/admin`, khách mua/quản lý vé ở `/tickets`. Nếu đã có `.env` riêng, sao lưu trước khi thay và đối chiếu các đường dẫn `DATABASE_URL`, `VECTOR_DB_PATH` trong template của gói.

Gói có mã nguồn, tài liệu, ảnh, video intro ba ngôn ngữ, model E5/Piper và snapshot kho RAG đang dùng. `BUNDLE_ENV.example` trỏ bằng đường dẫn tương đối vào `museum-guide/data/acceptance/`. Không kèm API key, tài khoản/vé cá nhân, lịch sử chat, thư viện đã cài hay lịch sử `.git`. Repo GitHub giữ lịch sử mã nguồn riêng.

Dữ liệu nghiệp vụ được tạo mới trong MongoDB của máy nhận. Tạo admin bằng CLI được hướng dẫn trong README. Không có mật khẩu mặc định. Thanh toán hoàn toàn mô phỏng; mỗi đơn vị vé cấp 5 phút dùng web. Tiến độ 0/5 riêng theo tài khoản và mỗi lần vào trang bảo tàng.

`BUNDLE_MANIFEST.json` ghi commit, số lượng file, dung lượng và SHA-256 của từng file để kiểm tra gói. Script `tools/package_handover.py` có thể tạo lại gói; chạy từ môi trường đã có đầy đủ kho/model. ZIP gốc không bị sửa.

## Tài liệu tham chiếu

Mọi hướng dẫn, đặc tả, nhật ký và báo cáo nằm trong `docs/`; mục lục ở `docs/README.md`.

Máy nhận có Docker thì chạy toàn bộ (giao diện, API, MongoDB) bằng `docker compose up -d --build` ở gốc repo; xem `docs/huong-dan/DOCKER.md`.

- `docs/bao-cao/ve-tai-khoan/MUSEUM_INTRO_AND_JOURNEYS_REPORT.txt`: intro, giao diện khu vực, tiến độ và kiểm tra.
- `docs/bao-cao/ve-tai-khoan/WORKSPACE_FIVE_MINUTE_REPORT.txt`: quy tắc 300 giây và bằng chứng kiểm thử.
- `docs/dac-ta-thiet-ke/MONGODB_ACCOUNT_TICKET_DESIGN.txt`: thiết kế nghiệp vụ MongoDB.
- `docs/bao-cao/rag-chatbot/RAG_RECOVERY_REPORT.txt`, `docs/bao-cao/rag-chatbot/LLM_FIRST_GUIDE_REPORT.txt`, `docs/bao-cao/rag-chatbot/GROQ_RUNTIME_REPORT.txt`: kho, chiến lược trả lời và giới hạn cloud.
- `museum-guide/research_sources/SOURCES.md`: danh mục nguồn lịch sử.
- `tai_lieu_bo_sung/`: yêu cầu gốc, PDF, bản thiết kế, mockup UI (`02_thiet_ke_va_bao_cao/ui-mockup/`), ảnh tham chiếu và danh mục link.

Kiểm tra cài mới ngày 01/12: 224 test backend, 79 test frontend, build và 12 kiểm tra luồng trong thư mục nguồn không có Git đạt. Docker Compose chưa chạy container thực tế trên máy kiểm thử. Chất lượng lịch sử từng câu trả lời vẫn cần đối chiếu nguồn; không suy ra nghiệm thu toàn bộ LLM từ số test phần mềm.
