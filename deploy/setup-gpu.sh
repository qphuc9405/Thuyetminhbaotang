#!/usr/bin/env bash
# Chạy trên MÁY GPU THUÊ (qua SSH) để biến nó thành máy chạy LLM cho vituyen17.id.vn.
#   bash setup-gpu.sh                       # cài Ollama, tải qwen3:4b, đo tốc độ
#   MODEL=qwen3:8b bash setup-gpu.sh        # thử mô hình khác
#   PUBKEY="ssh-ed25519 AAAA... tunnel" bash setup-gpu.sh   # thêm luôn khóa đường hầm (chỉ chuyển cổng 11434)
# Ollama chỉ nghe 127.0.0.1:11434: không mở cổng nào ra ngoài; VPS nối vào qua đường hầm SSH.
set -euo pipefail
MODEL="${MODEL:-qwen3:4b-instruct-2507-q4_K_M}"
say() { printf '\n== %s\n' "$*"; }

say "1. Card đồ họa"
if ! command -v nvidia-smi >/dev/null; then echo "Không thấy nvidia-smi: máy này chưa có driver NVIDIA."; exit 1; fi
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader

say "2. Cài Ollama"
# Card đời cũ (Pascal, Maxwell…) với driver dưới 570: Ollama bản mới chỉ chạy CPU ("NVIDIA driver too old").
# Bản 0.11.10 vẫn dùng được GPU với driver 550 (đã thử trên GTX 1070: 47 token/giây).
cc=$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader | head -1)
drv=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1 | cut -d. -f1)
if awk "BEGIN{exit !($cc < 7.5)}" && [ "$drv" -lt 570 ]; then
  export OLLAMA_VERSION="${OLLAMA_VERSION:-0.11.10}"
  echo "Card compute $cc, driver $drv < 570: dùng Ollama $OLLAMA_VERSION."
fi
if command -v ollama >/dev/null && [ -n "${OLLAMA_VERSION:-}" ] && ! ollama --version 2>/dev/null | grep -q "$OLLAMA_VERSION"; then
  echo "Đang có Ollama khác bản $OLLAMA_VERSION: cài lại."
  pkill ollama || true; sleep 2
  command -v lspci >/dev/null || apt-get install -y -qq pciutils || true
  curl -fsSL https://ollama.com/install.sh | sh
fi
if ! command -v ollama >/dev/null; then
  command -v curl >/dev/null || (apt-get update -qq && apt-get install -y -qq curl)
  command -v zstd >/dev/null || (apt-get update -qq && apt-get install -y -qq zstd) || true
  command -v lspci >/dev/null || apt-get install -y -qq pciutils || true   # để trình cài Ollama nhận ra card NVIDIA
  curl -fsSL https://ollama.com/install.sh | sh
fi
ollama --version

say "3. Chạy Ollama (chỉ nghe 127.0.0.1:11434, giữ mô hình trong VRAM 60 phút)"
export OLLAMA_HOST=127.0.0.1:11434 OLLAMA_KEEP_ALIVE=60m
if ! curl -fs http://127.0.0.1:11434/api/tags >/dev/null; then
  # Máy thuê thường là container không có systemd: chạy nền bằng nohup.
  if command -v systemctl >/dev/null && systemctl is-system-running >/dev/null 2>&1; then
    systemctl enable --now ollama
  else
    nohup ollama serve >/var/log/ollama.log 2>&1 &
  fi
  for _ in $(seq 1 30); do curl -fs http://127.0.0.1:11434/api/tags >/dev/null && break; sleep 1; done
fi
curl -fs http://127.0.0.1:11434/api/tags >/dev/null && echo "Ollama đang chạy."
grep -iE "too old|inference compute" /var/log/ollama.log 2>/dev/null | tail -2 || true

say "4. Tải mô hình $MODEL"
ollama pull "$MODEL"

say "5. Đo tốc độ (câu hỏi tiếng Việt, 200 token)"
command -v python3 >/dev/null || (apt-get update -qq && apt-get install -y -qq python3)   # image tối giản không có sẵn
python3 - "$MODEL" <<'PY'
import json, sys, time, urllib.request
model = sys.argv[1]
body = {"model": model, "stream": False, "think": False, "keep_alive": "60m",
        "messages": [{"role": "user", "content": "Kể ngắn gọn về cầu Hiền Lương và vĩ tuyến 17 trong khoảng 150 chữ."}],
        "options": {"num_predict": 200, "temperature": 0.1, "num_ctx": 8192}}
for label in ("Lần 1 (nạp mô hình vào VRAM)", "Lần 2 (đã nạp)"):
    t = time.time()
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=600))
    tok, dur = r.get("eval_count", 0), r.get("eval_duration", 1) / 1e9
    print(f"{label}: tổng {time.time()-t:.1f} s, sinh {tok} token với {tok/dur:.1f} token/giây")
print("Trả lời mẫu:", r["message"]["content"][:200].replace("\n", " "), "...")
PY
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader | sed 's/^/VRAM đang dùng: /'

if [ -n "${PUBKEY:-}" ]; then
  say "6. Thêm khóa đường hầm (chỉ cho phép chuyển cổng tới 127.0.0.1:11434, không mở shell)"
  mkdir -p ~/.ssh && chmod 700 ~/.ssh
  line="command=\"echo chi-dung-cho-duong-ham\",no-pty,no-agent-forwarding,no-X11-forwarding,permitopen=\"127.0.0.1:11434\" $PUBKEY"
  grep -qF "$PUBKEY" ~/.ssh/authorized_keys 2>/dev/null || echo "$line" >> ~/.ssh/authorized_keys
  chmod 600 ~/.ssh/authorized_keys
  echo "Đã thêm. Trên VPS: điền GPU_SSH_HOST/GPU_SSH_PORT/GPU_SSH_USER vào .env rồi docker compose up -d."
fi
say "Xong."
