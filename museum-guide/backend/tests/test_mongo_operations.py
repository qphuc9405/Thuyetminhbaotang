"""Run explicitly with RUN_MONGO_TESTS=1 against the real local MongoDB."""
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from pymongo import MongoClient
from app.api.accounts import Credentials, password_hash
from app.api.tickets import today
from tests.test_visitor_operations import app_for, ACTION, VISITOR, ADMIN, decode_png

pytestmark = pytest.mark.skipif(os.getenv('RUN_MONGO_TESTS') != '1', reason='Requires real local MongoDB')


@pytest.fixture
def mongo_app(settings, tmp_path):
    name = 'museum_guide_test_' + uuid4().hex
    s = settings.model_copy(update={'operations_backend': 'mongo', 'mongodb_database': name, 'require_ticket_access': True})
    app = app_for(s, tmp_path)
    try:
        with TestClient(app) as client:
            yield app, client
    finally:
        with MongoClient(s.mongodb_uri.get_secret_value()) as cleanup:
            cleanup.drop_database(name)


def test_mongo_registration_validation_ticket_gate_and_session_expiry(mongo_app, monkeypatch):
    app, user = mongo_app
    assert user.get('/api/sources').status_code == 401

    bad = user.post('/api/account/register', json={**VISITOR, 'password': '123'}, headers=ACTION)
    assert bad.status_code == 422 and '10' in bad.json()['error']['message']
    assert user.post('/api/account/register', json={**VISITOR, 'role': 'admin'}, headers=ACTION).json()['role'] == 'visitor'
    assert app.state.mongo.db.accounts.count_documents({'email': VISITOR['email']}) == 1
    assert user.get('/api/account/access').json()['allowed'] is False
    assert user.get('/api/sources').status_code == 403
    future = user.post('/api/tickets', json={'visit_date': (today() + timedelta(days=1)).isoformat(), 'quantity': 1}, headers=ACTION).json()
    user.post(f"/api/tickets/{future['id']}/pay-demo", headers=ACTION).raise_for_status()
    assert user.get('/api/account/access').json()['allowed'] is False
    ticket = user.post('/api/tickets', json={'visit_date': today().isoformat(), 'quantity': 1}, headers=ACTION).json()
    assert user.get('/api/account/access').json()['allowed'] is False
    user.post(f"/api/tickets/{ticket['id']}/pay-demo", headers=ACTION).raise_for_status()
    assert user.get('/api/account/access').json()['can_enter'] is True
    assert user.get('/api/account/access').json()['allowed'] is False
    user.post('/api/account/visit/start', headers=ACTION).raise_for_status()
    assert user.get('/api/account/access').json()['allowed'] is True
    assert user.get('/api/sources').status_code == 200
    cookie = user.cookies['museum_session']
    assert app.state.mongo.db.sessions.find_one({'_id': cookie}) is None
    app.state.mongo.db.sessions.update_many({}, {'$set': {'expires_at': datetime.now(timezone.utc) - timedelta(seconds=1)}})
    assert user.get('/api/account/access').json()['allowed'] is False
    assert user.get('/api/sources').status_code == 401
    from pymongo.errors import ConnectionFailure
    def unavailable(_):
        raise ConnectionFailure('QA disconnected database')
    monkeypatch.setattr(app.state.mongo, 'session_account', unavailable)
    assert user.get('/api/sources').status_code == 503


def test_mongo_atomic_admission_ledger_and_access_after_use(mongo_app):
    app, user = mongo_app
    user.post('/api/account/register', json=VISITOR, headers=ACTION).raise_for_status()
    app.state.mongo.add_account(ADMIN, password_hash(ADMIN.password), role='admin')
    admin = TestClient(app)
    admin.post('/api/account/login', json=ADMIN.model_dump(), headers=ACTION).raise_for_status()
    assert admin.get('/api/account/access').json()['allowed'] is True
    row = user.post('/api/tickets', json={'visit_date': today().isoformat(), 'items': {'adult': 1, 'student': 1, 'child': 1}}, headers=ACTION).json()
    path = f"/api/tickets/{row['id']}"
    assert admin.get('/api/tickets/orders?status=pending').json()['total'] == 1
    user.post(path + '/pay-demo', headers=ACTION).raise_for_status()
    png = user.get(path + '/qr').content
    user.post(path + '/pay-demo', headers=ACTION).raise_for_status()
    assert png == user.get(path + '/qr').content
    code = decode_png(png)
    user.post('/api/account/visit/start', headers=ACTION).raise_for_status()
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda _: admin.post('/api/tickets/check', json={'code': code, 'consume': True}, headers=ACTION), range(8)))
    assert sorted(r.status_code for r in results) == [200] + [409] * 7
    stored = app.state.mongo.db.tickets.find_one({'_id': row['id']})
    assert len([e for e in stored['events'] if e['type'] == 'admitted']) == 1
    assert user.get('/api/account/access').json()['allowed'] is True
    assert user.get('/api/sources').status_code == 200
    assert user.get(path + '/qr').status_code == 409
    order = admin.get('/api/tickets/orders', params={'q': VISITOR['email']}).json()['items'][0]
    assert order['status'] == 'used' and order['total_vnd'] == 45000
    assert 'qr_token' not in order
    assert admin.get('/api/tickets/day').json()['admitted'] == 3
    assert admin.get('/api/admin/stats').json()['demo_total_vnd'] == 45000
    assert admin.get('/api/tickets/orders?q=%25').json()['total'] == 0
    assert user.get('/api/tickets/orders').status_code == 403


def test_private_first_admin_setup_is_one_use(mongo_app):
    app, client = mongo_app
    token = 'private-setup-token-' + uuid4().hex
    body = {**ADMIN.model_dump(), 'display_name': 'Quản Trị Viên', 'token': token}
    assert client.post('/api/account/admin-setup', json=body, headers=ACTION).status_code == 403
    app.state.mongo.db.admin_setup_tokens.insert_one({'_id': sha256(token.encode()).hexdigest(),
        'used': False, 'expires_at': datetime.now(timezone.utc) + timedelta(minutes=10)})
    response = client.post('/api/account/admin-setup', json=body, headers=ACTION)
    assert response.status_code == 201 and response.json()['role'] == 'admin'
    assert client.get('/api/account/me').json()['role'] == 'admin'
    assert client.post('/api/account/admin-setup', json=body, headers=ACTION).status_code == 403


def test_existing_sql_accounts_sessions_and_tickets_migrate_without_overwriting_mongo(mongo_app, monkeypatch):
    from time import time
    from app import migrate_operations
    from app.api.accounts import add_account
    from app.database.visitor_models import AccountSession, Ticket
    app, client = mongo_app
    raw_cookie = 'migration-cookie-' + uuid4().hex
    ticket_id = uuid4().hex
    with app.state.runtime_sessions() as db:
        account = add_account(db, Credentials(email='migration@example.test', password='migration-demo-123'))
        db.add(AccountSession(digest=sha256(raw_cookie.encode()).hexdigest(), account_id=account.id, expires_at=int(time()) + 3600))
        db.add(Ticket(id=ticket_id, account_id=account.id, quantity=1, items=None, visit_date=today().isoformat(),
            total_vnd=30000, status='paid', qr_token='q' * 32, created_at=int(time())))
        db.commit()
    monkeypatch.setattr(migrate_operations, 'Settings', lambda: app.state.settings)
    migrate_operations.main()
    client.cookies.set('museum_session', raw_cookie)
    assert client.get('/api/account/me').json()['email'] == 'migration@example.test'
    client.post('/api/account/visit/start', headers=ACTION).raise_for_status()
    assert client.get('/api/account/access').json()['allowed'] is True
    assert client.get('/api/tickets').json()['items'][0]['items'] == {'adult': 1}
    app.state.mongo.db.tickets.update_one({'_id': ticket_id}, {'$set': {'status': 'used'}})
    migrate_operations.main()
    assert app.state.mongo.db.accounts.count_documents({'email': 'migration@example.test'}) == 1
    assert client.get('/api/tickets').json()['items'][0]['status'] == 'used'
