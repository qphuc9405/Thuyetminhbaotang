# Thuyết minh bảo tàng Vĩ tuyến 17

Ứng dụng tham quan số di tích Đôi bờ Hiền Lương – Bến Hải: bản đồ 5 khu, phòng trưng bày, hướng dẫn viên hỏi đáp có nguồn, thuyết minh Việt/Anh/Trung, tài khoản khách, bán vé mô phỏng và trang quản trị riêng.

## Chạy trên máy hiện tại

```bash
./run.sh run-online
```

Mở **http://localhost:5173**. Script chạy MongoDB cục bộ nếu cần, kiểm tra tài nguyên, khởi động FastAPI ở `127.0.0.1:8077` và Vite ở `127.0.0.1:5173`. Nhấn `Ctrl+C` để dừng frontend/backend. MongoDB được giữ lại để bảo toàn dữ liệu. Cần dừng instance cũ nếu cổng đang bận.

| Đường dẫn | Chức năng |
| --- | --- |
| `/login`, `/register` | Đăng nhập, đăng ký |
| `/tickets` | Đặt vé, quản lý số lượng vé và lượt còn lại |
| `/profile` | Thông tin cá nhân |
| `/` | Intro và bảo tàng, cần đăng nhập và lượt tham quan hợp lệ |
| `/admin` | Quản trị tài khoản, đơn vé, lượt đang dùng, giá/thời hạn vé, soát vé, nội dung và phản hồi |

## Cài trên máy mới

Cần Python 3.10+ (máy kiểm thử dùng 3.12), Node.js 18+, npm và MongoDB. `mongod` cần có trong PATH nếu muốn script tự khởi động MongoDB; có thể chạy dịch vụ MongoDB riêng theo `MONGODB_URI`.

```bash
git clone https://github.com/qphuc9405/Thuyetminhbaotang.git
cd Thuyetminhbaotang
cp museum-guide/backend/.env.example museum-guide/backend/.env
# Điền GROQ_API_KEY trong file .env, không đưa key lên Git.
./run.sh setup-online
./run.sh build-index
./run.sh run-online
```

`setup-online` cài thư viện và chuẩn bị E5/Piper. Với `LLM_PROVIDER=groq`, không tải trọng số LLM về máy. Cloud cần Internet, API key hợp lệ và hạn mức của tài khoản; hết hạn mức không bảo đảm tiếp tục trả lời.

Cấu hình mặc định của template:

```dotenv
OFFLINE_MODE=false
LLM_PROVIDER=groq
GROQ_MODEL=openai/gpt-oss-120b
GROQ_API_KEY=
RAG_GUIDE_MODE=true
OPERATIONS_BACKEND=mongo
MONGODB_URI=mongodb://127.0.0.1:27017
MONGODB_DATABASE=museum_guide_operations
REQUIRE_TICKET_ACCESS=true
```

Tạo admin đầu tiên bằng CLI, nhập mật khẩu theo lời nhắc (không có tài khoản/mật khẩu mặc định):

```bash
cd museum-guide/backend
../../.venv/bin/python -m app.account_admin admin@example.com --name "Họ và tên"
```

Có thể dùng `python -m app.bootstrap_admin` để tạo link thiết lập một lần khi chưa có admin. Link nằm trong thư mục runtime riêng tư, không chia sẻ hoặc commit.

## Luồng khách và vé mô phỏng

1. Khách đăng ký/đăng nhập; server cấp cookie phiên HttpOnly. Chưa đăng nhập sẽ được đưa về trang đăng nhập.
2. Đặt ngày, loại vé, số lượng ở `/tickets`. Quét QR thanh toán demo bằng camera hoặc mở trang demo theo QR. Đây là mô phỏng, không chuyển tiền thật; camera cần localhost hoặc HTTPS và quyền truy cập.
3. Thanh toán thành công cập nhật ví vé phía khách và admin qua SSE. QR thanh toán và QR soát vé có mục đích riêng.
4. Mỗi đơn vị vé đã thanh toán cấp **một lượt 300 giây**. Thời gian bắt đầu khi vào bảo tàng, không bắt đầu khi thanh toán. Tải lại trang không đặt lại hạn vé.
5. Hết 5 phút, nếu bật tự dùng vé tiếp và còn lượt hợp lệ trong ngày, hệ thống dùng lượt tiếp theo; nếu không, chuyển về `/tickets`. Vé đã kích hoạt được dùng hết 300 giây kể cả qua nửa đêm; vé chưa dùng của ngày cũ hết hiệu lực.
6. Menu tài khoản hiện thông tin cá nhân, quản lý vé, số phút/giây còn lại và thanh phần trăm.

MongoDB lưu tài khoản, phiên, đơn vé, ví lượt, hành trình và nhật ký nghiệp vụ. Cấp lượt dùng thao tác nguyên tử, tránh nhiều tab trừ vé hoặc gia hạn trùng. Quyền admin được kiểm tra phía API.

## Intro và tiến độ tham quan

Màn chào gọi tên khách, có lộ trình gợi ý và video giới thiệu 24 giây với giọng đọc/phụ đề Việt, Anh, Trung. Có nút bỏ qua và xem lại trong menu tài khoản. Intro vẫn tính trong thời gian vé.

Mỗi lần vào/tải lại trang bảo tàng tạo hành trình riêng **0/5** gắn tài khoản trong MongoDB. Chuyển khu hoặc quay về bản đồ giữ tiến độ trong hành trình; mở một khu nhiều lần chỉ tính một lần. Xem lại intro hoặc tự dùng vé tiếp không reset tiến độ. Không dùng bộ đếm localStorage chung giữa người dùng.

Các khu Cầu, Kỳ đài, Tượng đài và Nhà Liên hợp dùng phong cách phòng trưng bày với khung ảnh, bảng chú thích, nền gỗ/đồng và nội dung có nguồn. Video dựng từ tài nguyên minh họa sẵn có, không phải phim tư liệu lịch sử.

## RAG và dữ liệu

- **LLM viết câu trả lời**, bám sát câu khách hỏi theo phong thái hướng dẫn viên; RAG cung cấp bằng chứng và trích dẫn. Không ghép đáp án cố định thay cho model trong chế độ hướng dẫn viên.
- Tiền xử lý câu hỏi chuẩn hóa Unicode/khoảng trắng/bí danh có kiểm soát, giữ phủ định, năm và số liệu. Phân tích loại câu hỏi, ngữ cảnh khu/hiện vật và thời kỳ trước truy xuất.
- Truy xuất hybrid BM25 + TF-IDF ký tự + E5 đa ngôn ngữ ONNX/Chroma, hợp nhất RRF. Giữ tiền tố `query:`/`passage:`; reranker tắt mặc định. Đổi model/chiến lược nhúng phải dựng lại chỉ mục.
- SQLite lưu kho lịch sử, quan hệ nguồn và ảnh; MongoDB lưu nghiệp vụ khách/vé. SQLite runtime riêng lưu chat/biên tập. Không gộp dữ liệu tài khoản vào kho vector lịch sử.
- Repo có kho gốc `museum-guide/data/museum.db`. Máy hiện tại dùng kho khôi phục riêng dưới `data/imports/rag-recovery/`; không đồng nhất điểm nghiệm thu cũ với chất lượng LLM cloud hiện tại.
- Nguồn chưa duyệt, OCR và số liệu lịch sử còn bất đồng cần tiếp tục rà soát. Xem `RAG_RECOVERY_REPORT.txt`, `LLM_FIRST_GUIDE_REPORT.txt`, `GROQ_RUNTIME_REPORT.txt`.

## Cấu trúc đang chạy

```text
frontend/                         React + TypeScript + Vite
museum-guide/backend/             FastAPI, RAG, tài khoản và nghiệp vụ MongoDB
museum-guide/knowledge_base/      Hồ sơ nguồn, khu, hiện vật và ảnh
museum-guide/research_sources/    Tài liệu gốc và danh mục nguồn
museum-guide/data/                Kho SQLite, ảnh; model/chỉ mục/runtime ngoài Git
museum-guide/scripts/             Nhập kho, đánh giá RAG, kiểm tra luồng, dựng video
run.sh                           Khởi động và kiểm tra hệ thống
```

`backend/` ở gốc và `museum-guide/frontend/` là bản cũ, không phải ứng dụng đang chạy. Vite proxy `/mg/*` sang FastAPI và bỏ tiền tố `/mg`.

## Kiểm tra và bảo trì

```bash
./run.sh check
./run.sh run-tests
(cd frontend && npm run build)
# Dừng backend trước khi dựng lại vector:
./run.sh build-index
# Cần backend đang chạy:
./run.sh precompute-audio
```

Lần kiểm tra gần nhất: **223 test backend, 79 test frontend và 18 kiểm tra tích hợp đạt**; build TypeScript/Vite thành công. Kiểm tra đủ 300 giây đã ghi trong `WORKSPACE_FIVE_MINUTE_REPORT.txt`. Intro được kiểm metadata/khung hình video và DOM; chưa xác nhận trực quan toàn bộ giao diện mới do công cụ trình duyệt không kết nối được.

## Đóng gói bàn giao

```bash
.venv/bin/python tools/package_handover.py --output ~/Downloads/Thuyetminhbaotang_ban_giao_updated.zip
```

Script đóng gói các file đã theo dõi bởi Git, kho RAG đang dùng, E5/Piper và manifest SHA-256. Không kèm `.git`, `.venv`, `node_modules`, `.env`, cache chat/âm thanh, database tài khoản/vé hoặc link thiết lập admin. Không ghi đè ZIP gốc.

Sau khi giải nén ZIP, xem `README_BAN_GIAO.md`; copy `BUNDLE_ENV.example` vào `museum-guide/backend/.env`, điền API key rồi chạy `./run.sh setup-online` và `./run.sh run-online`. Model/checkpoint và DB nghiệm thu được đưa trong ZIP, không đưa file model lớn lên GitHub. Thư viện cần cài phù hợp hệ điều hành máy nhận.

Xem model card/điều khoản phân phối Piper và tài liệu nguồn trước khi dùng ngoài mô phỏng: các giọng dùng dữ liệu VAIS1000, Lessac và HuaYan với điều khoản khác nhau. Các báo cáo nghiệm thu lịch sử được giữ để đối chiếu, không phải tất cả đều mô tả phiên bản hiện tại.
