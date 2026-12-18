"""Họ và tên khi đăng ký và giới hạn tài khoản quản trị (ADMIN_EMAILS, tối đa 2 admin)."""
import os
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pymongo import MongoClient

from app.api.accounts import MAX_ADMINS, Credentials, Registration, add_account, check_new_admin, password_hash
from tests.test_visitor_operations import ACTION, ADMIN, VISITOR, app_for


def test_registration_requires_full_name(settings, tmp_path):
    with TestClient(app_for(settings, tmp_path)) as client:
        missing = {k: v for k, v in VISITOR.items() if k != "display_name"}
        assert client.post("/api/account/register", json=missing, headers=ACTION).status_code == 422
        assert client.post("/api/account/register", json={**VISITOR, "display_name": "   "}, headers=ACTION).status_code == 422
    assert Registration(**{**VISITOR, "display_name": "  Nguyễn   Văn  A "}).display_name == "Nguyễn Văn A"


def test_admin_outside_allowlist_is_treated_as_visitor(settings, tmp_path):
    app = app_for(settings.model_copy(update={"admin_emails": "chu.nhiem@example.test, Thanh.Vien@example.test"}), tmp_path)
    with TestClient(app) as client:
        with app.state.runtime_sessions() as db:
            add_account(db, ADMIN, role="admin")
        body = client.post("/api/account/login", json=ADMIN.model_dump(), headers=ACTION).json()
        assert body["role"] == "visitor"
        assert client.get("/api/admin/stats").status_code == 403
        with app.state.runtime_sessions() as db:
            from app.database.visitor_models import Account
            from sqlalchemy import select
            assert db.scalar(select(Account.role).where(Account.email == ADMIN.email)) == "admin"  # dữ liệu gốc không bị sửa

        allowed = Credentials(email="thanh.vien@example.test", password="local-admin-demo-321")
        with app.state.runtime_sessions() as db:
            add_account(db, allowed, role="admin")
        assert client.post("/api/account/login", json=allowed.model_dump(), headers=ACTION).json()["role"] == "admin"
        assert client.get("/api/admin/stats").status_code == 200


def test_new_admin_checks(settings):
    s = settings.model_copy(update={"admin_emails": "a@example.test,b@example.test"})
    check_new_admin("A@example.test", 0, s)
    with pytest.raises(HTTPException) as outside:
        check_new_admin("c@example.test", 0, s)
    assert outside.value.status_code == 403
    with pytest.raises(HTTPException) as full:
        check_new_admin("b@example.test", MAX_ADMINS, s)
    assert full.value.status_code == 409
    with pytest.raises(HTTPException):
        check_new_admin("anyone@example.test", 2, settings)  # không khai báo danh sách: vẫn tối đa 2


@pytest.mark.skipif(os.getenv('RUN_MONGO_TESTS') != '1', reason='Requires real local MongoDB')
def test_mongo_full_name_and_admin_cap(settings, tmp_path):
    name = 'museum_guide_test_' + uuid4().hex
    s = settings.model_copy(update={'operations_backend': 'mongo', 'mongodb_database': name})
    app = app_for(s, tmp_path)
    try:
        with TestClient(app) as user:
            user.post('/api/account/register', json=VISITOR, headers=ACTION).raise_for_status()
            assert user.get('/api/account/access').json()['account']['display_name'] == VISITOR['display_name']
            app.state.mongo.add_account(ADMIN, password_hash(ADMIN.password), role='admin')
            staff = TestClient(app)
            staff.post('/api/account/login', json=ADMIN.model_dump(), headers=ACTION).raise_for_status()
            second = {'email': 'thanh.vien@example.test', 'password': 'member-admin-123', 'display_name': 'Thành Viên', 'role': 'admin'}
            assert staff.post('/api/admin/users', json=second, headers=ACTION).status_code == 201
            third = {**second, 'email': 'thua@example.test'}
            assert staff.post('/api/admin/users', json=third, headers=ACTION).status_code == 409
            assert staff.post('/api/admin/users', json={**third, 'role': 'visitor'}, headers=ACTION).json()['display_name'] == 'Thành Viên'
    finally:
        with MongoClient(s.mongodb_uri.get_secret_value()) as cleanup:
            cleanup.drop_database(name)
