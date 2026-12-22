# syntax=docker/dockerfile:1
# Hai image từ một file:
#   web: nginx phục vụ frontend/dist và chuyển /mg/* sang api (giống proxy của Vite khi chạy dev).
#   api: FastAPI museum-guide + kho tư liệu đã làm sạch + model E5/Piper + chỉ mục vector numpy dựng sẵn.
# Dùng qua compose.yml; xem README.md (mục Cách 2: Docker).

# ---------- Frontend ----------
FROM node:22-slim AS web-build
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
# npm run build = tsc --noEmit && vite build
RUN npm run build

FROM nginx:1.27-alpine AS web
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=web-build /web/dist /usr/share/nginx/html

# ---------- Backend ----------
FROM python:3.12-slim AS api
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HF_HUB_DISABLE_TELEMETRY=1
RUN useradd --create-home --uid 10001 museum
WORKDIR /app

COPY museum-guide/backend/requirements-runtime.txt backend/requirements-runtime.txt
RUN pip install -r backend/requirements-runtime.txt

# Model E5 (ONNX) và giọng Piper: tải khi build, khoảng 650 MB. Đặt trước lệnh chép code để
# sửa code không phải tải lại. Cùng model/revision với `app.offline setup-models`.
# Đổi giọng trong .env (TTS_VOICE_*) thì build lại với --build-arg tương ứng.
ARG TTS_VOICE_VI=vi_VN-vais1000-medium
ARG TTS_VOICE_EN=en_US-lessac-medium
ARG TTS_VOICE_ZH=zh_CN-huayan-medium
ARG E5_REVISION=614241f622f53c4eeff9890bdc4f31cfecc418b3
RUN python -m piper.download_voices --data-dir /app/data/models/piper "$TTS_VOICE_VI" "$TTS_VOICE_EN" "$TTS_VOICE_ZH" \
 && python -c "from huggingface_hub import hf_hub_download as d; [d('intfloat/multilingual-e5-small', f, local_dir='/app/data/models/e5', revision='$E5_REVISION') for f in ('tokenizer.json', 'onnx/model.onnx')]" \
 && rm -rf /app/data/models/e5/.cache /root/.cache

# TinyVoca (giọng tiếng Việt): mô hình ONNX và bộ phiên âm, tải khi build
COPY docker/fetch_tinyvoca.py /tmp/fetch_tinyvoca.py
RUN python /tmp/fetch_tinyvoca.py /app/data/models/tinyvoca

COPY museum-guide/backend/app backend/app

# Kho tư liệu đã làm sạch (không có dữ liệu khách) và 66 ảnh mà kho trỏ tới.
COPY museum-guide/knowledge_base knowledge_base
COPY museum-guide/data/published data/published
COPY museum-guide/data/images data/images
COPY museum-guide/data/raw/archive2 data/raw/archive2
COPY museum-guide/data/raw/archive4 data/raw/archive4

ENV DATABASE_URL=sqlite:////app/data/published/museum-guide.db \
    VECTOR_DB_PATH=/app/data/chroma \
    RUNTIME_DB_PATH=/app/data/runtime/state.db \
    AUDIO_CACHE_DIR=/app/data/audio_cache \
    EMBEDDING_PATH=/app/data/models/e5 \
    TTS_VOICE_DIR=/app/data/models/piper \
    IMAGES_ROOT=/app
RUN cd /app/backend && python -m app.offline build-index \
 && mkdir -p /app/data/runtime /app/data/audio_cache /app/data/thumbs \
 && chown -R museum:museum /app/data

USER museum
WORKDIR /app/backend
EXPOSE 8077
HEALTHCHECK --interval=10s --timeout=5s --start-period=60s --retries=12 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8077/api/health', timeout=4)"
# --proxy-headers: lấy IP thật của khách từ nginx (giới hạn tần suất theo IP). api không mở cổng ra máy chủ.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8077", "--proxy-headers", "--forwarded-allow-ips=*", "--timeout-graceful-shutdown", "5"]
