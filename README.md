# Vĩ tuyến 17 · Di sản số

Hệ thống tham quan bảo tàng số và trợ lý thuyết minh đa ngôn ngữ về Khu di tích Đôi bờ Hiền Lương – Bến Hải.

Tư liệu về giới tuyến Hiền Lương – Bến Hải nằm rải rác trong sách, ảnh, bài viết và văn kiện. Đề tài gom những tư liệu đó thành một chuyến tham quan trên web: khách chọn địa điểm trên bản đồ, đọc và nghe thuyết minh, xem ảnh tư liệu, rồi hỏi trợ lý AI và nhận câu trả lời có dẫn nguồn. Giao diện có tiếng Việt, Anh và Trung.

![Bản đồ tổng quan 5 địa điểm và trợ lý thuyết minh](docs/images/ban-do.jpg)

![Trang Cầu Hiền Lương: ảnh tư liệu, thanh thuyết minh, câu chuyện và hướng dẫn viên](docs/images/cau-hien-luong.jpg)

## Mục lục

- [Chức năng chính](#chức-năng-chính)
- [User story](#user-story)
- [Yêu cầu chức năng](#yêu-cầu-chức-năng)
- [Yêu cầu phi chức năng](#yêu-cầu-phi-chức-năng)
- [Công nghệ](#công-nghệ)
- [Hướng dẫn chạy](#hướng-dẫn-chạy)
- [Kiểm thử](#kiểm-thử)
- [Cấu trúc thư mục](#cấu-trúc-thư-mục)
- [Giới hạn](#giới-hạn)

## Chức năng chính

- **Tham quan 5 địa điểm:** Cầu Hiền Lương, Nhà trưng bày Vĩ tuyến 17, Kỳ đài Hiền Lương, Tượng đài Khát vọng thống nhất, Nhà Liên hợp.
- **Thuyết minh bằng giọng đọc**, có nhân vật hướng dẫn riêng cho từng địa điểm.
- **Trợ lý AI** trả lời dựa trên kho tư liệu, kèm nguồn và ảnh liên quan.
- **Tài khoản và vé mô phỏng:** đặt vé, thanh toán thử bằng mã QR, mỗi lượt tham quan mặc định 5 phút. Không thu tiền thật.
- **Trang quản trị:** tài khoản, đơn vé, lượt đang tham quan, soát vé, nội dung, cấu hình và nhật ký.

## User story

| Mã | Vai trò | Tôi muốn | Để |
|---|---|---|---|
| US-01 | Khách tham quan | chọn địa điểm trên bản đồ | biết khu di tích có gì và tự chọn đường đi |
| US-02 | Khách tham quan | đọc câu chuyện, xem dòng thời gian và ảnh tư liệu | hiểu bối cảnh lịch sử của từng nơi |
| US-03 | Khách tham quan | nghe thuyết minh bằng giọng đọc | theo dõi nội dung mà không phải đọc hết chữ |
| US-04 | Khách tham quan | đặt câu hỏi cho trợ lý bằng chữ hoặc giọng nói | được giải đáp ngay điều mình thắc mắc |
| US-05 | Học sinh, người tìm hiểu lịch sử | xem nguồn của câu trả lời | kiểm tra lại và trích dẫn |
| US-06 | Khách quốc tế | dùng giao diện tiếng Anh hoặc tiếng Trung | tham quan mà không cần biết tiếng Việt |
| US-07 | Khách có tài khoản | đặt vé và thanh toán thử bằng QR | có lượt vào tham quan |
| US-08 | Khách có tài khoản | xem thời gian và số lượt còn lại | chủ động sắp xếp chuyến tham quan |
| US-09 | Quản trị viên | quản lý tài khoản, đơn vé và soát vé | vận hành việc đón khách |
| US-10 | Quản trị viên | cập nhật nội dung và xem phản hồi về trợ lý | cải thiện chất lượng thuyết minh |

## Yêu cầu chức năng

| Mã | Yêu cầu | User story |
|---|---|---|
| FR-01 | Hiển thị bản đồ với 5 địa điểm; chọn điểm trên bản đồ hoặc trong danh sách để mở đúng trang | US-01 |
| FR-02 | Mỗi địa điểm có nội dung giới thiệu và ảnh; Cầu và Kỳ đài có thêm câu chuyện và dòng thời gian | US-02 |
| FR-03 | Nhà trưng bày chia thành 4 gian theo chủ đề, mỗi gian có danh sách hiện vật | US-02 |
| FR-04 | Phóng to ảnh, chuyển ảnh trước/sau | US-02 |
| FR-05 | Phát, tạm dừng, tua và tắt tiếng thuyết minh | US-03 |
| FR-06 | Nhận câu hỏi bằng chữ, hoặc bằng micro nếu trình duyệt hỗ trợ; có câu hỏi gợi ý theo địa điểm | US-04 |
| FR-07 | Tìm tư liệu liên quan trước khi trả lời, hiển thị nguồn, và từ chối khi không đủ căn cứ | US-04, US-05 |
| FR-08 | Chuyển giao diện, nội dung và giọng đọc giữa tiếng Việt, Anh, Trung | US-06 |
| FR-09 | Đăng ký, đăng nhập, đăng xuất và sửa thông tin cá nhân | US-07 |
| FR-10 | Đặt vé theo ngày, loại vé và số lượng; thanh toán mô phỏng bằng QR; hủy đơn | US-07 |
| FR-11 | Chỉ cho vào tham quan khi có lượt hợp lệ; bắt đầu tính giờ khi vào, không phải khi thanh toán | US-07, US-08 |
| FR-12 | Hiển thị thời gian còn lại; hết giờ thì dùng lượt kế tiếp nếu khách đã bật, nếu không thì về trang vé | US-08 |
| FR-13 | Quản trị viên xem, tạo và khóa tài khoản khách; xem và hủy đơn; kết thúc lượt tham quan; soát vé bằng mã | US-09 |
| FR-14 | Quản trị viên chỉnh giá vé và thời lượng mỗi lượt; hệ thống ghi nhật ký thao tác | US-09 |
| FR-15 | Khách đánh giá câu trả lời của trợ lý; quản trị viên xem phản hồi và biên tập nội dung bổ sung | US-10 |

## Yêu cầu phi chức năng

| Mã | Nhóm | Yêu cầu |
|---|---|---|
| NFR-01 | Tin cậy nội dung | Câu trả lời lịch sử phải bám vào kho tư liệu và có nguồn để đối chiếu |
| NFR-02 | Bảo mật | Mật khẩu lưu dạng băm (scrypt); phiên đăng nhập dùng cookie HttpOnly, SameSite; giới hạn số lần thử đăng nhập |
| NFR-03 | Phân quyền | API quản trị kiểm tra quyền ở phía máy chủ; khóa API không đưa ra trình duyệt hay lên Git |
| NFR-04 | Nhất quán dữ liệu | Mở nhiều tab hoặc tải lại trang không làm trừ vé hai lần hay gia hạn thời gian |
| NFR-05 | Chịu lỗi | Khi mô hình AI lỗi, trả về đoạn tư liệu tìm được; khi giọng đọc chính lỗi, chuyển sang giọng dự phòng |
| NFR-06 | Tương thích | Bố cục dùng được trên máy tính và điện thoại, không phải cuộn ngang |
| NFR-07 | Dễ tiếp cận | Thao tác được bằng bàn phím, nút có nhãn cho trình đọc màn hình, tôn trọng thiết lập giảm chuyển động |
| NFR-08 | Hiệu năng | Câu trả lời hiển thị dần khi đang tạo; âm thanh đã tạo được lưu lại để dùng lần sau |
| NFR-09 | Triển khai | Chạy được trực tiếp bằng `run.sh` hoặc bằng Docker Compose |

Chưa đặt ngưỡng thời gian phản hồi và số người dùng đồng thời, nên phần hiệu năng chưa có số liệu nghiệm thu. Bản đặc tả ban đầu nằm ở [DAC_TA_YEU_CAU.md](DAC_TA_YEU_CAU.md) (11/11/2026); bản đó có trước phần tài khoản, vé và quản trị.

## Công nghệ

| Phần | Công nghệ |
|---|---|
| Giao diện | React, TypeScript, Vite |
| Máy chủ | Python, FastAPI |
| Dữ liệu | SQLite (kho tư liệu), MongoDB (tài khoản, vé, lượt tham quan), Chroma (tìm kiếm ngữ nghĩa) |
| Trợ lý AI | RAG: BM25, TF-IDF và embedding E5 đa ngôn ngữ; mô hình mặc định `openai/gpt-oss-120b` qua Groq |
| Giọng đọc | TinyVoca (tiếng Việt), Piper (tiếng Anh, tiếng Trung và giọng dự phòng) |

```text
Trình duyệt → frontend (React) → /mg/* → museum-guide/backend (FastAPI)
                                           ├─ SQLite + Chroma: kho tư liệu
                                           ├─ MongoDB: tài khoản, vé, lượt tham quan
                                           ├─ Groq: sinh câu trả lời
                                           └─ TinyVoca / Piper: giọng đọc
```

## Hướng dẫn chạy

Cần có API key của Groq (tạo tại <https://console.groq.com>) để trợ lý AI trả lời đầy đủ. Không đưa key lên Git.

### Cách 1: chạy trực tiếp

Cần Python 3.10+, Node.js 18+, npm và MongoDB, trên Linux hoặc macOS.

```bash
git clone https://github.com/qphuc9405/Thuyetminhbaotang.git
cd Thuyetminhbaotang

# 1. Tạo file cấu hình, rồi mở file và điền GROQ_API_KEY
cp museum-guide/backend/.env.example museum-guide/backend/.env

# 2. Cài thư viện, tải model và dựng chỉ mục (chỉ cần chạy lần đầu)
./run.sh setup-online

# 3. Chạy
./run.sh run-online
```

Mở <http://localhost:5173>. Nhấn `Ctrl+C` để dừng.

`run.sh` tự khởi động MongoDB nếu máy có lệnh `mongod`. Nếu chưa cài, có thể chạy MongoDB bằng Docker rồi đổi `MONGODB_URI` trong `.env` thành `mongodb://127.0.0.1:27018`:

```bash
docker compose -f compose.mongodb.yml up -d
```

### Cách 2: Docker

Cần Docker Compose. Lần build đầu tải khoảng 650 MB model.

```bash
cp museum-guide/backend/.env.example museum-guide/backend/.env   # rồi điền GROQ_API_KEY
docker compose up -d --build
```

Mở <http://localhost:8080>.

### Tạo tài khoản quản trị

Không có tài khoản hay mật khẩu mặc định. Sau khi MongoDB đã chạy, dùng lệnh sau và nhập mật khẩu (ít nhất 10 ký tự):

```bash
# Chạy trực tiếp
cd museum-guide/backend
../../.venv/bin/python -m app.account_admin admin@example.com --name "Họ và tên"

# Docker
docker compose exec api python -m app.account_admin admin@example.com --name "Họ và tên"
```

### Dùng thử

1. Đăng ký tài khoản tại `/register`.
2. Vào `/tickets`, đặt vé cho hôm nay và thanh toán mô phỏng.
3. Vào bảo tàng, chọn một địa điểm trên bản đồ, nghe thuyết minh và hỏi trợ lý.
4. Đăng nhập tài khoản quản trị tại `/admin` để xem đơn vé và lượt tham quan.

### Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Báo cổng 5173 hoặc 8077 đang bận | Dừng bản đang chạy, hoặc đổi cổng: `WEB_PORT=5174 MG_PORT=8078 ./run.sh run-online` |
| "Chưa tìm thấy mongod" | Cài MongoDB, hoặc chạy MongoDB bằng Docker như trên |
| Trợ lý chỉ trả về đoạn tư liệu | Kiểm tra `GROQ_API_KEY`, kết nối mạng và hạn mức Groq |
| Giọng tiếng Việt không phải TinyVoca | Model TinyVoca cần tải riêng, xem [museum-guide/README.md](museum-guide/README.md); khi thiếu, hệ thống dùng Piper |

## Kiểm thử

```bash
./run.sh run-tests               # test backend và frontend
(cd frontend && npm run build)   # kiểm tra kiểu và build giao diện
```

## Cấu trúc thư mục

```text
frontend/                        Giao diện web
museum-guide/                    Máy chủ và kho tư liệu
  backend/                       FastAPI: trợ lý AI, giọng đọc, tài khoản, vé
  knowledge_base/                Nội dung đã biên soạn, nguồn, ảnh
  research_sources/              Tài liệu gốc
  data/                          Cơ sở dữ liệu tư liệu và ảnh
  docs/                          Báo cáo đánh giá
  scripts/                       Nhập dữ liệu, đánh giá
docs/                            Tài liệu và ảnh giao diện
tools/                           Công cụ đóng gói
run.sh                           Cài đặt, chạy, kiểm thử
compose.yml                      Chạy toàn bộ bằng Docker
backend/                         Bản thử nghiệm cũ, không còn dùng
```

## Giới hạn

- Vé và thanh toán chỉ là mô phỏng.
- Trợ lý AI có thể trả lời sai; cần đối chiếu nguồn đi kèm khi dùng cho học tập hay nghiên cứu.
- Một số hiện vật, ảnh và mốc thời gian còn chờ bổ sung hoặc xác minh nguồn.
