"""Check the live demo ticket flow through the frontend proxy using separate sessions.

Creates QA visitor accounts/bookings. Run against a local test instance.
No LLM calls, real payment or real customer data are needed.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import getpass
import json
import os
from pathlib import Path
from secrets import token_urlsafe
from uuid import uuid4

import httpx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://localhost:5173/mg/api')
    parser.add_argument('--admin-email', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--require-access-gate', action='store_true')
    args = parser.parse_args()
    password = os.environ.get('TICKET_QA_ADMIN_PASSWORD') or getpass.getpass('QA admin password: ')
    suffix = uuid4().hex[:12]
    email = f'qa-client-{suffix}@example.test'
    other_email = f'qa-other-{suffix}@example.test'
    visitor_password = token_urlsafe(20)
    checks = []
    headers = {'X-Museum-Action': '1'}

    def check(condition, label):
        assert condition, label
        checks.append(label)

    def post(client, path, body=None):
        r = client.post(path, json=body, headers=headers)
        r.raise_for_status()
        return r.json()

    with httpx.Client(base_url=args.base_url + '/', timeout=30) as user, \
            httpx.Client(base_url=args.base_url + '/', timeout=30) as admin, \
            httpx.Client(base_url=args.base_url + '/', timeout=30) as other:
        check(admin.get('tickets/orders').status_code == 401, 'Anonymous cannot list admin orders')
        post(user, 'account/register', {'email': email, 'password': visitor_password})
        if args.require_access_gate:
            check(not user.get('account/access').json()['allowed'], 'Login alone does not unlock museum')
            check(user.get('sources').status_code == 403, 'Museum API rejects a visitor without paid ticket')
        post(other, 'account/register', {'email': other_email, 'password': visitor_password})
        check(user.get('tickets/orders').status_code == 403, 'Visitor cannot list admin orders')
        check(post(admin, 'account/login', {'email': args.admin_email, 'password': password})['role'] == 'admin', 'Separate admin session')
        offer = user.get('tickets/offer').json()
        check(offer['payment'] == 'demo', 'Payment explicitly simulated')
        visit = offer['today']
        admitted_before = admin.get('tickets/day').json()['admitted']
        body = {'visit_date': visit, 'items': {'adult': 1, 'student': 1, 'child': 1}}
        order = post(user, 'tickets', body)
        path = f"tickets/{order['id']}"
        check(order['status'] == 'pending' and order['total_vnd'] == 45000, 'Server prices mixed ticket types')
        check(user.get(path + '/qr').status_code == 409, 'Unpaid booking has no QR')
        params = {'q': order['id']}
        check(admin.get('tickets/orders', params=params).json()['items'][0]['status'] == 'pending', 'Admin sees pending client order')
        check(other.post(path + '/pay-demo', headers=headers).status_code == 404, 'Another visitor cannot pay this booking')
        post(user, path + '/pay-demo')
        if args.require_access_gate:
            check(user.get('account/access').json()['can_enter'], 'Demo payment grants a ready pass')
            post(user, 'account/visit/start')
            check(user.get('account/access').json()['allowed'], 'Starting a timed pass unlocks museum')
            check(user.get('sources').status_code == 200, 'Paid visitor can read museum content')
        png = user.get(path + '/qr')
        png.raise_for_status()
        check(png.content.startswith(b'\x89PNG'), 'Client receives actual QR image')
        post(user, path + '/pay-demo')
        check(user.get(path + '/qr').content == png.content, 'Repeated demo payment preserves QR')
        check(admin.get('tickets/orders', params=params).json()['items'][0]['status'] == 'paid', 'Admin sees demo payment')
        scanned = admin.post('tickets/scan', content=png.content, headers=headers)
        scanned.raise_for_status()
        code = scanned.json()['code']
        check(scanned.json()['ticket']['id'] == order['id'], 'Admin decodes client QR image')
        with ThreadPoolExecutor(max_workers=8) as pool:
            responses = list(pool.map(lambda _: admin.post('tickets/check', json={'code': code, 'consume': True}, headers=headers), range(8)))
        check(sorted(r.status_code for r in responses) == [200] + [409] * 7, 'Eight simultaneous admissions succeed exactly once')
        check(admin.get('tickets/orders', params=params).json()['items'][0]['status'] == 'used', 'Admin ledger records used ticket')
        history = user.get('tickets').json()['items']
        check(next(t for t in history if t['id'] == order['id'])['status'] == 'used', 'Client history reflects admin admission')
        check(user.get(path + '/qr').status_code == 409, 'Used ticket cannot issue another QR')
        if args.require_access_gate:
            check(user.get('account/access').json()['allowed'], 'Used ticket retains guide access on visit date')
        check(admin.post('tickets/scan', content=png.content, headers=headers).status_code == 409, 'Saved QR cannot be replayed')
        cancelled = post(user, 'tickets', body)
        cancel_path = f"tickets/{cancelled['id']}"
        post(user, cancel_path + '/cancel')
        check(user.post(cancel_path + '/pay-demo', headers=headers).status_code == 409, 'Cancelled booking cannot be paid')
        check(admin.get('tickets/orders', params={'q': cancelled['id'], 'status': 'cancelled'}).json()['total'] == 1, 'Admin sees cancellation')
        future = post(user, 'tickets', {**body, 'visit_date': (date.fromisoformat(visit) + timedelta(days=1)).isoformat()})
        future_path = f"tickets/{future['id']}"
        post(user, future_path + '/pay-demo')
        check(admin.post('tickets/scan', content=user.get(future_path + '/qr').content, headers=headers).status_code == 409, 'Future ticket rejected at gate today')
        check(admin.get('tickets/day').json()['admitted'] == admitted_before + 3, 'Day dashboard counts the admitted group exactly once')
        user.post('account/logout', headers=headers).raise_for_status()
        check(user.get('tickets').status_code == 401, 'Logout ends visitor access')
        if args.require_access_gate:
            check(user.get('sources').status_code == 401, 'Logout immediately closes museum API access')
        post(user, 'account/login', {'email': email, 'password': visitor_password})
        check(len(user.get('tickets').json()['items']) == 3, 'Bookings survive visitor logout and login')
    report = {'base_url': args.base_url, 'passed': len(checks), 'checks': checks,
              'qa_emails': [email, other_email], 'ticket_ids': [order['id'], cancelled['id'], future['id']]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
