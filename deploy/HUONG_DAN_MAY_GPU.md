# Chạy LLM trên máy GPU thuê

Trợ lý gọi máy GPU thuê **trước**, rồi mới tới Groq, Gemini:

```
api ──► máy GPU thuê (Ollama, qua đường hầm SSH) ──lỗi/không phản hồi 4 giây──► Groq ──► Gemini
```

Máy GPU thuê chỉ mở cổng SSH. VPS mở một đường hầm SSH tới máy đó (container `llm-tunnel`),
nên api gọi `http://llm-tunnel:11434` như một Ollama trong mạng Docker. Ollama trên máy thuê chỉ nghe
`127.0.0.1:11434`, không mở thêm cổng nào ra Internet.

Máy thuê bị thu hồi, hết giờ hay đứt mạng: api tự dùng Groq/Gemini, 60 giây sau thử lại máy GPU.
Không cần tắt gì khi trả máy.

## A. Một lần trên VPS: tạo khóa đường hầm

```bash
cd /opt/thuyetminhbaotang
mkdir -p secrets && chmod 700 secrets
ssh-keygen -t ed25519 -N "" -f secrets/gpu_ssh_key -C vituyen17-tunnel
cat secrets/gpu_ssh_key.pub        # chép dòng này, dùng ở bước B
```

Khóa này chỉ được phép chuyển cổng tới `127.0.0.1:11434` trên máy GPU (bước B tự gắn giới hạn):
lộ khóa cũng không mở được shell hay đi tới cổng khác.

## B. Mỗi lần thuê máy: chuẩn bị máy GPU (khoảng 5–10 phút)

Đăng nhập máy GPU bằng thông tin SSH ckey.vn cấp (bạn tự gõ mật khẩu), từ thư mục repo:

```bash
scp -P <CỔNG> deploy/setup-gpu.sh <USER>@<ĐỊA_CHỈ>:
ssh -p <CỔNG> <USER>@<ĐỊA_CHỈ>
PUBKEY="ssh-ed25519 AAAA... vituyen17-tunnel" bash setup-gpu.sh
```

Script: kiểm tra card, cài Ollama, chạy Ollama, tải `qwen3:4b-instruct-2507-q4_K_M`, đo tốc độ
(in ra số token/giây), rồi thêm khóa đường hầm. Muốn thử bản 8B: thêm `MODEL=qwen3:8b` trước `bash`.

Chọn template **CUDA 12.4 Ubuntu 22.04**, mở cổng 22. Card đời cũ (GTX 10xx…) mà driver dưới 570 thì script
tự cài Ollama 0.11.10, vì bản mới chỉ chạy CPU trên các máy này. Đã thử trên GTX 1070, driver 550:
47 token/giây, dùng khoảng 4,2 GB VRAM. Mục 3 của script phải in ra dòng có `library=cuda`;
nếu thấy `library=cpu` hoặc "VRAM đang dùng" chỉ vài MiB thì Ollama đang chạy CPU, nên đổi máy.

## C. Trên VPS: bật đường hầm

Sửa `/opt/thuyetminhbaotang/.env`, bỏ dấu `#` và điền:

```
COMPOSE_PROFILES=gpu
GPU_SSH_HOST=<ĐỊA_CHỈ>
GPU_SSH_PORT=<CỔNG>
GPU_SSH_USER=<USER>
LLM_GPU_HOST=http://llm-tunnel:11434
```

```bash
docker compose -f compose.prod.yml up -d
docker compose -f compose.prod.yml logs --tail 20 llm-tunnel   # không có lỗi là được
curl -s https://vituyen17.id.vn/mg/api/health | python3 -c "import json,sys; print(json.load(sys.stdin)['llm']['gpu'])"
# {'configured': True, 'model': 'qwen3:4b-instruct-2507-q4_K_M', 'up': True}
```

Hỏi trợ lý một câu: trong log api có dòng `model=gpu:qwen3:4b...` là câu trả lời đến từ máy GPU.

Thuê máy mới (địa chỉ, cổng khác): làm lại bước B, sửa 3 dòng `GPU_SSH_*`, chạy lại `docker compose ... up -d`.

## D. Tắt hẳn

Thêm lại dấu `#` trước 5 dòng ở bước C, rồi:

```bash
docker compose -f compose.prod.yml --profile gpu stop llm-tunnel
docker compose -f compose.prod.yml up -d
```

## Lịch cho buổi bảo vệ

| Khi nào | Việc |
|---|---|
| Trước 1 ngày | Thuê thử 1 giờ, làm đủ B và C, hỏi thử 5 câu, ghi lại tốc độ |
| Trước giờ bảo vệ 1 tiếng | Thuê máy, làm B và C, kiểm tra `health` báo `up: True` |
| Trong buổi | Không cần làm gì; máy có sự cố thì trợ lý tự chuyển Groq |
| Sau buổi | Trả máy trên ckey.vn; không bắt buộc làm bước D |
