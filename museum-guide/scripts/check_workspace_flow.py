"""Local HTTP integration: QR, SSE to both roles, concurrent entry and real 300s expiry.

Creates and removes only its own uniquely named QA accounts in the configured
operations database (PostgreSQL). Never changes prices, duration, real users or their tickets.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from secrets import token_urlsafe
import sys
from threading import Event
import time
from uuid import uuid4
import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app.config import Settings
from sqlalchemy import delete
from app.database.database import get_engine, runtime_sessions, runtime_url
from app.database.visitor_models import Account
from app.api.accounts import Credentials, add_account


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--base-url', default='http://localhost:5173/mg/api/')
    args = parser.parse_args()
    if not args.base_url.startswith(('http://localhost:', 'http://127.0.0.1:')):
        raise SystemExit('This QA script is restricted to a local test server.')
    args.output.mkdir(parents=True, exist_ok=True)
    settings = Settings()
    sessions = runtime_sessions(settings.runtime_db_path, get_engine(settings.database_url), runtime_url(settings))
    suffix = uuid4().hex[:12]
    emails = ['qa-workspace-' + suffix + '@example.test', 'qa-admin-' + suffix + '@example.test']
    password = token_urlsafe(22)
    with sessions() as db:
        add_account(db, Credentials(email=emails[1], password=password), 'admin')
    headers = {'X-Museum-Action': '1'}
    checks = []
    def check(value, label):
        assert value, label
        checks.append(label)
        print('PASS', label, flush=True)
    def post(client, path, body=None):
        r = client.post(path, json=body, headers=headers); r.raise_for_status(); return r.json()
    ready = [Event(), Event()]
    def watch(client, index):
        with client.stream('GET', 'account/events', timeout=20) as response:
            response.raise_for_status(); initial = None
            for line in response.iter_lines():
                if not line.startswith('data: '): continue
                revision = json.loads(line[6:])['revision']
                if initial is None: initial = revision; ready[index].set()
                elif revision != initial: return time.perf_counter()
    report = {}
    try:
        with httpx.Client(base_url=args.base_url, timeout=30) as user, httpx.Client(base_url=args.base_url, timeout=30) as admin:
            post(user, 'account/register', {'email': emails[0], 'password': password, 'display_name': 'QA Workspace'})
            post(admin, 'account/login', {'email': emails[1], 'password': password})
            check(user.get('sources').status_code == 403, 'Authenticated account without pass is denied content')
            offer = user.get('tickets/offer').json()
            check(offer['duration_seconds'] == 300, 'Live demo duration is exactly five minutes')
            order = post(user, 'tickets', {'visit_date': offer['today'], 'quantity': 1})
            png = user.get('tickets/' + order['id'] + '/payment-qr', params={'origin': 'http://localhost:5173'})
            png.raise_for_status()
            import cv2, numpy as np
            image = cv2.imdecode(np.frombuffer(png.content, np.uint8), cv2.IMREAD_COLOR)
            code = cv2.QRCodeDetector().detectAndDecode(image)[0]
            check(code.startswith('http://localhost:5173/pay#token='), 'Actual payment PNG contains the demo payment link')
            rgba = cv2.cvtColor(image, cv2.COLOR_BGR2RGBA)
            (args.output / 'qr-fixture.json').write_text(json.dumps({'width': image.shape[1], 'height': image.shape[0], 'rgba': rgba.reshape(-1).tolist(), 'expected': code}))
            with ThreadPoolExecutor(2) as pool:
                streams = [pool.submit(watch, user, 0), pool.submit(watch, admin, 1)]
                assert all(e.wait(5) for e in ready), 'SSE initial connection timeout'
                paid_at = time.perf_counter()
                post(user, 'tickets/payment/scan', {'code': code})
                delays = [future.result(timeout=5) - paid_at for future in streams]
                check(all(delay < 2 for delay in delays), 'Client and admin both receive payment event within two seconds')
                report['sse_delay_seconds'] = delays
            post(user, 'tickets/payment/scan', {'code': code})
            state = user.get('account/access').json()
            check(state['available_today'] == 1 and not state['allowed'], 'Repeated scanning grants one pass and does not start its timer')
            check(admin.get('tickets/orders', params={'q': order['id']}).json()['items'][0]['status'] == 'paid', 'Admin sees the same paid order')
            with ThreadPoolExecutor(8) as pool:
                entries = list(pool.map(lambda _: post(user, 'account/visit/start'), range(8)))
            active = entries[0]['active']
            check(len({v['active']['id'] for v in entries}) == 1, 'Eight tabs share one active visit')
            check(all(v['available_today'] == 0 for v in entries), 'Only one unit is consumed')
            check(active['expires_at'] - active['started_at'] == 300, 'Server deadline is start plus 300 seconds')
            check(user.get('sources').status_code == 200, 'An active visit can read museum content')
            reloaded = post(user, 'account/visit/start')
            check(reloaded['active']['expires_at'] == active['expires_at'], 'Reload keeps original expiry')
            print('Waiting for the actual five-minute deadline; no clock or database timestamps are modified.', flush=True)
            while time.time() < active['expires_at'] + .15:
                time.sleep(min(1, max(.01, active['expires_at'] + .15 - time.time())))
            expired = post(user, 'account/visit/heartbeat')
            check(not expired['allowed'] and not expired['can_enter'], 'After real 300 seconds the final pass cannot renew')
            check(user.get('sources').status_code == 403, 'Expired visit immediately loses API access')
            check(expired['consumed_units'] == 1, 'Expiry and repeated entry never duplicate charges')
            report.update({'actual_elapsed_seconds': time.time() - active['started_at'], 'checks': checks, 'passed': len(checks), 'active_duration': 300})
            (args.output / 'results.json').write_text(json.dumps(report, ensure_ascii=False, indent=2))
    finally:
        # ON DELETE CASCADE xoá luôn phiên, đơn vé, chi tiết vé, lượt và hành trình của hai tài khoản QA.
        with sessions() as db:
            db.execute(delete(Account).where(Account.email.in_(emails)))
            db.commit()
        sessions.kw['bind'].dispose()


if __name__ == '__main__': main()
