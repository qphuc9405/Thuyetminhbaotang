#!/usr/bin/env bash
# Sao lưu PostgreSQL (pg_dump, định dạng custom nén sẵn) và tự xóa bản cũ hơn 14 ngày.
# Cài cron trên VPS (3:00 sáng hằng ngày):
#   0 3 * * * /opt/thuyetminhbaotang/deploy/backup-postgres.sh >> /var/log/museum-backup.log 2>&1
# Khôi phục:
#   docker compose -f compose.prod.yml exec -T postgres pg_restore -U museum -d museum_guide --clean --if-exists < FILE.dump
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/thuyetminhbaotang}"
BACKUP_DIR="${BACKUP_DIR:-${APP_DIR}/backups}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
OUT_FILE="${BACKUP_DIR}/postgres_${TIMESTAMP}.dump"

mkdir -p "$BACKUP_DIR"
cd "$APP_DIR"

echo "[$(date -Is)] Bắt đầu sao lưu PostgreSQL -> ${OUT_FILE}"
docker compose -f compose.prod.yml exec -T postgres pg_dump -U museum -d museum_guide --format=custom > "${OUT_FILE}.tmp"
mv "${OUT_FILE}.tmp" "${OUT_FILE}"

find "$BACKUP_DIR" -name 'postgres_*.dump' -type f -mtime +"$RETENTION_DAYS" -delete
echo "[$(date -Is)] Hoàn tất sao lưu ($(du -h "$OUT_FILE" | cut -f1))."
