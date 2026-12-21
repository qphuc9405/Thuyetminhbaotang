#!/usr/bin/env bash
# Thiết lập VPS Ubuntu 24.04 (chạy 1 lần duy nhất với quyền root/sudo):
#   sudo bash deploy/setup-vps.sh [ten_user_deploy]
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Vui lòng chạy với sudo: sudo bash $0 [ten_user_deploy]" >&2
  exit 1
fi

DEPLOY_USER="${1:-${SUDO_USER:-ubuntu}}"
APP_DIR="/opt/thuyetminhbaotang"
SWAP_SIZE="2G"

if ! id -u "$DEPLOY_USER" >/dev/null 2>&1; then
  echo "User '$DEPLOY_USER' chưa tồn tại. Hãy tạo user trước hoặc truyền tên user hợp lệ." >&2
  exit 1
fi

echo "==> 1. Cập nhật gói hệ thống cơ bản"
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y ca-certificates curl gnupg lsb-release ufw

echo "==> 2. Tạo Swap ${SWAP_SIZE} (nếu chưa có)"
if ! swapon --show | grep -q '/swapfile'; then
  fallocate -l "$SWAP_SIZE" /swapfile || dd if=/dev/zero of=/swapfile bs=1M count=2048
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
  if ! grep -q '^/swapfile ' /etc/fstab; then
    echo '/swapfile none swap sw 0 0' >> /etc/fstab
  fi
fi

echo "==> 3. Cấu hình tường lửa UFW (mở 22, 80, 443)"
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw allow 443/udp
ufw --force enable

echo "==> 4. Cài đặt Docker Engine & Docker Compose plugin"
if ! command -v docker >/dev/null 2>&1; then
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
  # shellcheck disable=SC1091
  source /etc/os-release
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu ${VERSION_CODENAME} stable" \
    > /etc/apt/sources.list.d/docker.list
  apt-get update -y
  apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
systemctl enable --now docker
usermod -aG docker "$DEPLOY_USER"

echo "==> 5. Tạo thư mục triển khai ${APP_DIR}"
mkdir -p \
  "${APP_DIR}/docker" \
  "${APP_DIR}/deploy" \
  "${APP_DIR}/museum-guide/backend" \
  "${APP_DIR}/backups"
chown -R "${DEPLOY_USER}:${DEPLOY_USER}" "${APP_DIR}"

echo ""
echo "Hoàn tất thiết lập VPS!"
echo "Các bước tiếp theo:"
echo "  1. Tạo ${APP_DIR}/.env (dựa trên deploy/env.prod.example)"
echo "  2. Tạo ${APP_DIR}/museum-guide/backend/.env (dựa trên museum-guide/backend/.env.example)"
echo "  3. Thêm public key SSH cho GitHub Actions vào /home/${DEPLOY_USER}/.ssh/authorized_keys"
echo "  4. (Nếu repo private) Chạy 'docker login ghcr.io' dưới user ${DEPLOY_USER}"
