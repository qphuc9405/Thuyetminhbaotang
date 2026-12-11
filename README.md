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

## Người mới tải từ GitHub có chạy được không?

**Có, sau khi cài các phần mềm bên dưới và chạy bước chuẩn bị.** Download ZIP không kèm Python, Node.js, MongoDB server, thư viện đã cài hay API key. Không thể chỉ giải nén rồi mở `index.html`.

| Thành phần | GitHub Download ZIP / git clone | ZIP bàn giao tạo bằng script |
| --- | --- | --- |
| Code, tài liệu, ảnh, video intro | Có | Có |
| Kho lịch sử khôi phục: 64 nguồn, 1007 đoạn tổng, 66 ảnh | Có, `museum-guide/data/published/` | Có thêm snapshot kho đang chạy |
| Chroma, model E5 và giọng Piper | Tạo/tải ở bước chuẩn bị | Có sẵn; bước chuẩn bị tái sử dụng |
| MongoDB server | **Không**, cài hoặc chạy Docker | **Không**, cài hoặc chạy Docker |
| Schema/index MongoDB | Có trong backend, tự tạo khi kết nối DB | Có |
| Dữ liệu khách, mật khẩu, vé, phiên cũ | Không; máy nhận tạo dữ liệu mới | Không |
| API key cloud | Không; người chạy tự điền | Không |

1007 đoạn gồm cả đoạn chờ duyệt; 847 đoạn đủ điều kiện truy xuất, có hồ sơ ảnh. Snapshot đã loại lịch sử chat và thuyết minh phát sinh. Kho gốc 683 đoạn vẫn giữ riêng phục vụ kiểm thử. Không cần tự dựng lại kho từ PDF để chạy thử.

**Cách nhanh nhất nếu máy có Docker:** tạo `museum-guide/backend/.env` từ `.env.example`, điền `GROQ_API_KEY`, chạy `docker compose up -d --build` ở gốc repo rồi mở `http://localhost:8080`. Không cần cài Python, Node.js hay MongoDB. Chi tiết ở [docs/huong-dan/DOCKER.md](docs/huong-dan/DOCKER.md). Các bước dưới đây là cách chạy trực tiếp trên máy bằng `run.sh`.

## Cài đặt từng bước

### 1. Cài phần mềm nền

Khuyến nghị Python **3.12**, Node.js **22**, Git và Docker có Compose. Máy cần Internet lúc cài/tải model và khi hỏi LLM cloud. Nên dành ít nhất 8 GB RAM và 5 GB đĩa trống cho thư viện, model và dữ liệu; đây là mức dự trù, không phải cấu hình tối thiểu đã đo trên mọi máy.

- **Windows:** `run.sh` cần Bash/Linux. Cài [WSL 2 + Ubuntu](https://learn.microsoft.com/en-us/windows/wsl/install) bằng `wsl --install` trong PowerShell chạy quyền Administrator, khởi động lại khi được yêu cầu. Cài [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/), bật WSL integration cho Ubuntu. Sau đó làm các bước tiếp theo trong cửa sổ **Ubuntu**, không dùng CMD/PowerShell. Cài Python/Node trong Ubuntu, không dùng `.venv` hoặc Node của Windows.
- **macOS:** mở Terminal, cài [Homebrew](https://brew.sh/) nếu chưa có. Có thể dùng `brew install python@3.12 node git`. Cài và mở [Docker Desktop cho Mac](https://docs.docker.com/desktop/setup/install/mac-install/). Khi chạy bước chuẩn bị có thể dùng `PYTHON=python3.12 bash run.sh setup-online` để chọn đúng Python.
- **Ubuntu 24.04 / Ubuntu trong WSL:** mở Terminal và chạy:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip nodejs npm git curl unzip build-essential
```

Node.js từ hệ điều hành cần từ 18 trở lên; nếu thấp hơn, cài bản hỗ trợ từ [trang Node.js chính thức](https://nodejs.org/en/download). Với Linux không dùng Docker Desktop, cài [Docker Engine và Compose plugin](https://docs.docker.com/engine/install/ubuntu/) rồi khởi động Docker theo hướng dẫn của Docker.

Kiểm tra trong đúng Terminal sẽ chạy dự án:

```bash
python3 --version
node --version
npm --version
docker --version
docker compose version
```

Python cần từ 3.10; phiên bản đã kiểm thử là 3.12. Nếu không tìm thấy lệnh, hoàn thành cài đặt hoặc mở lại Terminal trước khi tiếp tục. Không cần Ollama, MongoDB Compass, OCR/Tesseract hoặc FFmpeg để chạy web với cấu hình mặc định; Compass là công cụ xem DB tùy chọn.

### 2. Tải và mở đúng thư mục

**Cách dễ đối chiếu: clone bằng Git** (các lệnh sau dùng trong Terminal/Ubuntu):

```bash
git clone https://github.com/qphuc9405/Thuyetminhbaotang.git
cd Thuyetminhbaotang
```

Hoặc chọn **Code → Download ZIP** trên GitHub, giải nén, mở Terminal tại thư mục `Thuyetminhbaotang-main`. Có thể gõ `cd ` rồi kéo thư mục vào Terminal macOS; trong WSL nên clone vào thư mục nhà của Ubuntu (`~/Thuyetminhbaotang`). Chạy `ls`: phải thấy `run.sh`, `frontend`, `museum-guide`, `compose.mongodb.yml`. ZIP GitHub không có `.git`, vẫn chạy được hệ thống; không cần lệnh Git ở các bước sau.

### 3. Tạo cấu hình và điền API key

Từ thư mục có `run.sh`:

```bash
cp museum-guide/backend/.env.example museum-guide/backend/.env
```

**Riêng ZIP bàn giao có `BUNDLE_ENV.example`:** dùng `cp BUNDLE_ENV.example museum-guide/backend/.env` thay lệnh trên để dùng kho/vector trong gói. Không ghi đè `.env` nếu bạn đã cấu hình trước đó.

Mở `museum-guide/backend/.env` bằng trình soạn thảo. Tạo API key tại [Groq Console](https://console.groq.com/keys), rồi sửa đúng hai dòng khi chọn Docker theo bước 4:

```dotenv
GROQ_API_KEY=dan_api_key_cua_ban_vao_day
MONGODB_URI=mongodb://127.0.0.1:27018
```

Giữ các dòng còn lại: `LLM_PROVIDER=groq`, `GROQ_MODEL=openai/gpt-oss-120b`, `OPERATIONS_BACKEND=mongo`, `REQUIRE_TICKET_ACCESS=true`, `OFFLINE_MODE=false`. Lưu file tên chính xác `.env`, tránh `.env.txt`. Không đăng API key hoặc nội dung file này lên GitHub. Không phải nhập key vào giao diện khách.

Chưa có key vẫn có thể thử tài khoản/vé và xem nội dung; chatbot cloud cần key hợp lệ và hạn mức. Không bảo đảm hạn mức miễn phí luôn còn.

### 4. Khởi động MongoDB

**Chọn một cách**, không cần cài cả hai.

**A. Docker (cấu hình sẵn trong repo):** mở ứng dụng Docker Desktop và chờ Docker hoạt động; Linux dùng Docker Engine. Tại thư mục dự án:

```bash
docker compose -f compose.mongodb.yml up -d --wait
docker compose -f compose.mongodb.yml ps
docker compose -f compose.mongodb.yml exec mongodb mongosh --quiet --eval "db.adminCommand('ping')"
```

Kỳ vọng trạng thái `healthy` và kết quả có `ok: 1`. File Compose dùng image `mongo:8.0`, cổng **27018** trên máy nối vào 27017 trong container, chỉ lắng nghe `127.0.0.1`. Vì vậy `.env` phải dùng `mongodb://127.0.0.1:27018`. Volume `museum_mongodb` giữ dữ liệu qua lần dừng/khởi động, không chép dữ liệu cá nhân từ máy tác giả. Docker tải MongoDB ở lần đầu; repo không chứa binary MongoDB. Cách chạy local này không cấu hình tài khoản MongoDB, chỉ dành cho mô phỏng trên máy cá nhân. [Tài liệu MongoDB với Docker](https://www.mongodb.com/docs/v8.0/tutorial/install-mongodb-community-with-docker/)

**B. Đã có MongoDB trên máy:** có thể bỏ Docker, bật dịch vụ MongoDB và giữ `MONGODB_URI=mongodb://127.0.0.1:27017`. Nếu cài native, xem hướng dẫn [macOS](https://www.mongodb.com/docs/v8.0/tutorial/install-mongodb-on-os-x/) hoặc [Ubuntu](https://www.mongodb.com/docs/v8.0/tutorial/install-mongodb-on-ubuntu/) phù hợp phiên bản hệ điều hành. `run.sh` có thể mở MongoDB local khi tìm thấy `mongod` trong PATH và cổng chưa dùng; script không tự tải/cài MongoDB server.

Không cần tự tạo collection hay import SQL vào MongoDB. Backend tự tạo schema/index nghiệp vụ khi khởi động; database có tên `museum_guide_operations`.

### 5. Chuẩn bị thư viện, model và vector (lần đầu)

```bash
bash run.sh setup-online
```

Chờ lệnh kết thúc và hiện **Chuẩn bị xong**. Script tạo `.venv`, cài Python dependencies, chạy `npm ci`, tải E5/Piper còn thiếu và dựng Chroma từ kho lịch sử đã có. Bước này **không cần MongoDB đang chạy** và không tải LLM 120B về máy. Lần đầu có thể mất nhiều phút tùy mạng/máy; không đóng Terminal giữa lúc tải. ZIP bàn giao tái sử dụng model có sẵn.

Không copy `.venv` hoặc `node_modules` từ máy khác. Không dùng `sudo` trước `bash run.sh`. Nếu lỗi tải model/mạng, khắc phục kết nối rồi chạy lại cùng lệnh; không cần xóa dữ liệu.

### 6. Chạy hệ thống

```bash
bash run.sh run-online
```

Giữ Terminal này mở. Chờ dòng `Ứng dụng: http://localhost:5173`, sau đó mở trình duyệt tại **http://localhost:5173**. Backend ở 8077; frontend ở 5173; MongoDB Docker ở 27018. Nếu chưa đăng nhập, web đưa bạn về đăng nhập. Không dùng `file://` hoặc mở trực tiếp `frontend/index.html`.

Có thể kiểm tra ở Terminal khác:

```bash
curl -fsS http://localhost:5173/mg/api/health
```

Kỳ vọng `status: ok`, `operations.backend: mongo`, `dense_ready: true`, ba ngôn ngữ Piper đều `true`. Mục LLM `configured: true` chỉ xác nhận đã điền key, không chứng minh key/hạn mức hợp lệ; cần hỏi thử chatbot.

### 7. Tạo admin và thử luồng đầu tiên

Mở **Terminal thứ hai**, vào cùng thư mục dự án và chạy (đổi email ví dụ thành email muốn dùng):

```bash
(cd museum-guide/backend && ../../.venv/bin/python -m app.account_admin admin@example.com)
```

Nhập mật khẩu ít nhất 10 ký tự hai lần. Terminal không hiện ký tự lúc nhập mật khẩu là bình thường. Sau thông báo tạo thành công, mở **http://localhost:5173/admin** và đăng nhập. Không có mật khẩu admin mặc định. Tạo admin trước với email riêng, không dùng lại email khách đã đăng ký.

Để thử khách: mở cửa sổ ẩn danh, đăng ký tài khoản khác → `/tickets` → mua vé cho **hôm nay** → hoàn tất thanh toán demo → vào bảo tàng → bỏ qua hoặc xem intro → mở một khu và kiểm tra số đã tham quan → kiểm tra vé/lượt tương ứng trong admin. Khách mới chưa có vé sẽ đến trang mua vé, đây là hành vi đúng. Sau 5 phút sẽ dùng lượt tiếp nếu có/bật tự gia hạn, hoặc quay về `/tickets`.

Nếu quét QR bằng điện thoại, `localhost` trên điện thoại trỏ vào điện thoại, không phải máy tính. Quy trình local ở đây dùng camera máy đang mở web hoặc mở trang demo theo QR trên cùng máy. Chưa cấu hình HTTPS/LAN và camera điện thoại trong hướng dẫn này.

### 8. Dừng và mở lại lần sau

Ở Terminal chạy web, nhấn **Ctrl+C** để dừng frontend/backend. Nếu dùng Docker và muốn dừng MongoDB:

```bash
docker compose -f compose.mongodb.yml stop
```

Lần sau, mở Docker Desktop (nếu dùng), vào thư mục dự án và chạy:

```bash
docker compose -f compose.mongodb.yml up -d --wait
bash run.sh run-online
```

Không cần đăng ký lại hay mua lại vé chưa hết hạn. Nếu dùng MongoDB native, chỉ cần bật dịch vụ rồi chạy web. Không chạy `docker compose -f compose.mongodb.yml down -v` (hay `docker compose down -v` với bản Docker đầy đủ) nếu muốn giữ tài khoản/vé: tùy chọn `-v` xóa volume dữ liệu.

## Gỡ lỗi thường gặp

| Thông báo/hiện tượng | Cách xử lý |
| --- | --- |
| `bash`/`./run.sh` không chạy trong Windows | Dùng Ubuntu WSL 2; không chạy từ CMD/PowerShell. `bash run.sh ...` không cần quyền executable. |
| `Permission denied` khi chạy script | Dùng `bash run.sh run-online`, hoặc `chmod +x run.sh`. |
| `No such file`, không thấy `run.sh` | Đang sai thư mục. `cd` vào thư mục vừa clone/giải nén; `ls` phải thấy `run.sh`. |
| Thiếu `venv`/`ensurepip` | Ubuntu: cài `python3-venv`, xóa riêng môi trường `.venv` vừa tạo lỗi nếu cần rồi chạy setup lại. |
| `Chưa có môi trường` / thư viện chưa chuẩn bị | Chạy `bash run.sh setup-online` và đợi thành công trước. |
| Không tìm thấy `mongod` / không kết nối được MongoDB | Nếu Docker: mở Docker, chạy Compose, kiểm tra `ps` và URI cổng 27018. Nếu native: bật dịch vụ, kiểm tra cổng 27017/PATH. Compass không phải MongoDB server. |
| Docker chưa chạy / quyền socket | Mở Docker Desktop; Linux đối chiếu hướng dẫn Docker Engine về quyền người dùng, không chạy toàn bộ dự án bằng sudo. |
| Cổng 5173/8077 bận | Dừng instance web cũ bằng Ctrl+C. Không mở hai `run.sh` cùng cổng. Nếu chủ động đổi `WEB_PORT`, cần sửa `CORS_ORIGINS` trong `.env` theo địa chỉ/cổng frontend mới để QR và quyền ghi hoạt động. |
| `dense_ready=false` / thiếu giọng đọc | Kiểm tra mạng và chạy lại `bash run.sh setup-online`; không xóa kho lịch sử. |
| Chatbot báo lỗi key/hạn mức | Kiểm tra `GROQ_API_KEY`, tài khoản/hạn mức tại Groq; sửa `.env` rồi dừng/chạy lại web. |
| Admin không đăng nhập được | Tạo admin bằng CLI; tài khoản khách không tự có quyền admin. |
| Web chuyển về vé sau vài phút | Đúng quy tắc 300 giây; mua/thanh toán thêm lượt mô phỏng cho hôm nay nếu cần. |

## Luồng khách và vé mô phỏng

1. Khách đăng ký/đăng nhập; server cấp cookie phiên HttpOnly. Chưa đăng nhập sẽ được đưa về trang đăng nhập.
2. Đặt ngày, loại vé, số lượng ở `/tickets`. Quét QR thanh toán demo bằng camera hoặc mở trang demo theo QR. Đây là mô phỏng, không chuyển tiền thật; camera cần localhost hoặc HTTPS và quyền truy cập.
3. Thanh toán thành công cập nhật ví vé phía khách và admin qua SSE. QR thanh toán và QR soát vé có mục đích riêng.
4. Mỗi đơn vị vé đã thanh toán cấp **một lượt 300 giây**. Thời gian bắt đầu khi vào bảo tàng, không bắt đầu khi thanh toán. Tải lại trang không đặt lại hạn vé.
5. Hết 5 phút, nếu bật tự dùng vé tiếp và còn lượt hợp lệ trong ngày, hệ thống dùng lượt tiếp theo; nếu không, chuyển về `/tickets`. Vé đã kích hoạt được dùng hết 300 giây kể cả qua nửa đêm; vé chưa dùng của ngày cũ hết hiệu lực.
6. Menu tài khoản hiện thông tin cá nhân, quản lý vé, số phút/giây còn lại và thanh phần trăm.

MongoDB lưu tài khoản, phiên, đơn vé, ví lượt, hành trình và nhật ký nghiệp vụ. Cấp lượt dùng thao tác nguyên tử, tránh nhiều tab trừ vé hoặc gia hạn trùng. Quyền admin được kiểm tra phía API.

## Intro và tiến độ tham quan

Màn chào gọi tên khách, có lộ trình gợi ý và video giới thiệu khoảng 2 phút (13 cảnh: lịch sử đôi bờ và các tính năng của ứng dụng, nhạc nền tự tổng hợp, phụ đề Việt, Anh, Trung; thêm giọng đọc Piper khi có model). Có nút bỏ qua và xem lại trong menu tài khoản. Intro vẫn tính trong thời gian vé.

Mỗi lần vào/tải lại trang bảo tàng tạo hành trình riêng **0/5** gắn tài khoản trong MongoDB. Chuyển khu hoặc quay về bản đồ giữ tiến độ trong hành trình; mở một khu nhiều lần chỉ tính một lần. Xem lại intro hoặc tự dùng vé tiếp không reset tiến độ. Không dùng bộ đếm localStorage chung giữa người dùng.

Các khu Cầu, Kỳ đài, Tượng đài và Nhà Liên hợp dùng phong cách phòng trưng bày với khung ảnh, bảng chú thích, nền gỗ/đồng và nội dung có nguồn. Video dựng từ tài nguyên minh họa sẵn có, không phải phim tư liệu lịch sử.

## RAG và dữ liệu

- **LLM viết câu trả lời**, bám sát câu khách hỏi theo phong thái hướng dẫn viên; RAG cung cấp bằng chứng và trích dẫn. Không ghép đáp án cố định thay cho model trong chế độ hướng dẫn viên.
- Tiền xử lý câu hỏi chuẩn hóa Unicode/khoảng trắng/bí danh có kiểm soát, giữ phủ định, năm và số liệu. Phân tích loại câu hỏi, ngữ cảnh khu/hiện vật và thời kỳ trước truy xuất.
- Truy xuất hybrid BM25 + TF-IDF ký tự + E5 đa ngôn ngữ ONNX/Chroma, hợp nhất RRF. Giữ tiền tố `query:`/`passage:`; reranker tắt mặc định. Đổi model/chiến lược nhúng phải dựng lại chỉ mục.
- SQLite lưu kho lịch sử, quan hệ nguồn và ảnh; MongoDB lưu nghiệp vụ khách/vé. SQLite runtime riêng lưu chat/biên tập. Không gộp dữ liệu tài khoản vào kho vector lịch sử.
- Template dùng kho lịch sử đã làm sạch `museum-guide/data/published/museum-guide.db`; kho gốc `data/museum.db` giữ riêng. Chroma được dựng khi setup. Không đồng nhất điểm nghiệm thu cũ với chất lượng LLM cloud hiện tại.
- Nguồn chưa duyệt, OCR và số liệu lịch sử còn bất đồng cần tiếp tục rà soát. Xem `docs/bao-cao/rag-chatbot/RAG_RECOVERY_REPORT.txt`, `docs/bao-cao/rag-chatbot/LLM_FIRST_GUIDE_REPORT.txt`, `docs/bao-cao/rag-chatbot/GROQ_RUNTIME_REPORT.txt`.

## Bản đồ thư mục

```text
README.md, README_BAN_GIAO.md, CLAUDE.md   Ba file nên đọc đầu tiên
run.sh, compose.mongodb.yml                Khởi động, kiểm tra hệ thống; MongoDB cục bộ
Dockerfile, compose.yml, docker/            Bản Docker đầy đủ: nginx + FastAPI + MongoDB (docs/huong-dan/DOCKER.md)
frontend/                                  React + TypeScript + Vite (giao diện đang chạy)
museum-guide/backend/                      FastAPI, RAG, tài khoản và nghiệp vụ MongoDB
museum-guide/knowledge_base/               Hồ sơ nguồn, khu, hiện vật và ảnh
museum-guide/research_sources/             Tài liệu gốc và danh mục nguồn
museum-guide/data/                         Kho SQLite, ảnh; model/chỉ mục/runtime ngoài Git
museum-guide/scripts/                      Nhập kho, đánh giá RAG, kiểm tra luồng, dựng video
museum-guide/tests/evaluation/             Bộ câu hỏi đánh giá RAG
museum-guide/docs/                         Kết quả đánh giá cũ do script ghi ra
tools/                                     Đóng gói bàn giao, xuất kho, làm sạch ảnh nền (xem tools/README.md)
docs/                                      Hướng dẫn, đặc tả, nhật ký, báo cáo, prompt (mục lục: docs/README.md)
  huong-dan/  dac-ta-thiet-ke/  lo-trinh-nhat-ky/  bao-cao/  prompt/  frontend/
tai_lieu_bo_sung/                          Yêu cầu, sơ đồ UML/CSDL, mockup UI, ảnh tham chiếu, danh mục link tư liệu
```

`backend/` ở gốc và `museum-guide/frontend/` (bản cũ) đã xoá ngày 10/12/2026; Git vẫn giữ lịch sử. Vite proxy `/mg/*` sang FastAPI và bỏ tiền tố `/mg`.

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

Nghiệm thu tính năng trước đợt cài mới: **223 test backend, 79 test frontend và 18 kiểm tra tích hợp đạt**; build TypeScript/Vite thành công. Kiểm tra đủ 300 giây đã ghi trong `docs/bao-cao/ve-tai-khoan/WORKSPACE_FIVE_MINUTE_REPORT.txt`. Intro được kiểm metadata/khung hình video và DOM; chưa xác nhận trực quan toàn bộ giao diện mới do công cụ trình duyệt không kết nối được.

## Kiểm tra cài mới ngày 01/12/2026

Đã thử thư mục nguồn không có `.git`, `.env` cũ hoặc `node_modules`: cài requirements trong môi trường Python 3.12 mới, chạy `npm ci`, tạo cấu hình và dựng 812 vector khi MongoDB chưa chạy. Model E5/Piper tái sử dụng từ bản tải trước, không đo lại lượt tải model từ đầu. Sau đó chạy `run.sh` với MongoDB native ở cổng riêng: 12 kiểm tra luồng admin/khách/vé/QR/ảnh/RAG/intro đạt; **224 test backend (bật kiểm thử MongoDB thật), 79 test frontend và build đạt**.

Đã bổ sung kiểm thử tái sử dụng model, sửa bước setup không phụ thuộc MongoDB, sửa lỗi thoát Bash 3 trên macOS và kiểm tra mã nguồn khi không có Git. Docker Compose đã kiểm tra YAML/port/volume/healthcheck; chưa chạy container thực tế vì máy kiểm thử không có Docker. Chưa chạy trực tiếp trên Windows/Ubuntu trong đợt này. Hướng dẫn cài Docker/WSL dẫn đến tài liệu chính thức ở trên.

## Đóng gói bàn giao

```bash
.venv/bin/python tools/package_handover.py --output ~/Downloads/Thuyetminhbaotang_ban_giao_updated.zip
```

Script đóng gói các file đã theo dõi bởi Git, kho RAG đang dùng, E5/Piper và manifest SHA-256. Không kèm `.git`, `.venv`, `node_modules`, `.env`, MongoDB server, cache chat/âm thanh, database tài khoản/vé hoặc link thiết lập admin. Có file Compose để tải/chạy MongoDB trên máy nhận. Không ghi đè ZIP gốc.

Sau khi giải nén ZIP, xem `README_BAN_GIAO.md`; copy `BUNDLE_ENV.example` vào `museum-guide/backend/.env`, điền API key rồi chạy `./run.sh setup-online` và `./run.sh run-online`. Model/checkpoint và DB nghiệm thu được đưa trong ZIP, không đưa file model lớn lên GitHub. Thư viện cần cài phù hợp hệ điều hành máy nhận.

Xem model card/điều khoản phân phối Piper và tài liệu nguồn trước khi dùng ngoài mô phỏng: các giọng dùng dữ liệu VAIS1000, Lessac và HuaYan với điều khoản khác nhau. Các báo cáo nghiệm thu lịch sử được giữ để đối chiếu, không phải tất cả đều mô tả phiên bản hiện tại.
