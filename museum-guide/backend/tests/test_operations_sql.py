"""Nghiệp vụ vé, lượt và quản trị trên CSDL quan hệ.

Mặc định chạy trên SQLite; đặt TEST_OPERATIONS_DATABASE_URL=postgresql+psycopg://... để chạy trên PostgreSQL thật
(CI tầng Integration làm như vậy).
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from hashlib import sha256
from time import time
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.exc import OperationalError

from app.api import accounts
from app.api.accounts import add_account
from app.api.tickets import today
from app.database.visitor_models import Account, AccountSession, AdminSetupToken, TicketEvent
from tests.test_visitor_operations import ACTION, ADMIN, VISITOR, app_for, decode_png


@pytest.fixture
def ops_app(settings, tmp_path):
    app = app_for(settings.model_copy(update={"require_ticket_access": True}), tmp_path)
    with TestClient(app) as client:
        yield app, client


def add_admin(app):
    with app.state.runtime_sessions() as db:
        add_account(db, ADMIN, role="admin")


def staff_client(app):
    add_admin(app)
    staff = TestClient(app)
    staff.post("/api/account/login", json=ADMIN.model_dump(), headers=ACTION).raise_for_status()
    return staff


def test_registration_validation_ticket_gate_and_session_expiry(ops_app, monkeypatch):
    app, user = ops_app
    assert user.get("/api/sources").status_code == 401
    bad = user.post("/api/account/register", json={**VISITOR, "password": "123"}, headers=ACTION)
    assert bad.status_code == 422 and "10" in bad.json()["error"]["message"]
    assert user.post("/api/account/register", json={**VISITOR, "role": "admin"}, headers=ACTION).json()["role"] == "visitor"
    with app.state.runtime_sessions() as db:
        assert db.scalar(select(func.count()).select_from(Account).where(Account.email == VISITOR["email"])) == 1
    assert user.get("/api/account/access").json()["allowed"] is False
    assert user.get("/api/sources").status_code == 403
    future = user.post("/api/tickets", json={"visit_date": (today() + timedelta(days=1)).isoformat(), "quantity": 1},
                       headers=ACTION).json()
    user.post(f"/api/tickets/{future['id']}/pay-demo", headers=ACTION).raise_for_status()
    assert user.get("/api/account/access").json()["allowed"] is False
    ticket = user.post("/api/tickets", json={"visit_date": today().isoformat(), "quantity": 1}, headers=ACTION).json()
    user.post(f"/api/tickets/{ticket['id']}/pay-demo", headers=ACTION).raise_for_status()
    access = user.get("/api/account/access").json()
    assert access["can_enter"] is True and access["allowed"] is False
    user.post("/api/account/visit/start", headers=ACTION).raise_for_status()
    assert user.get("/api/account/access").json()["allowed"] is True
    assert user.get("/api/sources").status_code == 200
    with app.state.runtime_sessions() as db:
        assert db.get(AccountSession, user.cookies["museum_session"]) is None  # chỉ lưu bản băm của cookie
        db.execute(update(AccountSession).values(expires_at=int(time()) - 1))
        db.commit()
    assert user.get("/api/account/access").json()["allowed"] is False
    assert user.get("/api/sources").status_code == 401

    def unavailable(*_):
        raise OperationalError("SELECT 1", {}, Exception("QA disconnected database"))
    monkeypatch.setattr(accounts, "session_account", unavailable)
    assert user.get("/api/sources").status_code == 503
    assert user.get("/api/account/me").status_code == 503


def test_atomic_admission_ledger_and_access_after_use(ops_app):
    app, user = ops_app
    user.post("/api/account/register", json=VISITOR, headers=ACTION).raise_for_status()
    admin = staff_client(app)
    assert admin.get("/api/account/access").json()["allowed"] is True
    row = user.post("/api/tickets", json={"visit_date": today().isoformat(),
                                          "items": {"adult": 1, "student": 1, "child": 1}}, headers=ACTION).json()
    path = f"/api/tickets/{row['id']}"
    assert admin.get("/api/tickets/orders?status=pending").json()["total"] == 1
    user.post(path + "/pay-demo", headers=ACTION).raise_for_status()
    png = user.get(path + "/qr").content
    user.post(path + "/pay-demo", headers=ACTION).raise_for_status()
    assert png == user.get(path + "/qr").content
    code = decode_png(png)
    user.post("/api/account/visit/start", headers=ACTION).raise_for_status()
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda _: admin.post("/api/tickets/check", json={"code": code, "consume": True},
                                                     headers=ACTION), range(8)))
    assert sorted(r.status_code for r in results) == [200] + [409] * 7
    with app.state.runtime_sessions() as db:
        kinds = list(db.scalars(select(TicketEvent.type).where(TicketEvent.ticket_id == row["id"]).order_by(TicketEvent.id)))
    assert kinds == ["created", "paid", "admitted"]
    assert user.get("/api/account/access").json()["allowed"] is True
    assert user.get("/api/sources").status_code == 200
    assert user.get(path + "/qr").status_code == 409
    order = admin.get("/api/tickets/orders", params={"q": VISITOR["email"].upper()}).json()["items"][0]
    assert order["status"] == "used" and order["total_vnd"] == 45000 and order["web_consumed"] == 1
    assert "qr_token" not in order
    assert admin.get("/api/tickets/day").json()["admitted"] == 3
    assert admin.get("/api/admin/stats").json()["demo_total_vnd"] == 45000
    assert admin.get("/api/tickets/orders?q=%25").json()["total"] == 0
    assert user.get("/api/tickets/orders").status_code == 403


def test_private_first_admin_setup_is_one_use(ops_app):
    app, client = ops_app
    token = "private-setup-token-" + uuid4().hex
    body = {**ADMIN.model_dump(), "display_name": "Quản Trị Viên", "token": token}
    assert client.post("/api/account/admin-setup", json=body, headers=ACTION).status_code == 403
    with app.state.runtime_sessions() as db:
        db.add(AdminSetupToken(digest=sha256(token.encode()).hexdigest(), used=False, expires_at=int(time()) + 600))
        db.commit()
    response = client.post("/api/account/admin-setup", json=body, headers=ACTION)
    assert response.status_code == 201 and response.json()["role"] == "admin"
    assert client.get("/api/account/me").json()["display_name"] == "Quản Trị Viên"
    assert client.post("/api/account/admin-setup", json=body, headers=ACTION).status_code == 403


def test_full_name_and_admin_cap(ops_app):
    app, user = ops_app
    user.post("/api/account/register", json=VISITOR, headers=ACTION).raise_for_status()
    assert user.get("/api/account/access").json()["account"]["display_name"] == VISITOR["display_name"]
    staff = staff_client(app)
    second = {"email": "thanh.vien@example.test", "password": "member-admin-123", "display_name": "Thành Viên", "role": "admin"}
    assert staff.post("/api/admin/users", json=second, headers=ACTION).status_code == 201
    third = {**second, "email": "thua@example.test"}
    assert staff.post("/api/admin/users", json=third, headers=ACTION).status_code == 409
    assert staff.post("/api/admin/users", json={**third, "role": "visitor"}, headers=ACTION).json()["display_name"] == "Thành Viên"
    listed = staff.get("/api/admin/users", params={"q": "THUA"}).json()
    assert listed["total"] == 1 and listed["items"][0]["role"] == "visitor" and "password_hash" not in listed["items"][0]
