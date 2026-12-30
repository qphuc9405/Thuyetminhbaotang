# Vĩ tuyến 17 · Di sản số

Hệ thống tham quan bảo tàng số và trợ lý thuyết minh đa ngôn ngữ về Khu di tích Đôi bờ Hiền Lương – Bến Hải.

Tư liệu về giới tuyến Hiền Lương – Bến Hải nằm rải rác trong sách, ảnh, bài viết và văn kiện. Đề tài gom những tư liệu đó thành một chuyến tham quan trên web: khách chọn địa điểm trên bản đồ, đọc và nghe thuyết minh, xem ảnh tư liệu, rồi hỏi trợ lý AI và nhận câu trả lời có dẫn nguồn. Giao diện có tiếng Việt, Anh và Trung.

**Bản đang chạy:** <https://baotanghienluong.online>. Cần đăng ký tài khoản và đặt vé mô phỏng (không thu tiền) để vào tham quan.

![Bản đồ tổng quan 6 địa điểm, hành trình tham quan và trợ lý thuyết minh](docs/images/ban-do.jpg)

![Trang Cầu Lịch sử Hiền Lương: ảnh tư liệu, thanh thuyết minh, câu chuyện và hướng dẫn viên](docs/images/cau-hien-luong.jpg)

## Mục lục

- [Chức năng chính](#chức-năng-chính)
- [User story](#user-story)
- [Yêu cầu chức năng](#yêu-cầu-chức-năng)
- [Yêu cầu phi chức năng](#yêu-cầu-phi-chức-năng)
- [Kiến trúc và công nghệ](#kiến-trúc-và-công-nghệ)
- [Hướng dẫn chạy](#hướng-dẫn-chạy)
- [CI/CD và triển khai](#cicd-và-triển-khai)
- [Cấu trúc thư mục](#cấu-trúc-thư-mục)
- [Giới hạn](#giới-hạn)

## Chức năng chính

- **Tham quan 6 địa điểm:** Cầu Lịch sử Hiền Lương, Nhà trưng bày Vĩ tuyến 17, Kỳ đài Hiền Lương, Tượng đài Khát vọng thống nhất, Nhà Liên hợp, Đồn Công an Hiền Lương. Danh sách địa điểm lọc được theo bờ Bắc và bờ Nam.
- **Video giới thiệu** trước khi vào bảo tàng, có phụ đề tiếng Việt, Anh, Trung và bỏ qua được.
- **Thuyết minh bằng giọng đọc**, có nhân vật hướng dẫn riêng cho từng địa điểm.
- **Trợ lý AI** trả lời dựa trên kho tư liệu, kèm nguồn và ảnh liên quan. Khi câu hỏi viết rõ bằng tiếng Việt, Anh hoặc Trung, trợ lý trả lời đúng ngôn ngữ đó; nếu không, trả lời theo ngôn ngữ giao diện.
- **Hỏi đường trong bảo tàng:** với câu như "bảo tàng có gì về …", "… nằm ở đâu" hay "tôi thích chuyện về …", trợ lý trả lời từ danh mục trưng bày và kèm nút "Đi tới" mở đúng mục.
- **Tài khoản và vé:** đặt vé, thanh toán bằng mã QR VNPAY (Sandbox) hoặc QR mô phỏng khi chưa cấu hình VNPAY, mỗi lượt tham quan mặc định 5 phút. Không thu tiền thật.
- **Lịch sử theo tài khoản:** trợ lý lưu các cuộc trò chuyện của từng khách để xem lại, mở lại hỏi tiếp hoặc xóa; trang vé có lịch sử tham quan (giờ vào, giờ kết thúc từng lượt). Quản trị viên không xem được lịch sử trò chuyện của khách.
- **Trang quản trị:** tài khoản, đơn vé, lượt đang tham quan, soát vé bằng camera hoặc nhập mã, nội dung, cấu hình và nhật ký.
- **Dùng được trên điện thoại** (màn hình từ 390 px) và cài được như ứng dụng (PWA).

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
| FR-10 | Đặt vé theo ngày, loại vé và số lượng; thanh toán bằng QR qua VNPAY Sandbox hoặc mô phỏng; hủy đơn | US-07 |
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

## Kiến trúc và công nghệ

| Phần | Công nghệ |
|---|---|
| Giao diện | React, TypeScript, Vite; PWA |
| Máy chủ | Python, FastAPI |
| Dữ liệu | SQLite (kho tư liệu), PostgreSQL 17, 18 bảng (tài khoản, vé, lượt tham quan, lịch sử trò chuyện, nhật ký), chỉ mục vector numpy (tìm kiếm ngữ nghĩa). Chỉ dùng CSDL quan hệ, không dùng NoSQL |
| Trợ lý AI | RAG: BM25, TF-IDF và embedding E5 đa ngôn ngữ; viết câu trả lời bằng Qwen3 4B (Ollama trên máy GPU thuê, đặt qua `LLM_GPU_HOST`), Groq `openai/gpt-oss-120b` tra tư liệu và dự phòng, rồi tới Gemini; mỗi câu trả lời được kiểm tra nguồn, con số và năm trước khi hiện bản chính thức; chưa đặt `LLM_GPU_HOST` thì Groq viết câu trả lời |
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

Kiến trúc tổng thể (Hình 3.1 trong báo cáo):

![Kiến trúc tổng thể của hệ thống](docs/diagrams/uml/kien_truc_tong_the.png)

Triển khai trên máy chủ ảo:

![Sơ đồ triển khai](docs/diagrams/uml/H03_so_do_trien_khai.png)

Ứng dụng tổ chức theo mô hình MVC: View là giao diện React, Controller là các router FastAPI, Model là các dịch vụ RAG, giọng đọc, vé cùng dữ liệu SQLite (kho tư liệu) và PostgreSQL (nghiệp vụ).

![Kiến trúc ứng dụng theo MVC](docs/diagrams/uml/mvc_architecture.png)

## Hướng dẫn chạy

Cần Git, Docker và một API key của Ollama Cloud (tạo tại <https://ollama.com/settings/keys>, trả tiền theo token). Không đưa key lên Git.

```bash
git clone https://github.com/qphuc9405/Thuyetminhbaotang.git
cd Thuyetminhbaotang
cp museum-guide/backend/.env.example museum-guide/backend/.env   # mở file và điền OLLAMA_API_KEY
```

**Cách 1: Docker.** Lần đầu tải khoảng 650 MB model.

```bash
docker compose up -d --build
```

Mở <http://localhost:8080>.

**Cách 2: chạy trực tiếp** trên Linux hoặc macOS, cần thêm Python 3.10+ và Node.js 18+. PostgreSQL được tự bật bằng Docker.

```bash
./run.sh setup-online    # chỉ cần chạy lần đầu
./run.sh run-online
```

Mở <http://localhost:5173>, nhấn `Ctrl+C` để dừng. Giọng TinyVoca phải tải riêng theo [museum-guide/README.md](museum-guide/README.md); khi thiếu, hệ thống đọc bằng Piper. Các lệnh khác: `./run.sh --help`.

Thử key và xem số dư: `cd museum-guide/backend && ../../.venv/bin/python ../scripts/check_ollama_cloud.py`. Muốn dùng nguồn khác thì đổi `LLM_PROVIDER` thành `groq` hoặc `gemini` rồi điền key tương ứng.

**Tạo tài khoản quản trị** (không có tài khoản mặc định), nhập mật khẩu ít nhất 10 ký tự khi được hỏi:

```bash
# Docker
docker compose exec api python -m app.account_admin admin@example.com --name "Họ và tên"

# Chạy trực tiếp
(cd museum-guide/backend && ../../.venv/bin/python -m app.account_admin admin@example.com --name "Họ và tên")
```

**Dùng thử:** đăng ký tại `/register`, đặt vé cho hôm nay và thanh toán tại `/tickets`, rồi vào bảo tàng. Trang quản trị ở `/admin`.

**Bật thanh toán VNPAY Sandbox** (tùy chọn): đăng ký tài khoản test tại <https://sandbox.vnpayment.vn/devreg>, rồi điền vào `museum-guide/backend/.env` và khởi động lại:

```bash
VNPAY_TMN_CODE=...
VNPAY_HASH_SECRET=...
VNPAY_CONFIRM_ON_RETURN=true   # chỉ dùng khi chạy trên localhost
```

Khi chạy trên máy chủ, để `VNPAY_CONFIRM_ON_RETURN=false` và khai báo với VNPAY địa chỉ nhận IPN `https://<tên miền>/mg/api/tickets/vnpay/ipn`. Để trống hai mã đầu thì hệ thống dùng thanh toán mô phỏng.

## CI/CD và triển khai

### GitHub Actions

| Workflow | Khi nào chạy | Làm gì |
|---|---|---|
| [CI](.github/workflows/ci.yml) | Pull request vào `main`; CD gọi lại trước khi build | Build frontend; chạy test unit, integration (PostgreSQL 17) và system; kiểm tra file Docker Compose |
| [CD](.github/workflows/cd.yml) | Push vào `main`, hoặc chạy tay | Chạy CI → build 2 image `api` và `web` rồi đẩy lên GHCR → nếu `ENABLE_VPS_DEPLOY=true` thì SSH vào VPS, kéo image mới, khởi động lại và chờ container `api` báo trạng thái healthy |

Để bật deploy, vào *Settings → Secrets and variables → Actions* của repo và đặt:

- Secrets: `VPS_HOST`, `VPS_USER`, `VPS_SSH_KEY`, `VPS_PORT` (mặc định 22).
- Variables: `ENABLE_VPS_DEPLOY=true`.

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
  diagrams/                      Danh sách sơ đồ
    uml/                         Sơ đồ kiến trúc, UML, CSDL, V-Model (.png và .drawio)
  testing/                       Kế hoạch kiểm thử, RTM, checklist nghiệm thu
database/                        SQL: cấu trúc 18 bảng, dữ liệu mẫu, truy vấn tiêu biểu
deploy/                          Script chuẩn bị, sao lưu, chuyển VPS, máy GPU; mẫu cấu hình production
docker/                          Cấu hình nginx và Caddy
.github/workflows/               CI và CD
tai_lieu_bo_sung/                Tài liệu báo cáo tiến độ, danh mục nguồn
tools/                           Công cụ đóng gói
run.sh                           Cài đặt, chạy, kiểm thử
compose.yml                      Chạy toàn bộ bằng Docker trên máy
compose.postgres.yml             Chỉ chạy PostgreSQL bằng Docker (máy phát triển)
compose.prod.yml                 Chạy production với Caddy
```

## Giới hạn

- Thanh toán mới dừng ở VNPAY Sandbox, chưa thu tiền thật; hoàn tiền phải làm thủ công. Đã trả thử thành công trên localhost; chưa thử IPN trên máy chủ thật và chưa thử quét mã bằng điện thoại.
- Mỗi tab đang đăng nhập giữ một kết nối PostgreSQL; khi có khoảng 15 tab mở cùng lúc, các API tài khoản và vé có thể ngừng trả lời. Lỗi đã biết, chưa sửa.
- Trợ lý AI có thể trả lời sai; cần đối chiếu nguồn đi kèm khi dùng cho học tập hay nghiên cứu.
- Phần lớn đoạn trích từ cuốn sách chính là chữ OCR chưa được duyệt tay toàn bộ, có thể còn sai chữ hoặc sai tên riêng.
- Một số hiện vật, ảnh và mốc thời gian còn chờ bổ sung hoặc xác minh nguồn.
