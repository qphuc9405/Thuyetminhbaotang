"""Clock-controlled integration tests on real MongoDB, not a mocked database."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo
import pytest
from fastapi.testclient import TestClient
from tests.test_mongo_operations import mongo_app, pytestmark
from tests.test_visitor_operations import ACTION, VISITOR, ADMIN, decode_png
from app.api.accounts import password_hash
from app.services import visit_wallet


def prepare(app, user, quantity=2):
    user.post('/api/account/register', json=VISITOR, headers=ACTION).raise_for_status()
    body = {'visit_date': visit_wallet.date_today(), 'quantity': quantity}
    order = user.post('/api/tickets', json=body, headers=ACTION).json()
    path = '/api/tickets/' + order['id']
    user.post(path + '/pay-demo', headers=ACTION).raise_for_status()
    return order, path


def test_five_minutes_reload_renew_last_pass_and_multiple_tabs(mongo_app, monkeypatch):
    app, user = mongo_app
    now = [datetime(2026, 11, 30, 12, tzinfo=ZoneInfo('Asia/Ho_Chi_Minh')).timestamp()]
    monkeypatch.setattr(visit_wallet, 'clock', lambda: now[0])
    # Ticket booking date also uses Vietnam's date; this test does not rely on
    # the machine's current date.
    monkeypatch.setattr('app.api.mongo_tickets.today', lambda: datetime.fromtimestamp(now[0], ZoneInfo('Asia/Ho_Chi_Minh')).date())
    prepare(app, user)
    assert user.get('/api/account/access').json()['available_today'] == 2
    assert not user.get('/api/account/access').json()['allowed']
    with ThreadPoolExecutor(8) as pool:
        rows = list(pool.map(lambda _: user.post('/api/account/visit/start', headers=ACTION).json(), range(8)))
    ids = {r['active']['id'] for r in rows}
    assert len(ids) == 1 and all(r['available_today'] == 1 for r in rows)
    active = rows[0]['active']
    assert active['expires_at'] - active['started_at'] == 300
    now[0] += 299
    reload = user.post('/api/account/visit/start', headers=ACTION).json()
    assert reload['active']['id'] == active['id'] and reload['active']['expires_at'] == active['expires_at']
    now[0] += 1
    assert user.get('/api/sources').status_code == 403
    with ThreadPoolExecutor(8) as pool:
        renewed = list(pool.map(lambda _: user.post('/api/account/visit/heartbeat', headers=ACTION).json(), range(8)))
    assert len({r['active']['id'] for r in renewed}) == 1
    assert all(r['available_today'] == 0 for r in renewed)
    now[0] += 300
    expired = user.post('/api/account/visit/heartbeat', headers=ACTION).json()
    assert not expired['allowed'] and not expired['can_enter']
    assert user.get('/api/sources').status_code == 403
    assert expired['consumed_units'] == 2


def test_disable_auto_renew_preserves_spare_pass_and_midnight_closes_access(mongo_app, monkeypatch):
    app, user = mongo_app
    now = [datetime(2026, 11, 30, 23, 58, tzinfo=ZoneInfo('Asia/Ho_Chi_Minh')).timestamp()]
    monkeypatch.setattr(visit_wallet, 'clock', lambda: now[0])
    monkeypatch.setattr('app.api.mongo_tickets.today', lambda: datetime.fromtimestamp(now[0], ZoneInfo('Asia/Ho_Chi_Minh')).date())
    prepare(app, user)
    user.patch('/api/account/preferences', json={'auto_renew': False}, headers=ACTION).raise_for_status()
    user.post('/api/account/visit/start', headers=ACTION).raise_for_status()
    now[0] += 121
    assert user.post('/api/account/visit/heartbeat', headers=ACTION).json()['allowed'] is True
    now[0] += 180
    state = user.post('/api/account/visit/heartbeat', headers=ACTION).json()
    assert not state['allowed'] and state['available_today'] == 0  # spare belongs to yesterday
    assert user.get('/api/sources').status_code == 403


def test_qr_payment_is_owned_idempotent_and_does_not_start_timer(mongo_app):
    app, user = mongo_app
    user.post('/api/account/register', json=VISITOR, headers=ACTION).raise_for_status()
    order = user.post('/api/tickets', json={'visit_date': visit_wallet.date_today(), 'quantity': 2}, headers=ACTION).json()
    png = user.get('/api/tickets/' + order['id'] + '/payment-qr', params={'origin': 'http://localhost:5173'})
    assert png.status_code == 200
    code = decode_png(png.content)
    assert code.startswith('http://localhost:5173/pay#token=')
    other = TestClient(app)
    other.post('/api/account/register', json={**VISITOR, 'email': 'stranger@example.test'}, headers=ACTION).raise_for_status()
    assert other.post('/api/tickets/payment/scan', json={'code': code}, headers=ACTION).status_code == 404
    for _ in range(3):
        assert user.post('/api/tickets/payment/scan', json={'code': code}, headers=ACTION).json()['status'] == 'paid'
    state = user.get('/api/account/access').json()
    assert state['available_today'] == 2 and state['active'] is None
    user.post('/api/account/visit/start', headers=ACTION).raise_for_status()
    user.post('/api/tickets/payment/scan', json={'code': code}, headers=ACTION).raise_for_status()
    assert user.get('/api/account/access').json()['available_today'] == 1
    assert user.post('/api/tickets/payment/scan', json={'code': 'museum-ticket:' + 'x' * 32}, headers=ACTION).status_code == 422
    assert user.get('/api/tickets/' + order['id'] + '/payment-qr', params={'origin': 'http://localhost:5173'}).status_code == 409


def test_auto_renew_off_returns_spare_credit_and_admin_payment_race_is_atomic(mongo_app, monkeypatch):
    app, user = mongo_app
    now = [visit_wallet.clock()]
    monkeypatch.setattr(visit_wallet, 'clock', lambda: now[0])
    prepare(app, user)
    user.patch('/api/account/preferences', json={'auto_renew': False}, headers=ACTION).raise_for_status()
    user.post('/api/account/visit/start', headers=ACTION).raise_for_status()
    now[0] += 301
    expired = user.post('/api/account/visit/heartbeat', headers=ACTION).json()
    assert not expired['allowed'] and expired['available_today'] == 1
    app.state.mongo.add_account(ADMIN, password_hash(ADMIN.password), 'admin')
    admin = TestClient(app)
    admin.post('/api/account/login', json=ADMIN.model_dump(), headers=ACTION).raise_for_status()
    row = user.post('/api/tickets', json={'visit_date': visit_wallet.date_today(), 'quantity': 1}, headers=ACTION).json()
    with ThreadPoolExecutor(2) as pool:
        cancel = pool.submit(lambda: admin.post('/api/admin/orders/' + row['id'] + '/cancel', headers=ACTION))
        pay = pool.submit(lambda: user.post('/api/tickets/' + row['id'] + '/pay-demo', headers=ACTION))
        responses = [cancel.result(), pay.result()]
    assert sorted(r.status_code for r in responses) == [200, 409]
    stored = app.state.mongo.db.tickets.find_one({'_id': row['id']})
    assert stored['status'] in ('paid', 'cancelled')
    state = user.get('/api/account/access').json()
    assert state['available_today'] == (2 if stored['status'] == 'paid' else 1)


def test_admin_controls_lock_stop_settings_and_wallet_recovery(mongo_app):
    app, user = mongo_app
    order, _ = prepare(app, user)
    account_id = user.get('/api/account/me').json()['id']
    app.state.mongo.add_account(ADMIN, password_hash(ADMIN.password), 'admin')
    staff = TestClient(app)
    staff.post('/api/account/login', json=ADMIN.model_dump(), headers=ACTION).raise_for_status()
    assert user.get('/api/admin/users').status_code == 403
    user.post('/api/account/visit/start', headers=ACTION).raise_for_status()
    assert staff.get('/api/admin/visits').json()['items'][0]['account_id'] == account_id
    staff.post(f'/api/admin/visits/{account_id}/end', headers=ACTION).raise_for_status()
    assert not user.post('/api/account/visit/heartbeat', headers=ACTION).json()['allowed']
    staff.patch(f'/api/admin/users/{account_id}', json={'disabled': True}, headers=ACTION).raise_for_status()
    assert user.get('/api/account/me').status_code == 403
    staff.patch(f'/api/admin/users/{account_id}', json={'disabled': False}, headers=ACTION).raise_for_status()
    assert user.get('/api/account/me').status_code == 200
    staff.patch('/api/admin/settings', json={'duration_seconds': 120, 'prices': {'adult': 40000, 'student': 20000, 'senior': 10000, 'child': 0}}, headers=ACTION).raise_for_status()
    assert app.state.mongo.wallet.order_usage(account_id)[order['id']]['duration_seconds'] == 300
    new = user.post('/api/tickets', json={'visit_date': visit_wallet.date_today(), 'quantity': 1}, headers=ACTION).json()
    assert new['duration_seconds'] == 120 and new['total_vnd'] == 40000
    user.post('/api/tickets/' + new['id'] + '/pay-demo', headers=ACTION).raise_for_status()
    assert staff.get('/api/admin/audit').json()['items']
    # Simulate an interrupted payment-to-wallet synchronization.
    app.state.mongo.db.visit_wallets.update_one({'_id': account_id}, {'$unset': {'orders.' + new['id']: ''}})
    recovered = app.state.mongo.wallet.state(account_id)
    assert recovered['purchased_units'] == 3 and recovered['available_today'] == 2
    assert app.state.mongo.wallet.order_usage(account_id)[order['id']]['consumed'] == 1
