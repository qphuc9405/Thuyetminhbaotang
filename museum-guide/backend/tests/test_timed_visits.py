"""Kiểm thử lượt tham quan có điều khiển đồng hồ, trên CSDL quan hệ thật (SQLite hoặc PostgreSQL)."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from app.database.visitor_models import Ticket
from tests.test_operations_sql import ops_app, staff_client
from tests.test_visitor_operations import ACTION, VISITOR, decode_png
from app.services import visit_wallet


def prepare(app, user, quantity=2):
    user.post('/api/account/register', json=VISITOR, headers=ACTION).raise_for_status()
    body = {'visit_date': visit_wallet.date_today(), 'quantity': quantity}
    order = user.post('/api/tickets', json=body, headers=ACTION).json()
    path = '/api/tickets/' + order['id']
    user.post(path + '/pay-demo', headers=ACTION).raise_for_status()
    return order, path


def test_five_minutes_reload_renew_last_pass_and_multiple_tabs(ops_app, monkeypatch):
    app, user = ops_app
    now = [datetime(2026, 11, 30, 12, tzinfo=ZoneInfo('Asia/Ho_Chi_Minh')).timestamp()]
    monkeypatch.setattr(visit_wallet, 'clock', lambda: now[0])
    # Ticket booking date also uses Vietnam's date; this test does not rely on
    # the machine's current date.
    monkeypatch.setattr('app.api.tickets.today', lambda: datetime.fromtimestamp(now[0], ZoneInfo('Asia/Ho_Chi_Minh')).date())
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


def test_disable_auto_renew_preserves_spare_pass_and_midnight_closes_access(ops_app, monkeypatch):
    app, user = ops_app
    now = [datetime(2026, 11, 30, 23, 58, tzinfo=ZoneInfo('Asia/Ho_Chi_Minh')).timestamp()]
    monkeypatch.setattr(visit_wallet, 'clock', lambda: now[0])
    monkeypatch.setattr('app.api.tickets.today', lambda: datetime.fromtimestamp(now[0], ZoneInfo('Asia/Ho_Chi_Minh')).date())
    prepare(app, user)
    user.patch('/api/account/preferences', json={'auto_renew': False}, headers=ACTION).raise_for_status()
    user.post('/api/account/visit/start', headers=ACTION).raise_for_status()
    now[0] += 121
    assert user.post('/api/account/visit/heartbeat', headers=ACTION).json()['allowed'] is True
    now[0] += 180
    state = user.post('/api/account/visit/heartbeat', headers=ACTION).json()
    assert not state['allowed'] and state['available_today'] == 0  # spare belongs to yesterday
    assert user.get('/api/sources').status_code == 403


def test_qr_payment_is_owned_idempotent_and_does_not_start_timer(ops_app):
    app, user = ops_app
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


def test_auto_renew_off_returns_spare_credit_and_admin_payment_race_is_atomic(ops_app, monkeypatch):
    app, user = ops_app
    now = [visit_wallet.clock()]
    monkeypatch.setattr(visit_wallet, 'clock', lambda: now[0])
    prepare(app, user)
    user.patch('/api/account/preferences', json={'auto_renew': False}, headers=ACTION).raise_for_status()
    user.post('/api/account/visit/start', headers=ACTION).raise_for_status()
    now[0] += 301
    expired = user.post('/api/account/visit/heartbeat', headers=ACTION).json()
    assert not expired['allowed'] and expired['available_today'] == 1
    admin = staff_client(app)
    row = user.post('/api/tickets', json={'visit_date': visit_wallet.date_today(), 'quantity': 1}, headers=ACTION).json()
    with ThreadPoolExecutor(2) as pool:
        cancel = pool.submit(lambda: admin.post('/api/admin/orders/' + row['id'] + '/cancel', headers=ACTION))
        pay = pool.submit(lambda: user.post('/api/tickets/' + row['id'] + '/pay-demo', headers=ACTION))
        responses = [cancel.result(), pay.result()]
    assert sorted(r.status_code for r in responses) == [200, 409]
    with app.state.runtime_sessions() as db:
        status = db.scalar(select(Ticket.status).where(Ticket.id == row['id']))
    assert status in ('paid', 'cancelled')
    state = user.get('/api/account/access').json()
    assert state['available_today'] == (2 if status == 'paid' else 1)


def test_admin_controls_lock_stop_settings_and_wallet_recovery(ops_app):
    app, user = ops_app
    order, _ = prepare(app, user)
    account_id = user.get('/api/account/me').json()['id']
    staff = staff_client(app)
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
    new = user.post('/api/tickets', json={'visit_date': visit_wallet.date_today(), 'quantity': 1}, headers=ACTION).json()
    assert new['duration_seconds'] == 120 and new['total_vnd'] == 40000
    user.post('/api/tickets/' + new['id'] + '/pay-demo', headers=ACTION).raise_for_status()
    assert {r['action'] for r in staff.get('/api/admin/audit').json()['items']} >= {
        'end_visit', 'lock_account', 'unlock_account', 'update_demo_settings'}
    with app.state.runtime_sessions() as db:  # Đơn cũ giữ thời lượng lúc mua; lượt đã trừ không hoàn lại.
        old = db.get(Ticket, order['id'])
        assert (old.duration_seconds, old.consumed_units) == (300, 1)
    state = user.get('/api/account/access').json()
    assert state['purchased_units'] == 3 and state['available_today'] == 2
    # Ràng buộc CHECK chặn ghi lượt đã dùng vượt số vé, kể cả khi sửa trực tiếp trong CSDL.
    import pytest
    from sqlalchemy.exc import IntegrityError
    with app.state.runtime_sessions() as db, pytest.raises(IntegrityError):
        db.execute(update(Ticket).where(Ticket.id == new['id']).values(consumed_units=5))
        db.commit()
