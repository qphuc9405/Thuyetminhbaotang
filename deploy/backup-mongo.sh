#!/usr/bin/env bash
# Sao lưu MongoDB nén .gz và tự xóa bản cũ hơn 14 ngày.
# Cài cron trên VPS (3:00 sáng hằng ngày):
#   0 3 * * * /opt/thuyetminhbaotang/deploy/backup-mongo.sh >> /var/log/museum-backup.log 2>&1
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/thuyetminhbaotang}"
BACKUP_DIR="${BACKUP_DIR:-${APP_DIR}/backups}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
OUT_FILE="${BACKUP_DIR}/mongo_${TIMESTAMP}.gz"

mkdir -p "$BACKUP_DIR"
cd "$APP_DIR"

echo "[$(date -Is)] Bắt đầu sao lưu MongoDB -> ${OUT_FILE}"
docker compose -f compose.prod.yml exec -T mongodb mongodump --archive --gzip > "${OUT_FILE}.tmp"
mv "${OUT_FILE}.tmp" "${OUT_FILE}"

find "$BACKUP_DIR" -name 'mongo_*.gz' -type f -mtime +"$RETENTION_DAYS" -delete
echo "[$(date -Is)] Hoàn tất sao lưu ($(du -h "$OUT_FILE" | cut -f1))."
