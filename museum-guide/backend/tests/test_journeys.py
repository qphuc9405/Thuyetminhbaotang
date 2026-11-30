"""Progress is per authenticated entry, never a shared browser counter."""
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from tests.test_mongo_operations import mongo_app, pytestmark
from tests.test_visitor_operations import ACTION, VISITOR
from app.services import visit_wallet


def visitor(app, client, email):
    client.post('/api/account/register', json={**VISITOR, 'email': email}, headers=ACTION).raise_for_status()
    ticket = client.post('/api/tickets', json={'visit_date': visit_wallet.date_today(), 'quantity': 1}, headers=ACTION).json()
    client.post('/api/tickets/' + ticket['id'] + '/pay-demo', headers=ACTION).raise_for_status()
    client.post('/api/account/visit/start', headers=ACTION).raise_for_status()


def test_two_people_have_private_progress_and_new_entries_reset(mongo_app):
    app, alice = mongo_app
    bob = TestClient(app)
    visitor(app, alice, 'alice@example.test')
    visitor(app, bob, 'bob@example.test')
    first = alice.post('/api/account/journeys', headers=ACTION).json()
    assert first['visited'] == []
    path = '/api/account/journeys/' + first['id']
    for _ in range(2):
        saved = alice.post(path + '/visited', json={'zone_id': 'bridge'}, headers=ACTION)
        assert saved.json()['visited'] == ['bridge']
    own = bob.post('/api/account/journeys', headers=ACTION).json()
    assert own['visited'] == [] and own['id'] != first['id']
    assert bob.get(path).status_code == 404
    assert bob.post(path + '/visited', json={'zone_id': 'flag'}, headers=ACTION).status_code == 404
    second = alice.post('/api/account/journeys', headers=ACTION).json()
    assert second['id'] != first['id'] and second['visited'] == []
    assert alice.get(path).json()['visited'] == ['bridge']


def test_concurrent_updates_do_not_duplicate_visits_or_reset_billing(mongo_app):
    app, client = mongo_app
    visitor(app, client, 'journey@example.test')
    active = client.get('/api/account/access').json()['active']
    journey = client.post('/api/account/journeys', headers=ACTION).json()
    path = '/api/account/journeys/' + journey['id'] + '/visited'
    with ThreadPoolExecutor(8) as pool:
        rows = list(pool.map(lambda _: client.post(path, json={'zone_id': 'museum'}, headers=ACTION), range(8)))
    assert all(r.status_code == 200 for r in rows)
    assert client.get(path.removesuffix('/visited')).json()['visited'] == ['museum']
    assert client.post(path, json={'zone_id': 'invented-zone'}, headers=ACTION).status_code == 422
    still_active = client.get('/api/account/access').json()['active']
    assert still_active['id'] == active['id'] and still_active['expires_at'] == active['expires_at']


def test_unpaid_or_expired_users_cannot_record_a_visit(mongo_app, monkeypatch):
    app, client = mongo_app
    client.post('/api/account/register', json=VISITOR, headers=ACTION).raise_for_status()
    assert client.post('/api/account/journeys', headers=ACTION).status_code == 403
    ticket = client.post('/api/tickets', json={'visit_date': visit_wallet.date_today(), 'quantity': 1}, headers=ACTION).json()
    client.post('/api/tickets/' + ticket['id'] + '/pay-demo', headers=ACTION).raise_for_status()
    assert client.post('/api/account/journeys', headers=ACTION).status_code == 403
    active = client.post('/api/account/visit/start', headers=ACTION).json()['active']
    journey = client.post('/api/account/journeys', headers=ACTION).json()
    monkeypatch.setattr(visit_wallet, 'clock', lambda: active['expires_at'] + 1)
    assert client.post('/api/account/journeys/' + journey['id'] + '/visited', json={'zone_id': 'flag'}, headers=ACTION).status_code == 403
