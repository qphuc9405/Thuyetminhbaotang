# Vĩ tuyến 17 · Di sản số

Hệ thống tham quan bảo tàng số và trợ lý thuyết minh đa ngôn ngữ về Khu di tích Đôi bờ Hiền Lương – Bến Hải.

Tư liệu về giới tuyến Hiền Lương – Bến Hải nằm rải rác trong sách, ảnh, bài viết và văn kiện. Đề tài gom những tư liệu đó thành một chuyến tham quan trên web: khách chọn địa điểm trên bản đồ, đọc và nghe thuyết minh, xem ảnh tư liệu, rồi hỏi trợ lý AI và nhận câu trả lời có dẫn nguồn. Giao diện có tiếng Việt, Anh và Trung.

![Bản đồ tổng quan 6 địa điểm, hành trình tham quan và trợ lý thuyết minh](docs/images/ban-do.jpg)

![Trang Cầu Lịch sử Hiền Lương: ảnh tư liệu, thanh thuyết minh, câu chuyện và hướng dẫn viên](docs/images/cau-hien-luong.jpg)

## Mục lục

- [Chức năng chính](#chức-năng-chính)
- [User story](#user-story)
- [Yêu cầu chức năng](#yêu-cầu-chức-năng)
- [Yêu cầu phi chức năng](#yêu-cầu-phi-chức-năng)
- [Kiến trúc và công nghệ](#kiến-trúc-và-công-nghệ)
- [Sơ đồ thiết kế](#sơ-đồ-thiết-kế)
- [Hướng dẫn chạy](#hướng-dẫn-chạy)
- [Cấu hình](#cấu-hình)
- [Kiểm thử](#kiểm-thử)
- [CI/CD và triển khai](#cicd-và-triển-khai)
- [Cấu trúc thư mục](#cấu-trúc-thư-mục)
- [Tài liệu liên quan](#tài-liệu-liên-quan)
- [Giới hạn](#giới-hạn)

## Chức năng chính

- **Tham quan 6 địa điểm:** Cầu Lịch sử Hiền Lương, Nhà trưng bày Vĩ tuyến 17, Kỳ đài Hiền Lương, Tượng đài Khát vọng thống nhất, Nhà Liên hợp, Đồn Công an Hiền Lương. Danh sách địa điểm lọc được theo bờ Bắc và bờ Nam.
- **Video giới thiệu** trước khi vào bảo tàng, có phụ đề tiếng Việt, Anh, Trung và bỏ qua được.
- **Thuyết minh bằng giọng đọc**, có nhân vật hướng dẫn riêng cho từng địa điểm.
- **Trợ lý AI** trả lời dựa trên kho tư liệu, kèm nguồn và ảnh liên quan. Khi câu hỏi viết rõ bằng tiếng Việt, Anh hoặc Trung, trợ lý trả lời đúng ngôn ngữ đó; nếu không, trả lời theo ngôn ngữ giao diện.
- **Tài khoản và vé mô phỏng:** đặt vé, thanh toán thử bằng mã QR, mỗi lượt tham quan mặc định 5 phút. Không thu tiền thật.
- **Lịch sử theo tài khoản:** trợ lý lưu các cuộc trò chuyện của từng khách để xem lại, mở lại hỏi tiếp hoặc xóa; trang vé có lịch sử tham quan (giờ vào, giờ kết thúc từng lượt). Quản trị viên không xem được lịch sử trò chuyện của khách.
- **Trang quản trị:** tài khoản, đơn vé, lượt đang tham quan, soát vé bằng camera hoặc nhập mã, nội dung, cấu hình và nhật ký.
- **Dùng được trên điện thoại** (màn hình từ 375 px) và cài được như ứng dụng (PWA).

## User story

| Mã | Vai trò | Tôi muốn | Để |
|---|---|---|---|
| US-01 | Khách tham quan | chọn địa điểm trên bản đồ | biết khu di tích có gì và tự chọn đường đi |
| US-02 | Khách tham quan | đọc câu chuyện, xem dòng thời gian và ảnh tư liệu | hiểu bối cảnh lịch sử của từng nơi |
| US-03 | Khách tham quan | nghe thuyết minh bằng giọng đọc | theo dõi nội dung mà không phải đọc hết chữ |
| US-04 | Khách tham quan | đặt câu hỏi cho trợ lý bằng chữ hoặc giọng nói | được giải đáp ngay điều mình thắc mắc |
| US-05 | Học sinh, người tìm hiểu lịch sử | xem nguồn của câu trả lời | kiểm tra lại và trích dẫn |
| US-06 | Khách quốc tế | dùng giao diện và hỏi trợ lý bằng tiếng Anh hoặc tiếng Trung | tham quan mà không cần biết tiếng Việt |
| US-07 | Khách có tài khoản | đặt vé và thanh toán thử bằng QR | có lượt vào tham quan |
| US-08 | Khách có tài khoản | xem thời gian và số lượt còn lại | chủ động sắp xếp chuyến tham quan |
| US-09 | Quản trị viên | quản lý tài khoản, đơn vé và soát vé | vận hành việc đón khách |
| US-10 | Quản trị viên | cập nhật nội dung và xem phản hồi về trợ lý | cải thiện chất lượng thuyết minh |
| US-11 | Khách tham quan | hỏi "bảo tàng có gì về …", "… nằm ở đâu" | được đưa tới đúng hiện vật bằng một nút bấm |
| US-12 | Khách chưa biết nên xem gì | nói điều mình quan tâm, ví dụ "tôi thích chuyện về các mẹ, các chị thời chiến" | được gợi ý những mục phù hợp |

## Yêu cầu chức năng

| Mã | Yêu cầu | User story |
|---|---|---|
| FR-01 | Hiển thị bản đồ với 6 địa điểm; chọn điểm trên bản đồ hoặc trong danh sách để mở đúng trang | US-01 |
| FR-02 | Mỗi địa điểm có nội dung giới thiệu và ảnh; Cầu và Kỳ đài có thêm câu chuyện và dòng thời gian | US-02 |
| FR-03 | Nhà trưng bày chia thành 4 gian theo chủ đề, mỗi gian có danh sách hiện vật | US-02 |
| FR-04 | Phóng to ảnh, chuyển ảnh trước/sau | US-02 |
| FR-05 | Phát, tạm dừng, tua và tắt tiếng thuyết minh | US-03 |
| FR-06 | Nhận câu hỏi bằng chữ, hoặc bằng micro nếu trình duyệt hỗ trợ; có câu hỏi gợi ý theo địa điểm | US-04 |
| FR-07 | Tìm tư liệu liên quan trước khi trả lời, hiển thị nguồn, và từ chối khi không đủ căn cứ | US-04, US-05 |
| FR-08 | Chuyển giao diện, nội dung và giọng đọc giữa tiếng Việt, Anh, Trung; trợ lý trả lời theo ngôn ngữ của câu hỏi khi đủ rõ | US-06 |
| FR-09 | Đăng ký, đăng nhập, đăng xuất, đổi mật khẩu và sửa thông tin cá nhân | US-07 |
| FR-10 | Đặt vé theo ngày, loại vé và số lượng; thanh toán mô phỏng bằng QR; hủy đơn | US-07 |
| FR-11 | Chỉ cho vào tham quan khi có lượt hợp lệ; bắt đầu tính giờ khi vào, không phải khi thanh toán | US-07, US-08 |
| FR-12 | Hiển thị thời gian còn lại; hết giờ thì dùng lượt kế tiếp nếu khách đã bật, nếu không thì về trang vé | US-08 |
| FR-13 | Quản trị viên xem, tạo và khóa tài khoản khách; xem và hủy đơn; kết thúc lượt tham quan; soát vé bằng mã | US-09 |
| FR-14 | Quản trị viên chỉnh giá vé và thời lượng mỗi lượt; hệ thống ghi nhật ký thao tác | US-09 |
| FR-15 | Khách đánh giá câu trả lời của trợ lý; quản trị viên xem phản hồi và biên tập nội dung bổ sung | US-10 |
| FR-16 | Trợ lý nhận ra câu hỏi về bảo tàng (giới thiệu chung, lộ trình, có gì, ở đâu, gợi ý theo sở thích), trả lời từ danh mục 6 khu, 4 gian, 27 mục và kèm nút mở đúng mục; câu hỏi lịch sử nhắc tới một mục cũng được kèm nút tới mục đó | US-11, US-12 |
| FR-17 | Lưu lịch sử trò chuyện với trợ lý theo tài khoản: khách xem lại, mở lại để hỏi tiếp, xóa từng cuộc hoặc tất cả; quản trị viên không xem được. Trang vé có thêm lịch sử tham quan: giờ vào, giờ kết thúc và lý do kết thúc của từng lượt | US-04, US-07 |

## Yêu cầu phi chức năng

| Mã | Nhóm | Yêu cầu |
|---|---|---|
| NFR-01 | Tin cậy nội dung | Câu trả lời lịch sử phải bám vào kho tư liệu và có nguồn để đối chiếu |
| NFR-02 | Bảo mật | Mật khẩu lưu dạng băm (scrypt); phiên đăng nhập dùng cookie HttpOnly, SameSite; giới hạn số lần thử đăng nhập |
| NFR-03 | Phân quyền | API quản trị kiểm tra quyền ở phía máy chủ; khóa API không đưa ra trình duyệt hay lên Git |
| NFR-04 | Nhất quán dữ liệu | Mở nhiều tab hoặc tải lại trang không làm trừ vé hai lần hay gia hạn thời gian; máy chủ giữ đồng hồ lượt tham quan, trình duyệt gửi nhịp giữ lượt 15 giây/lần |
| NFR-05 | Chịu lỗi | Khi mô hình AI lỗi, trả về đoạn tư liệu tìm được; khi giọng đọc chính lỗi, chuyển sang giọng dự phòng |
| NFR-06 | Tương thích | Bố cục dùng được trên máy tính và điện thoại, không phải cuộn ngang |
| NFR-07 | Dễ tiếp cận | Thao tác được bằng bàn phím, nút có nhãn cho trình đọc màn hình, tôn trọng thiết lập giảm chuyển động |
| NFR-08 | Hiệu năng | Mục tiêu phản hồi ≤ 3 giây; câu trả lời hiển thị dần khi đang tạo; âm thanh và câu trả lời gần đây được lưu cache |
| NFR-09 | Triển khai | Chạy được trực tiếp bằng `run.sh`, bằng Docker Compose, hoặc tự động lên VPS qua GitHub Actions |

Mô tả chi tiết, quy tắc nghiệp vụ, số liệu đo hiệu năng (mục 11.4) và tiêu chí nghiệm thu nằm trong [DAC_TA_YEU_CAU.md](DAC_TA_YEU_CAU.md).

## Kiến trúc và công nghệ

| Phần | Công nghệ |
|---|---|
| Giao diện | React, TypeScript, Vite; PWA |
| Máy chủ | Python, FastAPI |
| Dữ liệu | SQLite (kho tư liệu), PostgreSQL 17, 18 bảng (tài khoản, vé, lượt tham quan, lịch sử trò chuyện, nhật ký), chỉ mục vector numpy (tìm kiếm ngữ nghĩa). Chỉ dùng CSDL quan hệ, không dùng NoSQL |
| Trợ lý AI | RAG: BM25, TF-IDF và embedding E5 đa ngôn ngữ; viết câu trả lời bằng Qwen3 4B (Ollama trên máy GPU thuê, đặt qua `LLM_GPU_HOST`), Groq `openai/gpt-oss-120b` tra tư liệu và dự phòng, rồi tới Gemini; chưa đặt `LLM_GPU_HOST` thì Groq viết câu trả lời |
| Giọng đọc | TinyVoca (tiếng Việt), Piper (tiếng Anh, tiếng Trung và giọng dự phòng) |
| Triển khai | Docker Compose, nginx, Caddy (HTTPS tự động), GitHub Actions, GitHub Container Registry |

Khi chạy trên máy:

```text
Trình duyệt → frontend (Vite, cổng 5173) → /mg/* → museum-guide/backend (FastAPI, cổng 8077)
                                                    ├─ SQLite + chỉ mục vector (numpy): kho tư liệu
                                                    ├─ PostgreSQL: tài khoản, vé, lượt, lịch sử trò chuyện, nhật ký
                                                    ├─ Ollama (Qwen3 4B, máy GPU thuê): sinh câu trả lời
                                                    ├─ Groq, Gemini: tra tư liệu, dự phòng
                                                    └─ TinyVoca / Piper: giọng đọc
```

Khi chạy production:

```text
Trình duyệt → Caddy (80/443, HTTPS) → web (nginx) → /mg/* → api (FastAPI:8077) → postgres (PostgreSQL 17)
                                                          ├─ llm-tunnel (SSH) → máy GPU thuê: Ollama, Qwen3 4B
                                                          └─ HTTPS → Groq, Gemini: tra tư liệu, dự phòng
```

Kiến trúc phần mềm:

![Kiến trúc phần mềm](docs/diagrams/kien_truc_phan_mem.png)

Hệ thống chia 4 tầng, lời gọi đi từ tầng trên xuống tầng dưới; các thao tác đọc, ghi đơn giản thì tầng API truy cập thẳng tầng dữ liệu:

![Kiến trúc phân lớp](docs/diagrams/kien_truc_phan_lop.png)

Triển khai trên máy chủ ảo:

![Sơ đồ triển khai](docs/diagrams/so_do_trien_khai.png)

Ứng dụng tổ chức theo mô hình MVC: View là giao diện React, Controller là các router FastAPI, Model là các dịch vụ RAG, giọng đọc, vé cùng dữ liệu SQLite (kho tư liệu) và PostgreSQL (nghiệp vụ).

![Kiến trúc ứng dụng theo MVC](docs/diagrams/mvc_architecture.png)

## Sơ đồ thiết kế

Toàn bộ sơ đồ nằm trong [docs/diagrams/](docs/diagrams/README.md). Mỗi sơ đồ có ảnh `.png` và file nguồn `.drawio` để mở bằng [draw.io](https://app.diagrams.net) và chỉnh sửa.

![Sơ đồ tổng quan hệ thống](docs/diagrams/uml/H01_so_do_tong_quan.png)

![Use case tổng quát](docs/diagrams/uml/H04_use_case_tong_quat.png)

Use case của khách tham quan, gồm cả xem lại lịch sử trò chuyện và lịch sử tham quan:

![Use case khách tham quan](docs/diagrams/uml/H05_use_case_khach.png)

Cơ sở dữ liệu: 18 bảng PostgreSQL cho dữ liệu ghi khi chạy và kho tư liệu SQLite chỉ đọc:

![Thiết kế cơ sở dữ liệu](docs/diagrams/uml/H08_co_so_du_lieu.png)

Pipeline trả lời của trợ lý: hiểu câu hỏi, trả lời từ danh mục bảo tàng hoặc tra tư liệu và kiểm căn cứ:

![Pipeline trợ lý AI](docs/diagrams/uml/H19_kien_truc_tro_ly.png)

| Nhóm | Sơ đồ |
|---|---|
| Kiến trúc | [Tổng quan](docs/diagrams/uml/H01_so_do_tong_quan.png) · [Kiến trúc phần mềm](docs/diagrams/kien_truc_phan_mem.png) · [Kiến trúc phân lớp](docs/diagrams/kien_truc_phan_lop.png) · [Triển khai](docs/diagrams/so_do_trien_khai.png) · [MVC](docs/diagrams/mvc_architecture.png) · [Pipeline trợ lý AI](docs/diagrams/uml/H19_kien_truc_tro_ly.png) |
| Use case | [Tổng quát](docs/diagrams/uml/H04_use_case_tong_quat.png) · [Khách tham quan](docs/diagrams/uml/H05_use_case_khach.png) · [Quản trị viên](docs/diagrams/uml/H06_use_case_quan_tri.png) |
| Lớp và dữ liệu | [Lớp: tài khoản và vé](docs/diagrams/uml/H07a_bieu_do_lop_tai_khoan_ve.png) · [Lớp: nội dung và trợ lý](docs/diagrams/uml/H07b_bieu_do_lop_noi_dung_tro_ly.png) · [Cơ sở dữ liệu](docs/diagrams/uml/H08_co_so_du_lieu.png) · [Trạng thái đơn vé và lượt](docs/diagrams/uml/H09_bieu_do_trang_thai.png) |
| Hoạt động | [Tham quan](docs/diagrams/uml/H10_hoat_dong_tham_quan.png) · [Hỏi đáp](docs/diagrams/uml/H11_hoat_dong_hoi_dap.png) · [Mua vé và soát vé](docs/diagrams/uml/H12_hoat_dong_mua_ve_soat_ve.png) |
| Tuần tự | [Đăng nhập](docs/diagrams/uml/H13_tuan_tu_dang_nhap.png) · [Hỏi đáp](docs/diagrams/uml/H14_tuan_tu_hoi_dap.png) · [Mua vé](docs/diagrams/uml/H15_tuan_tu_mua_ve.png) · [Soát vé](docs/diagrams/uml/H16_tuan_tu_soat_ve.png) · [Thuyết minh](docs/diagrams/uml/H17_tuan_tu_thuyet_minh.png) |
| Kiểm thử | [V-Model gắn với CI/CD](docs/diagrams/v_model_architecture.png) |

## Hướng dẫn chạy

Cần có API key của Groq (tạo tại <https://console.groq.com>) để trợ lý AI trả lời đầy đủ. Không đưa key lên Git.

### Cách 1: chạy trực tiếp

Cần Python 3.10+, Node.js 18+, npm và Docker (để chạy PostgreSQL), trên Linux hoặc macOS.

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

`run.sh` kiểm tra PostgreSQL theo `OPERATIONS_DATABASE_URL` trong `.env`; nếu chưa chạy mà máy có Docker thì tự bật [compose.postgres.yml](compose.postgres.yml) (cổng `127.0.0.1:5433`). Có thể bật tay bằng:

```bash
docker compose -f compose.postgres.yml up -d --wait
```

Nếu đã có PostgreSQL riêng, đổi `OPERATIONS_DATABASE_URL` thành `postgresql+psycopg://user:matkhau@host:5432/tencsdl`. Bảng được tạo tự động khi backend khởi động.

Các lệnh của `run.sh` (xem đầy đủ bằng `./run.sh --help`):

| Lệnh | Việc làm |
|---|---|
| `./run.sh setup-online [--reranker]` | Cài thư viện, tải model và dựng chỉ mục; `--reranker` tải thêm model xếp hạng lại (bge-reranker-v2-m3) |
| `./run.sh run` | Chạy FastAPI và Vite theo cấu hình trong `.env` |
| `./run.sh run-online` | Chạy và dùng model cloud đã cấu hình |
| `./run.sh run-offline` | Chạy chỉ với model cục bộ; cần đặt trước `LLM_PROVIDER=ollama`, `OLLAMA_MODEL=qwen3:4b-instruct-2507-q4_K_M` trong `.env` và tải model bằng `ollama pull` |
| `./run.sh build-index` | Cập nhật chỉ mục vector sau khi sửa kho tư liệu (dừng backend trước) |
| `./run.sh precompute-audio [--languages vi en zh]` | Tạo sẵn file thuyết minh để lần nghe đầu không phải chờ |
| `./run.sh check` | Kiểm tra model và tài nguyên cục bộ |
| `./run.sh run-tests` | Chạy kiểm thử backend và frontend |

### Cách 2: Docker

Cần Docker Compose. Lần build đầu tải khoảng 650 MB model.

```bash
cp museum-guide/backend/.env.example museum-guide/backend/.env   # rồi điền GROQ_API_KEY
docker compose up -d --build
```

Mở <http://localhost:8080>.

### Tạo tài khoản quản trị

Không có tài khoản hay mật khẩu mặc định. Sau khi PostgreSQL đã chạy, dùng lệnh sau và nhập mật khẩu (ít nhất 10 ký tự):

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
3. Vào bảo tàng, xem hoặc bỏ qua video giới thiệu, chọn một địa điểm trên bản đồ, nghe thuyết minh và hỏi trợ lý.
4. Đăng nhập tài khoản quản trị tại `/admin` để xem đơn vé, lượt tham quan và soát vé.

### Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Báo cổng 5173 hoặc 8077 đang bận | Dừng bản đang chạy, hoặc đổi cổng: `WEB_PORT=5174 MG_PORT=8078 ./run.sh run-online` |
| "Không kết nối được PostgreSQL" | Bật Docker rồi chạy lại, hoặc kiểm tra `OPERATIONS_DATABASE_URL` trong `.env` |
| Trợ lý chỉ trả về đoạn tư liệu | Kiểm tra `GROQ_API_KEY`, kết nối mạng và hạn mức Groq |
| Giọng tiếng Việt không phải TinyVoca | Model TinyVoca cần tải riêng, xem [museum-guide/README.md](museum-guide/README.md); khi thiếu, hệ thống dùng Piper |
| Không quét được QR hoặc không dùng được micro khi chạy trên tên miền thật | Trình duyệt chỉ cho dùng camera và micro qua HTTPS; dùng cấu hình production có Caddy |

## Cấu hình

Cấu hình nằm trong `museum-guide/backend/.env`, tạo từ `.env.example`; file mẫu đã có chú thích cho từng biến. Các biến hay dùng:

| Biến | Giá trị trong file mẫu | Ý nghĩa |
|---|---|---|
| `GROQ_API_KEY` | trống | Khóa Groq cho trợ lý AI |
| `LLM_PROVIDER` | `groq` | Nhà cung cấp mô hình: `groq`, `gemini` hoặc `ollama` |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Mô hình chính khi dùng Groq; `GROQ_FALLBACK_MODELS` là danh sách dự phòng |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | trống, `gemini-3.5-flash-lite` | Có khóa thì Gemini làm dự phòng khi Groq lỗi hoặc hết hạn mức; là nhà cung cấp chính khi `LLM_PROVIDER=gemini` |
| `LLM_GPU_HOST`, `LLM_GPU_MODEL` | trống, `qwen3:4b-instruct-2507-q4_K_M` | Máy GPU thuê chạy Ollama, được gọi trước Groq/Gemini; không kết nối được thì tự chuyển sang Groq/Gemini. Để trống `LLM_GPU_HOST` là tắt |
| `OFFLINE_MODE` | `false` | `true`: chỉ dùng model cục bộ (`./run.sh run-offline` tự đặt) |
| `TTS_PROVIDER` | `tinyvoca` | Giọng đọc chính: `tinyvoca` hoặc `piper`; Piper cũng là giọng dự phòng |
| `OPERATIONS_DATABASE_URL` | `postgresql+psycopg://museum:museum-local-dev@127.0.0.1:5433/museum_guide` | CSDL PostgreSQL cho tài khoản, vé, lượt tham quan, lịch sử trò chuyện, nhật ký. Để trống thì dùng tệp SQLite `RUNTIME_DB_PATH` |
| `ADMIN_EMAILS` | trống | Email được làm quản trị (tối đa 2), cách nhau bằng dấu phẩy |
| `REQUIRE_TICKET_ACCESS` | `true` | Bắt buộc có lượt tham quan hợp lệ mới dùng được các API tham quan như trợ lý và thuyết minh |
| `AI_CPU_THREADS` | `2` | Số luồng CPU cho model cục bộ |

## Kiểm thử

Kiểm thử tổ chức theo mô hình chữ V: 3 tầng tự động và 1 tầng nghiệm thu.

| Tầng | Backend (`museum-guide/backend`) | Frontend (`frontend`) |
|---|---|---|
| 1. Unit | `pytest -m unit` | `npm run test:unit` |
| 2. Integration (có PostgreSQL) | `TEST_OPERATIONS_DATABASE_URL=postgresql+psycopg://... pytest -m integration` (không đặt biến thì chạy trên SQLite) | `npm run test:integration` |
| 3. System (luồng đầu-cuối, độ trễ) | `pytest -m system` | — |
| 4. Acceptance | Theo [checklist nghiệm thu](docs/testing/UAT_CHECKLIST.md) | |

Kết quả ngày 23/12/2026, chạy trên PostgreSQL:

| Phần | Unit | Integration | System | Tổng | Đạt |
|---|---|---|---|---|---|
| Backend | 216 | 244 | 21 | 481 | 480 (1 ca bỏ qua vì thiếu thư viện `onnx`) |
| Frontend | 101 | 49 | — | 150 | 150 |

Chạy nhanh tất cả:

```bash
./run.sh run-tests               # test backend và frontend
(cd frontend && npm run build)   # kiểm tra kiểu và build giao diện
```

Tài liệu kiểm thử: [kế hoạch kiểm thử V-Model](docs/testing/V_MODEL_TEST_PLAN.md), [ma trận truy vết yêu cầu (RTM)](docs/testing/RTM.md), [checklist nghiệm thu (UAT)](docs/testing/UAT_CHECKLIST.md).

![Kiểm thử V-Model gắn với CI/CD](docs/diagrams/v_model_architecture.png)

## CI/CD và triển khai

### GitHub Actions

| Workflow | Khi nào chạy | Làm gì |
|---|---|---|
| [CI](.github/workflows/ci.yml) | Pull request vào `main`; CD gọi lại trước khi build | Build frontend; chạy test unit, integration (PostgreSQL 17) và system; kiểm tra file Docker Compose |
| [CD](.github/workflows/cd.yml) | Push vào `main`, hoặc chạy tay | Chạy CI → build 2 image `api` và `web` rồi đẩy lên GHCR → nếu `ENABLE_VPS_DEPLOY=true` thì SSH vào VPS, kéo image mới, khởi động lại và chờ container `api` báo trạng thái healthy |

Để bật deploy, vào *Settings → Secrets and variables → Actions* của repo và đặt:

- Secrets: `VPS_HOST`, `VPS_USER`, `VPS_SSH_KEY`, `VPS_PORT` (mặc định 22).
- Variables: `ENABLE_VPS_DEPLOY=true`.

### Triển khai lên VPS

Cấu hình production trong [compose.prod.yml](compose.prod.yml) gồm 5 dịch vụ: `postgres`, `api`, `web`, `caddy` và `llm-tunnel` (đường hầm SSH tới máy GPU thuê, chỉ chạy khi `.env` có `COMPOSE_PROFILES=gpu`; xem [hướng dẫn máy GPU](deploy/HUONG_DAN_MAY_GPU.md)). PostgreSQL không mở cổng ra ngoài, chỉ `api` trong mạng Docker kết nối được. Image được build sẵn trên GitHub Actions; VPS chỉ kéo về nên không phải tải model khi deploy. Dữ liệu nằm trong Docker volume nên được giữ nguyên qua các lần cập nhật.

```bash
# 1. Chuẩn bị VPS Ubuntu 24.04 (chạy một lần)
sudo bash deploy/setup-vps.sh <ten_user_deploy>

# 2. Trên VPS, trong /opt/thuyetminhbaotang: tạo cấu hình
cp deploy/env.prod.example .env    # điền APP_DOMAIN, PUBLIC_ORIGINS, IMAGE_TAG, AI_CPU_THREADS, POSTGRES_PASSWORD
#    (bỏ trống POSTGRES_PASSWORD thì lần deploy đầu tự sinh mật khẩu ngẫu nhiên)
#    và đặt museum-guide/backend/.env (GROQ_API_KEY, ...) như khi chạy trên máy

# 3. Sao lưu PostgreSQL (pg_dump) lúc 3:00 hằng ngày, giữ bản sao 14 ngày.
#    CD tự thêm dòng này vào crontab của user deploy:
0 3 * * * /opt/thuyetminhbaotang/deploy/backup-postgres.sh >> /opt/thuyetminhbaotang/backups/backup.log 2>&1

# 4. Khi CSDL chưa có admin, mỗi lần deploy CD tạo một link thiết lập admin dùng một lần (24 giờ), chỉ lưu trên VPS:
docker compose -f compose.prod.yml exec api cat /app/data/runtime/admin-setup-link.txt
```

Caddy tự cấp và gia hạn chứng chỉ HTTPS cho `APP_DOMAIN`. HTTPS là bắt buộc vì trình duyệt chặn camera quét QR và micro trên HTTP. Kế hoạch chi tiết, cấu hình VPS mục tiêu và các bước kiểm tra nằm trong [docs/KE_HOACH_TRIEN_KHAI_CICD_VPS.md](docs/KE_HOACH_TRIEN_KHAI_CICD_VPS.md).

## Cấu trúc thư mục

```text
frontend/                        Giao diện web (React)
  public/intro/                  Video giới thiệu và phụ đề vi/en/zh
museum-guide/                    Máy chủ và kho tư liệu
  backend/                       FastAPI: trợ lý AI, giọng đọc, tài khoản, vé
  knowledge_base/                Nội dung đã biên soạn, nguồn, ảnh
  research_sources/              Tài liệu gốc
  data/                          Cơ sở dữ liệu tư liệu và ảnh
  docs/                          Báo cáo đánh giá
  scripts/                       Nhập dữ liệu, đánh giá, dựng video giới thiệu
docs/                            Tài liệu dự án
  images/                        Ảnh giao diện dùng trong README
  diagrams/                      Sơ đồ kiến trúc phần mềm, phân lớp, triển khai, MVC, V-Model
    uml/                         Sơ đồ H01–H17, H19 (.png và .drawio)
  testing/                       Kế hoạch kiểm thử, RTM, checklist nghiệm thu
deploy/                          Script chuẩn bị VPS, sao lưu, mẫu cấu hình production
docker/                          Cấu hình nginx và Caddy
.github/workflows/               CI và CD
tai_lieu_bo_sung/                Tài liệu báo cáo tiến độ, danh mục nguồn
tools/                           Công cụ đóng gói
run.sh                           Cài đặt, chạy, kiểm thử
compose.yml                      Chạy toàn bộ bằng Docker trên máy
compose.postgres.yml             Chỉ chạy PostgreSQL bằng Docker (máy phát triển)
compose.prod.yml                 Chạy production với Caddy
```

## Tài liệu liên quan

| Tài liệu | Nội dung |
|---|---|
| [DAC_TA_YEU_CAU.md](DAC_TA_YEU_CAU.md) | Đặc tả yêu cầu, quy tắc nghiệp vụ, tiêu chí nghiệm thu |
| [museum-guide/README.md](museum-guide/README.md) | Cài đặt chi tiết máy chủ, giọng TinyVoca, nạp và duyệt tư liệu |
| [docs/diagrams/README.md](docs/diagrams/README.md) | Danh sách sơ đồ và cách vẽ lại |
| [docs/testing/](docs/testing/) | Kế hoạch kiểm thử, RTM, UAT |
| [docs/KE_HOACH_TRIEN_KHAI_CICD_VPS.md](docs/KE_HOACH_TRIEN_KHAI_CICD_VPS.md) | Kế hoạch triển khai Docker production và CI/CD |
| [docs/NOI_DUNG_TONG_QUAN_5_KHU_VUC.md](docs/NOI_DUNG_TONG_QUAN_5_KHU_VUC.md) | Nội dung tổng quan các khu vực |
| [docs/ANH_TU_LIEU.md](docs/ANH_TU_LIEU.md) | Danh mục ảnh tư liệu và nguồn |
| [tai_lieu_bo_sung/03_DANH_MUC_LINK_TAI_LIEU.md](tai_lieu_bo_sung/03_DANH_MUC_LINK_TAI_LIEU.md) | Danh mục link tài liệu tham khảo |

## Giới hạn

- Vé và thanh toán chỉ là mô phỏng.
- Trợ lý AI có thể trả lời sai; cần đối chiếu nguồn đi kèm khi dùng cho học tập hay nghiên cứu.
- Phần lớn đoạn trích từ cuốn sách chính là chữ OCR chưa được duyệt tay toàn bộ, có thể còn sai chữ hoặc sai tên riêng.
- Một số hiện vật, ảnh và mốc thời gian còn chờ bổ sung hoặc xác minh nguồn.
