# Kế hoạch triển khai Docker Production & CI/CD (GitHub Actions → VPS)

Tài liệu này mô tả lộ trình đưa hệ thống **Vĩ tuyến 17 · Di sản số** lên máy chủ thật theo nguyên tắc: **hoàn tất toàn bộ phần setup và kiểm chứng trên GitHub trước, kết nối với VPS ở bước cuối cùng**.

---

## 1. Kiến trúc triển khai & Thông số mục tiêu

### Cấu hình VPS mục tiêu
- **CPU:** 2 Core Intel Xeon Gold (`AI_CPU_THREADS=2`)
- **RAM:** 4 GB DDR4 ECC (+ 2 GB Swap dự phòng)
- **Ổ cứng:** 30 GB SSD NVMe RAID 10
- **Mạng:** 100 Mbps, không giới hạn băng thông
- **Hệ điều hành:** Ubuntu 24.04 LTS

### Luồng tự động hóa (CI/CD)

```text
Push / Merge vào nhánh main
        │
        ▼
GitHub Actions
 ├─ 1. CI (ci.yml): Test Frontend (tsc, vite build, vitest) + Backend (pytest + PostgreSQL 17)
 ├─ 2. Build & Push (cd.yml): Build 2 Docker image (web, api) có cache GHA → đẩy lên GHCR
 └─ 3. Deploy (cd.yml, bật khi ENABLE_VPS_DEPLOY=true):
       SSH vào VPS → pull image mới → docker compose up -d → dọn image cũ → check /mg/api/health
        │
        ▼
VPS (/opt/thuyetminhbaotang)
 └─ Caddy (80/443, HTTPS tự động) → web (nginx:80) → /mg/* → api (FastAPI:8077) → postgres (PostgreSQL 17)
```

**Lưu ý kiến trúc:**
- **Không build Docker trên VPS**: Image `api` tải ~650 MB model (Piper + E5 ONNX) và dựng chỉ mục vector khi build, nên build trên GitHub Actions (có Buildx cache) rồi VPS chỉ `pull` giúp deploy nhanh (~15–30 giây) và không ảnh hưởng tải VPS.
- **HTTPS bắt buộc**: Tính năng quét mã QR (`QrCamera.tsx`) và micro hỏi trợ lý AI bị trình duyệt chặn trên HTTP khi chạy tên miền thật; Caddy tự động cấp & gia hạn chứng chỉ SSL Let's Encrypt.
- **Giữ nguyên dữ liệu khi cập nhật**: Dữ liệu tài khoản, vé, lượt tham quan và cache audio nằm trong Docker named volumes (`postgres_data`, `api_runtime`, `api_audio`, `api_thumbs`).

---

## 2. Giai đoạn 1: Setup toàn bộ cấu hình Production & CI/CD trong repo *(Làm trước — chưa cần VPS)*

Mục tiêu: Hoàn thiện toàn bộ file cấu hình Docker production, HTTPS, script cài VPS và GitHub Actions workflows ngay trong repository.

### 2.1. Docker Production & Reverse Proxy
- [x] Tạo `compose.prod.yml` (kế thừa cấu trúc từ `compose.yml`):
  - Dùng pre-built image từ GHCR thay vì `build:`:
    - `ghcr.io/qphuc9405/thuyetminhbaotang-api:${IMAGE_TAG:-latest}`
    - `ghcr.io/qphuc9405/thuyetminhbaotang-web:${IMAGE_TAG:-latest}`
  - Service `postgres`: `postgres:17-alpine`, `shared_buffers=256MB`, `max_connections=50`, không mở cổng ra ngoài; mật khẩu `POSTGRES_PASSWORD` trong `.env` (CD tự sinh nếu thiếu).
  - Service `api`: đặt `AI_CPU_THREADS=2`, đọc biến bí mật từ `museum-guide/backend/.env`, giữ nguyên 3 volume (`api_runtime`, `api_audio`, `api_thumbs`).
  - Service `web`: bỏ `ports` ra host, chỉ chạy trong mạng nội bộ Docker.
  - Service `caddy`: `caddy:2-alpine`, mở port `80:80` và `443:443`, mount `docker/Caddyfile`, volume `caddy_data` và `caddy_config`.
- [x] Tạo `docker/Caddyfile`:
  - Nhận tên miền qua biến `{$APP_DOMAIN}` và `reverse_proxy web:80` (tắt buffer để SSE chat stream `/mg/*` hoạt động mượt).
- [x] Tạo `deploy/env.prod.example`:
  - Đặt tên không có dấu chấm ở đầu (để không bị luật `.env.*` trong `.gitignore` bỏ qua).
  - Khai báo mẫu cho `APP_DOMAIN`, `PUBLIC_ORIGINS`, `IMAGE_TAG` và ghi chú các biến cần điền trong `museum-guide/backend/.env` (`GROQ_API_KEY`, `GEMINI_API_KEY`, `TTS_PROVIDER=piper` hoặc `azure`, `ADMIN_EMAILS`).

### 2.2. GitHub Actions Workflows
- [x] Tạo `.github/workflows/ci.yml` (chạy khi `push` hoặc mở `pull_request` vào `main`):
  - Job `frontend`: Node 22 → `npm ci` → `npm run build` (`tsc --noEmit && vite build`) → `npm test` (`vitest run`).
  - Job `backend`: Python 3.12 + service container `postgres:17-alpine` → cài thư viện → chạy `pytest` (đặt `TEST_OPERATIONS_DATABASE_URL` để test nghiệp vụ chạy trên PostgreSQL thật).
  - Job `compose-check`: kiểm tra hợp lệ `docker compose -f compose.prod.yml config`.
- [x] Tạo `.github/workflows/cd.yml` (chạy khi `push` lên `main` hoặc chạy tay `workflow_dispatch`):
  - Job `test`: đảm bảo kiểm thử pass trước khi build & deploy.
  - Job `build-and-push`: dùng `docker/setup-buildx-action` + `docker/build-push-action` với `cache-from/cache-to: type=gha`, đăng nhập `ghcr.io` bằng `GITHUB_TOKEN`, push 2 image `web` và `api` với tag `latest` và `sha-<commit>`.
  - Job `deploy`: gắn điều kiện `if: vars.ENABLE_VPS_DEPLOY == 'true'` để tự động bỏ qua khi chưa có VPS. Khi bật, job sẽ SSH vào VPS → đồng bộ `compose.prod.yml` và `docker/Caddyfile` → `docker compose -f compose.prod.yml pull` → `docker compose -f compose.prod.yml up -d --remove-orphans` → `docker image prune -f` → kiểm tra healthcheck `/mg/api/health`.

### 2.3. Script tiện ích cho VPS
- [x] Tạo `deploy/setup-vps.sh`:
  - Tạo 2 GB Swap trên SSD NVMe.
  - Cấu hình tường lửa UFW chỉ mở port `22`, `80`, `443`.
  - Cài Docker Engine và Docker Compose plugin.
  - Tạo sẵn thư mục `/opt/thuyetminhbaotang` và `/opt/thuyetminhbaotang/backups`.
- [x] Tạo `deploy/backup-postgres.sh`:
  - Chạy `docker compose -f compose.prod.yml exec -T postgres pg_dump -U museum -d museum_guide --format=custom` lưu vào `/opt/thuyetminhbaotang/backups/` và tự xóa bản sao lưu cũ hơn 14 ngày.

### 2.4. Kiểm tra cục bộ trước khi đẩy lên GitHub
- [x] Kiểm tra cú pháp YAML của workflows và `docker compose -f compose.prod.yml config`.
- [x] Chạy `./run.sh run-tests` (hoặc test frontend/backend riêng) để xác nhận code hiện tại đều xanh.

---

## 3. Giai đoạn 2: Kiểm chứng trên GitHub *(Vẫn chưa cần VPS)*

Mục tiêu: Đảm bảo toàn bộ pipeline CI và build/push GHCR hoạt động trơn tru trước khi thuê VPS.

- [x] Commit và push bộ file của Giai đoạn 1 lên GitHub.
- [x] Kiểm tra tab **Actions**:
  - Workflow `ci.yml` chạy xanh cả `frontend`, `backend` (kèm PostgreSQL) và `compose-check`.
  - Workflow `cd.yml` build và push thành công 2 image `thuyetminhbaotang-web` và `thuyetminhbaotang-api` lên **GitHub Packages (GHCR)**.
  - Job `deploy` trong `cd.yml` ở trạng thái **skipped** (do chưa bật `ENABLE_VPS_DEPLOY`).
- [x] Thử push 1 commit nhỏ để kiểm tra thời gian build lần 2 (xác nhận Buildx cache đã hoạt động cho lớp ~650 MB model).

---

## 4. Giai đoạn 3: Chuẩn bị VPS độc lập *(Khi đã mua VPS)*

- [ ] **Cấu hình DNS:** Trỏ bản ghi `A` của tên miền (ví dụ: `baotang.tenmien.com`) về địa chỉ IP public của VPS.
- [ ] **Cài đặt hạ tầng 1 lần trên VPS:**
  - SSH vào VPS và chạy `deploy/setup-vps.sh`.
- [ ] **Tạo 2 file biến môi trường trên VPS** *(không đưa lên Git)*:
  1. `/opt/thuyetminhbaotang/.env`:
     ```env
     APP_DOMAIN=baotang.tenmien.com
     PUBLIC_ORIGINS=https://baotang.tenmien.com
     IMAGE_TAG=latest
     ```
  2. `/opt/thuyetminhbaotang/museum-guide/backend/.env` (sao chép từ `museum-guide/backend/.env.example` và điền):
     - `LLM_PROVIDER=groq` và `GROQ_API_KEY=...` (có thể thêm `GEMINI_API_KEY=...` để dự phòng failover).
     - `TTS_PROVIDER=piper` (chạy cục bộ, đã đóng gói sẵn trong Docker) hoặc `TTS_PROVIDER=azure` kèm `AZURE_SPEECH_KEY` + `AZURE_SPEECH_REGION` (tránh dùng `edge` trên VPS vì dễ bị chặn IP).
     - `ADMIN_EMAILS=admin@tenmien.com` và `ACCOUNT_SECURE_COOKIES=true`.
- [ ] **Quyền kéo image GHCR:**
  - Nếu repo là **public**: chuyển 2 package trên GitHub sang chế độ `public` → VPS không cần đăng nhập.
  - Nếu repo là **private**: tạo Personal Access Token (chỉ cấp quyền `read:packages`) và chạy `docker login ghcr.io` 1 lần trên VPS.
- [ ] **Tạo SSH key cho GitHub Actions:**
  - Tạo cặp khóa Ed25519 riêng cho việc deploy và thêm nội dung `.pub` vào `~/.ssh/authorized_keys` của user deploy trên VPS.

---

## 5. Giai đoạn 4 *(Cuối cùng)*: Kết nối GitHub Actions với VPS, Go-Live & Vận hành

### 5.1. Cấu hình Secrets & Variables trên GitHub
Vào **GitHub Repo → Settings → Secrets and variables → Actions**:

| Loại | Tên | Giá trị |
|---|---|---|
| Secret | `VPS_HOST` | Địa chỉ IP public của VPS |
| Secret | `VPS_USER` | Tên user SSH trên VPS |
| Secret | `VPS_SSH_KEY` | Private key SSH (tạo ở Giai đoạn 3) |
| Secret | `VPS_PORT` | Cổng SSH (mặc định `22`) |
| Variable | `ENABLE_VPS_DEPLOY` | `true` |

### 5.2. Kích hoạt Deploy & Tạo tài khoản quản trị
- [ ] Chạy tay workflow `cd.yml` (`Run workflow`) hoặc push 1 commit lên `main`.
- [ ] Xác nhận job `deploy` chạy xanh và Caddy tự động lấy chứng chỉ HTTPS thành công.
- [ ] Tạo tài khoản quản trị lần đầu trên VPS:
  ```bash
  cd /opt/thuyetminhbaotang
  docker compose -f compose.prod.yml exec api python -m app.account_admin admin@tenmien.com --name "Quản trị viên"
  ```

### 5.3. Nghiệm thu thực tế trên `https://<ten-mien>`
- [ ] Đăng ký / đăng nhập tài khoản khách và tài khoản quản trị (`/admin`).
- [ ] Đặt vé, quét / xác nhận thanh toán QR demo và vào tham quan 6 địa điểm.
- [ ] Kiểm tra tính năng cần HTTPS: **camera quét mã QR** và **micro đặt câu hỏi**.
- [ ] Kiểm tra thuyết minh bằng giọng đọc và câu trả lời trợ lý AI có trích dẫn nguồn.

### 5.4. Vận hành, Backup & Rollback
- [ ] Cài cronjob backup PostgreSQL hằng ngày lúc 03:00 sáng trên VPS:
  ```cron
  0 3 * * * /opt/thuyetminhbaotang/deploy/backup-postgres.sh >> /var/log/museum-backup.log 2>&1
  ```
- [ ] **Quy trình cập nhật sau này:** Chỉ cần sửa code và push/merge vào nhánh `main` → GitHub Actions tự động test, build image mới và cập nhật lên VPS.
- [ ] **Rollback khẩn cấp khi cần:** Đổi `IMAGE_TAG=sha-<commit-cu>` trong `/opt/thuyetminhbaotang/.env` và chạy:
  ```bash
  cd /opt/thuyetminhbaotang && docker compose -f compose.prod.yml up -d
  ```
