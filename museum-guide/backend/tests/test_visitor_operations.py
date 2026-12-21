from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from shutil import copyfile
from time import time

from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.api.accounts import Credentials, add_account
from app.api.tickets import today
from app.database.models import Chunk
from app.database.database import session_scope
from app.database.visitor_models import AccountSession, Ticket
from app.main import create_app
from app.schemas import VisitContext

ACTION = {"X-Museum-Action": "1"}
VISITOR = {"email": "visitor@example.test", "password": "visitor-demo-123", "display_name": "Nguyễn Văn Khách"}
ADMIN = Credentials(email="admin@example.test", password="local-admin-demo-321")


def app_for(settings, tmp_path):
    source = Path(settings.database_url.removeprefix("sqlite:///"))
    archive = tmp_path / "archive-copy.db"
    copyfile(source, archive)
    return create_app(settings.model_copy(update={
        "database_url": f"sqlite:///{archive}", "runtime_db_path": tmp_path / "run.db",
    }))


def login_admin(app, client):
    with app.state.runtime_sessions() as db:
        add_account(db, ADMIN, role="admin")
    assert client.post("/api/account/login", json=ADMIN.model_dump(), headers=ACTION).json()["role"] == "admin"


def test_registration_login_logout_and_role_isolation(settings, tmp_path):
    app = app_for(settings, tmp_path)
    with TestClient(app) as client:
        assert client.get("/api/account/me").status_code == 401
        assert client.post("/api/account/register", json=VISITOR).status_code == 403
        response = client.post("/api/account/register", json={**VISITOR, "role": "admin"}, headers=ACTION)
        assert response.status_code == 201
        assert response.json()["role"] == "visitor"
        assert "HttpOnly" in response.headers["set-cookie"]
        assert "SameSite=strict" in response.headers["set-cookie"]
        assert client.post("/api/account/register", json=VISITOR, headers=ACTION).status_code == 409
        assert client.get("/api/admin/stats").status_code == 403
        assert client.post("/api/account/logout", headers=ACTION).status_code == 204
        assert client.get("/api/account/me").status_code == 401
        assert client.post("/api/account/login", json={**VISITOR, "password": "incorrect-123"}, headers=ACTION).status_code == 401
        assert client.post("/api/account/login", json=VISITOR, headers=ACTION).status_code == 200
        with app.state.runtime_sessions() as db:
            session = db.scalar(select(AccountSession))
            assert session.digest != client.cookies["museum_session"]
            session.expires_at = int(time()) - 1
            db.commit()
        assert client.get("/api/account/me").status_code == 401


def test_change_password_validates_current_and_rotates_sessions(settings, tmp_path):
    app = app_for(settings, tmp_path)
    with TestClient(app) as client, TestClient(app) as other:
        assert client.post("/api/account/password", json={"current_password": "visitor-demo-123", "new_password": "new-secure-pass-99"}, headers=ACTION).status_code == 401
        assert client.post("/api/account/register", json=VISITOR, headers=ACTION).status_code == 201
        assert other.post("/api/account/login", json=VISITOR, headers=ACTION).status_code == 200
        assert other.get("/api/account/me").status_code == 200
        # Mật khẩu hiện tại sai -> 401
        assert client.post("/api/account/password", json={"current_password": "wrong-pass-123", "new_password": "new-secure-pass-99"}, headers=ACTION).status_code == 401
        # Trùng mật khẩu cũ -> 400
        assert client.post("/api/account/password", json={"current_password": VISITOR["password"], "new_password": VISITOR["password"]}, headers=ACTION).status_code == 400
        # Mật khẩu mới quá ngắn -> 422
        assert client.post("/api/account/password", json={"current_password": VISITOR["password"], "new_password": "short"}, headers=ACTION).status_code == 422
        # Đổi mật khẩu thành công -> giữ phiên hiện tại, thu hồi phiên khác
        changed = client.post("/api/account/password", json={"current_password": VISITOR["password"], "new_password": "new-secure-pass-99"}, headers=ACTION)
        assert changed.status_code == 200 and changed.json()["email"] == VISITOR["email"]
        assert client.get("/api/account/me").status_code == 200
        assert other.get("/api/account/me").status_code == 401
        # Mật khẩu cũ không đăng nhập được nữa, mật khẩu mới đăng nhập được
        assert other.post("/api/account/login", json=VISITOR, headers=ACTION).status_code == 401
        assert other.post("/api/account/login", json={**VISITOR, "password": "new-secure-pass-99"}, headers=ACTION).status_code == 200


def test_booking_demo_payment_qr_scan_and_atomic_admission(settings, tmp_path):
    app = app_for(settings, tmp_path)
    with TestClient(app) as user:
        worker = TestClient(app)
        stranger = TestClient(app)
        assert user.post("/api/account/register", json=VISITOR, headers=ACTION).status_code == 201
        assert stranger.post("/api/account/register", json={**VISITOR, "email": "other@example.test"}, headers=ACTION).status_code == 201
        login_admin(app, worker)
        data = {"visit_date": today().isoformat(), "quantity": 2}
        assert user.post("/api/tickets", json={**data, "quantity": 11}, headers=ACTION).status_code == 422
        order = user.post("/api/tickets", json=data, headers=ACTION).json()
        path = "/api/tickets/" + order["id"]
        assert order["status"] == "pending" and order["total_vnd"] == 60000
        assert user.get(path + "/qr").status_code == 409
        assert stranger.post(path + "/pay-demo", headers=ACTION).status_code == 404
        assert user.post(path + "/pay-demo", headers=ACTION).json()["status"] == "paid"
        png = user.get(path + "/qr")
        assert png.status_code == 200 and png.content.startswith(b"\x89PNG")
        assert user.get(path + "/qr").content == png.content
        assert stranger.get(path + "/qr").status_code == 404
        assert user.post("/api/tickets/scan", content=png.content, headers=ACTION).status_code == 403
        scanned = worker.post("/api/tickets/scan", content=png.content, headers=ACTION)
        assert scanned.status_code == 200
        check = {"code": scanned.json()["code"], "consume": True}
        with ThreadPoolExecutor(2) as threads:
            responses = list(threads.map(lambda _: worker.post("/api/tickets/check", json=check, headers=ACTION), range(2)))
        assert sorted(r.status_code for r in responses) == [200, 409]
        assert next(r.json() for r in responses if r.status_code == 200)["status"] == "used"
        assert user.get(path + "/qr").status_code == 409
        assert user.get("/api/tickets").json()["items"][0]["status"] == "used"
        assert worker.get("/api/admin/stats").json()["admissions"] == 2
        order = user.post("/api/tickets", json=data, headers=ACTION).json()
        assert user.post(f"/api/tickets/{order['id']}/cancel", headers=ACTION).json()["status"] == "cancelled"


def test_editorial_crud_publishes_verified_excerpt_without_mutating_archive(settings, tmp_path):
    app = app_for(settings, tmp_path)
    with TestClient(app) as client:
        assert client.get("/api/admin/entries").status_code == 401
        login_admin(app, client)
        scope = app.state.visits.resolve(VisitContext(zone_id="bridge"), "vi")
        with session_scope() as db:
            chunk = db.get(Chunk, sorted(scope.anchor_ids)[0])
            chunk.verification_status = "reviewed_verified"  # Only the isolated test archive.
            excerpt, chunk_id = chunk.content, chunk.chunk_id
        data = {"kind": "history", "zone_id": "bridge", "title": "Bản nháp", "text": "Không công bố lời tự nhập."}
        route = "/api/admin/entries"
        assert client.post(route, json={**data, "published": True}, headers=ACTION).status_code == 422
        entry = client.post(route, json=data, headers=ACTION).json()
        assert client.get("/api/editorial/bridge").json()["items"] == []
        update = {**data, "published": True, "chunk_id": chunk_id}
        assert client.put(f"{route}/{entry['id']}", json=update, headers=ACTION).status_code == 200
        public = client.get("/api/editorial/bridge").json()["items"][0]
        assert public["evidence"]["content"] == excerpt and not public["text"]
        for kind in ("source", "exhibit", "zone"):
            payload = {**update, "kind": kind, "url": "https://example.test/archive"}
            added = client.post(route, json=payload, headers=ACTION)
            assert added.status_code == 201
        assert len(client.get(route).json()["items"]) == 4
        assert client.delete(f"{route}/{entry['id']}", headers=ACTION).status_code == 204
        assert len(client.get("/api/editorial/bridge").json()["items"]) == 3


def decode_png(png):
    import cv2
    import numpy as np

    image = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_GRAYSCALE)
    detector = cv2.QRCodeDetector()
    for candidate in (
        image,
        cv2.copyMakeBorder(image, 32, 32, 32, 32, cv2.BORDER_CONSTANT, value=255),
        cv2.resize(image, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA),
        cv2.resize(image, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_LINEAR),
        cv2.GaussianBlur(image, (3, 3), 0),
    ):
        value = detector.detectAndDecode(candidate)[0]
        if value:
            return value
    return ""


def test_admin_order_ledger_tracks_client_payment_cancellation_and_admission(settings, tmp_path):
    app = app_for(settings, tmp_path)
    with TestClient(app) as user, TestClient(app) as admin, TestClient(app) as outsider:
        assert outsider.get('/api/tickets/orders').status_code == 401
        user.post('/api/account/register', json=VISITOR, headers=ACTION).raise_for_status()
        assert user.get('/api/tickets/orders').status_code == 403
        login_admin(app, admin)
        visit = today().isoformat()
        data = {'visit_date': visit, 'items': {'adult': 1, 'student': 1, 'child': 1}}
        booked = user.post('/api/tickets', json=data, headers=ACTION).json()
        path = f"/api/tickets/{booked['id']}"
        response = admin.get('/api/tickets/orders', params={'q': VISITOR['email'], 'status': 'pending'})
        assert response.headers['cache-control'] == 'no-store'
        ledger = response.json()
        assert ledger['total'] == 1 and ledger['items'][0]['id'] == booked['id']
        assert ledger['items'][0]['email'] == VISITOR['email']
        assert ledger['items'][0]['payment'] == 'demo'
        assert not {'qr_token', 'password_hash', 'account_id'} & ledger['items'][0].keys()
        user.post(path + '/pay-demo', headers=ACTION).raise_for_status()
        assert admin.get('/api/tickets/orders?status=pending').json()['total'] == 0
        paid = admin.get('/api/tickets/orders', params={'q': booked['id'], 'visit_date': visit}).json()
        assert paid['items'][0]['status'] == 'paid'
        assert paid['items'][0]['total_vnd'] == 45000
        png = user.get(path + '/qr').content
        scanned = admin.post('/api/tickets/scan', content=png, headers=ACTION).json()
        admin.post('/api/tickets/check', json={'code': scanned['code'], 'consume': True}, headers=ACTION).raise_for_status()
        used = admin.get('/api/tickets/orders?status=used').json()['items'][0]
        assert used['used_at'] and used['status'] == 'used'
        assert user.get('/api/tickets').json()['items'][0]['status'] == used['status']
        assert user.get(path + '/qr').status_code == 409
        assert admin.post('/api/tickets/check', json={'code': scanned['code'], 'consume': True}, headers=ACTION).status_code == 409
        cancelled = user.post('/api/tickets', json=data, headers=ACTION).json()
        user.post(f"/api/tickets/{cancelled['id']}/cancel", headers=ACTION).raise_for_status()
        assert admin.get('/api/tickets/orders?status=cancelled').json()['items'][0]['id'] == cancelled['id']
        assert admin.get('/api/tickets/day').json()['admitted'] == 3
        assert admin.get('/api/admin/stats').json()['demo_total_vnd'] == 45000
        first = admin.get('/api/tickets/orders?page_size=1').json()
        second = admin.get('/api/tickets/orders?page_size=1&page=2').json()
        assert first['total'] == second['total'] == 2
        assert first['items'][0]['id'] != second['items'][0]['id']
        assert admin.get('/api/tickets/orders?q=%25').json()['total'] == 0
        assert admin.get('/api/tickets/orders?page=0').status_code == 422
        assert admin.get('/api/tickets/orders?status=bogus').status_code == 422


def test_full_flow_with_ticket_types_qr_privacy_and_replay(settings, tmp_path):
    """Đăng nhập → chọn ngày, loại vé → đặt → thanh toán demo → QR → Admin quét → đã sử dụng."""
    import re
    from datetime import timedelta

    app = app_for(settings, tmp_path)
    with TestClient(app) as user, TestClient(app) as worker:
        offer = user.get("/api/tickets/offer").json()
        assert {row["id"]: row["price_vnd"] for row in offer["types"]} == {
            "adult": 30000, "student": 15000, "senior": 15000, "child": 0}
        assert user.post("/api/tickets", json={"visit_date": today().isoformat(), "items": {"adult": 1}},
                         headers=ACTION).status_code == 401
        account = user.post("/api/account/register", json=VISITOR, headers=ACTION).json()
        login_admin(app, worker)
        visit = today().isoformat()
        bad = [{"items": {"adult": 0}}, {"items": {"adult": 8, "child": 3}}, {"items": {"vip": 1}},
               {"items": {"adult": "2"}}, {"items": {"adult": -1, "child": 2}},
               {"items": {"adult": 1}, "quantity": 1},
               {"items": {"adult": 1}, "visit_date": (today() - timedelta(days=1)).isoformat()},
               {"items": {"adult": 1}, "visit_date": (today() + timedelta(days=91)).isoformat()}]
        for body in bad:
            assert user.post("/api/tickets", json={"visit_date": visit, **body}, headers=ACTION).status_code == 422, body
        order = user.post("/api/tickets", json={"visit_date": visit, "items": {"child": 1, "adult": 2, "student": 1}},
                          headers=ACTION).json()
        assert order["items"] == {"adult": 2, "student": 1, "child": 1}
        assert order["quantity"] == 4 and order["total_vnd"] == 75000 and order["status"] == "pending"
        path = f"/api/tickets/{order['id']}"
        assert user.post(path + "/pay-demo", headers=ACTION).json()["status"] == "paid"
        assert user.post(path + "/pay-demo", headers=ACTION).status_code == 200  # Idempotent, no new token.
        assert user.post(path + "/cancel", headers=ACTION).status_code == 409
        png = user.get(path + "/qr").content
        code = decode_png(png)
        assert re.fullmatch(r"museum-ticket:[\w-]{32}", code)
        for private in (VISITOR["email"], account["id"], order["id"], visit):
            assert private not in code
        assert user.post("/api/tickets/check", json={"code": code}, headers=ACTION).status_code == 403
        assert user.get("/api/tickets/day").status_code == 403
        tampered = code[:-1] + ("A" if code[-1] != "A" else "B")
        assert worker.post("/api/tickets/check", json={"code": tampered}, headers=ACTION).status_code == 404
        assert worker.post("/api/tickets/check", json={"code": "museum-ticket:short-token-x"}, headers=ACTION).status_code == 422
        valid = worker.post("/api/tickets/check", json={"code": code}, headers=ACTION).json()
        assert valid["status"] == "paid" and valid["items"]["child"] == 1 and "account_id" not in valid
        used = worker.post("/api/tickets/check", json={"code": code, "consume": True}, headers=ACTION).json()
        assert used["status"] == "used" and used["used_at"]
        again = worker.post("/api/tickets/check", json={"code": code, "consume": True}, headers=ACTION)
        assert again.status_code == 409
        assert worker.post("/api/tickets/check", json={"code": code}, headers=ACTION).status_code == 409
        assert worker.post("/api/tickets/scan", content=png, headers=ACTION).status_code == 409
        history = user.get("/api/tickets").json()["items"][0]
        assert history["status"] == "used" and history["used_at"] == used["used_at"]
        day = worker.get("/api/tickets/day").json()
        assert day["visit_date"] == visit and day["admitted"] == 4 and day["guests"] == 4
        assert day["by_type"]["adult"] == {"booked": 2, "admitted": 2}
        assert "email" not in str(day) and "account_id" not in day["items"][0]


def test_future_ticket_rejected_at_gate_and_legacy_rows_migrate(settings, tmp_path):
    import sqlite3
    from datetime import timedelta

    runtime = tmp_path / "run.db"
    with sqlite3.connect(runtime) as db:  # Runtime file created before ticket types existed.
        db.execute("CREATE TABLE visitor_tickets (id VARCHAR(32) PRIMARY KEY, account_id VARCHAR(32) NOT NULL,"
                   " visit_date VARCHAR(10) NOT NULL, quantity INTEGER NOT NULL, total_vnd INTEGER NOT NULL,"
                   " status VARCHAR(12) NOT NULL, qr_token VARCHAR(48) UNIQUE, created_at INTEGER NOT NULL, used_at INTEGER)")
    app = app_for(settings, tmp_path)
    with TestClient(app) as user, TestClient(app) as worker:
        user.post("/api/account/register", json=VISITOR, headers=ACTION)
        login_admin(app, worker)
        future = (today() + timedelta(days=2)).isoformat()
        order = user.post("/api/tickets", json={"visit_date": future, "quantity": 3}, headers=ACTION).json()
        assert order["items"] == {"adult": 3} and order["total_vnd"] == 90000
        user.post(f"/api/tickets/{order['id']}/pay-demo", headers=ACTION)
        code = decode_png(user.get(f"/api/tickets/{order['id']}/qr").content)
        assert worker.post("/api/tickets/check", json={"code": code, "consume": True}, headers=ACTION).status_code == 409
        assert worker.get(f"/api/tickets/day?visit_date={future}").json()["guests"] == 3
        with app.state.runtime_sessions() as db:
            db.execute(update(Ticket).values(items=None))  # Row booked before the column existed.
            db.commit()
        assert user.get("/api/tickets").json()["items"][0]["items"] == {"adult": 3}
