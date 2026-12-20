"""Mã QR cho từng điểm tham quan / hiện vật (chỉ quản trị viên, để in và dán tại hiện trường).

Nội dung QR = URL gốc của ứng dụng + `?from=qr` + route sâu (ví dụ `#museum/topic-2/choi-loa`).
Khách quét mã sẽ mở thẳng đúng điểm và khung trợ lý tự mở với gợi ý của điểm đó.
"""
from __future__ import annotations

import re
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, Query, Request, Response
from starlette.concurrency import run_in_threadpool

from .accounts import admin_account
from ..core.exceptions import AppError

router = APIRouter(prefix="/api/qr", tags=["qr"])

# Chỉ các route sâu có thật của ứng dụng (xem parseRoute trong frontend/src/Museum.tsx).
PLACE_PATH = r"^#(bridge|flag|monument|union|donbienphong|museum(/topic-[1-4](/[a-z0-9-]+)?)?)$"


class InvalidOrigin(AppError):
    status_code = 422
    code = "invalid_origin"


def _origin(request: Request, origin: str | None) -> str:
    raw = origin if origin is not None else str(request.base_url)
    parts = urlsplit(raw)
    if (parts.scheme not in {"http", "https"} or not parts.hostname or parts.username or parts.password
            or parts.query or parts.fragment or len(raw) > 200):
        raise InvalidOrigin("Địa chỉ gốc của ứng dụng phải là URL http(s) hợp lệ.")
    return f"{parts.scheme}://{parts.netloc}{parts.path.rstrip('/')}/"


def _png(text: str) -> bytes:
    import cv2

    matrix = cv2.QRCodeEncoder_create().encode(text)
    matrix = cv2.copyMakeBorder(matrix, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
    matrix = cv2.resize(matrix, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    ok, png = cv2.imencode(".png", matrix)
    if not ok:
        raise AppError("Không tạo được ảnh QR.", code="qr_failed")
    return png.tobytes()


@router.get("/place", dependencies=[Depends(admin_account)])
async def place_qr(
    request: Request,
    path: Annotated[str, Query(max_length=120, pattern=PLACE_PATH)],
    origin: Annotated[str | None, Query(max_length=200)] = None,
):
    url = f"{_origin(request, origin)}?from=qr{path}"
    png = await run_in_threadpool(_png, url)
    name = re.sub(r"[^a-z0-9-]+", "-", path.lstrip("#")).strip("-") or "place"
    return Response(png, media_type="image/png", headers={
        "Cache-Control": "no-store",
        "Content-Disposition": f'inline; filename="qr-{name}.png"',
        "X-QR-Content": url,
    })
