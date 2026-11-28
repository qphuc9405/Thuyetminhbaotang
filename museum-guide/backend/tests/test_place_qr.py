"""P1.4: mã QR cho điểm tham quan (chỉ admin, path theo whitelist)."""
import cv2
import numpy as np
from fastapi.testclient import TestClient

from .test_visitor_operations import ACTION, VISITOR, app_for, login_admin


def test_admin_gets_png_for_whitelisted_place(settings, tmp_path):
    app = app_for(settings, tmp_path)
    with TestClient(app) as client:
        login_admin(app, client)
        response = client.get("/api/qr/place", params={"path": "#museum/topic-2/choi-loa", "origin": "https://guide.example.test/app/"})
        assert response.status_code == 200
        assert response.headers["content-type"] == "image/png"
        assert response.content.startswith(b"\x89PNG")
        decoded, _, _ = cv2.QRCodeDetector().detectAndDecode(cv2.imdecode(np.frombuffer(response.content, np.uint8), cv2.IMREAD_GRAYSCALE))
        assert decoded == "https://guide.example.test/app/?from=qr#museum/topic-2/choi-loa"
        assert client.get("/api/qr/place", params={"path": "#bridge"}).status_code == 200  # origin mặc định = base_url


def test_rejects_paths_outside_whitelist_bad_origin_and_non_admin(settings, tmp_path):
    app = app_for(settings, tmp_path)
    with TestClient(app) as client:
        assert client.get("/api/qr/place", params={"path": "#bridge"}).status_code == 401
        client.post("/api/account/register", json=VISITOR, headers=ACTION)
        assert client.get("/api/qr/place", params={"path": "#bridge"}).status_code == 403
    with TestClient(app) as admin:
        login_admin(app, admin)
        for bad in ["#admin", "#museum/topic-9", "#museum/topic-1/<script>", "https://evil.test/#bridge", "#bridge/../x", "bridge"]:
            response = admin.get("/api/qr/place", params={"path": bad})
            assert response.status_code == 422, bad
        for origin in ["javascript:alert(1)", "ftp://x.test", "https://u:p@x.test", "https://x.test/?a=1"]:
            assert admin.get("/api/qr/place", params={"path": "#flag", "origin": origin}).status_code == 422, origin
