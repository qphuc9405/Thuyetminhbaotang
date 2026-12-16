"""One atomic wallet document per account prevents concurrent tabs spending twice."""
from datetime import datetime
from time import time
from uuid import uuid4
from zoneinfo import ZoneInfo
from pymongo import ReturnDocument


def clock():
    return time()


def date_today():
    return datetime.fromtimestamp(clock(), ZoneInfo('Asia/Ho_Chi_Minh')).date().isoformat()


class VisitWallet:
    def __init__(self, store):
        self.store = store
        self.db = store.db
        self.db.visit_wallets.create_index('active.expires_at')

    def settings(self):
        from .ticket_service import TICKET_TYPES
        value = self.db.settings.find_one({'_id': 'demo'}) or {}
        return {'duration_seconds': value.get('duration_seconds', 300), 'prices': value.get('prices', TICKET_TYPES)}

    def sync(self, account_id):
        self.db.visit_wallets.update_one({'_id': account_id}, {'$setOnInsert': {'orders': {}, 'auto_renew': True}}, upsert=True)
        # Reconcile paid orders on every read. A crash after payment cannot lose
        # credits; retries cannot restore spent credits because existing orders
        # are never overwritten.
        paid = list(self.db.tickets.find({'account_id': account_id, 'status': {'$in': ['paid', 'used']}}))
        for ticket in paid:
            key = 'orders.' + ticket['_id']
            self.db.visit_wallets.update_one({'_id': account_id, key: {'$exists': False}}, {'$set': {key: {
                'date': ticket['visit_date'], 'quantity': ticket['quantity'], 'consumed': 0,
                'duration_seconds': ticket.get('duration_seconds', 300)}}})
        return self.db.visit_wallets.find_one({'_id': account_id}), paid

    def state(self, account_id):
        now, today = clock(), date_today()
        wallet, paid = self.sync(account_id)
        orders = wallet.get('orders', {})
        valid_ids = {r['_id'] for r in paid}
        active = wallet.get('active')
        if active and (active['ticket_id'] not in valid_ids or active['expires_at'] <= now):
            active = None
        available = sum(max(0, v['quantity'] - v['consumed']) for k, v in orders.items()
                        if k in valid_ids and v['date'] == today and not v.get('revoked'))
        return {'allowed': bool(active), 'can_enter': bool(active or available), 'server_now': now,
                'active': active, 'auto_renew': wallet.get('auto_renew', True),
                'available_today': available, 'purchased_units': sum(r['quantity'] for r in paid),
                'consumed_units': sum(v['consumed'] for v in orders.values()),
                'pending_units': sum(r['quantity'] for r in self.db.tickets.find({'account_id': account_id, 'status': 'pending'})),
                'reason': 'active_visit' if active else 'visit_expired' if wallet.get('active') else 'ticket_required'}

    def start(self, account_id, *, renew=False):
        state = self.state(account_id)
        if state['allowed']:
            return state
        wallet = self.db.visit_wallets.find_one({'_id': account_id})
        if renew and (not wallet.get('active') or not wallet.get('auto_renew', True)):
            return state
        today, now = date_today(), clock()
        for ticket in self.db.tickets.find({'account_id': account_id, 'visit_date': today,
                                           'status': {'$in': ['paid', 'used']}}).sort([('created_at', 1), ('_id', 1)]):
            key = 'orders.' + ticket['_id']
            credit = wallet.get('orders', {}).get(ticket['_id'])
            if not credit or credit.get('revoked') or credit['consumed'] >= credit['quantity']:
                continue
            duration = credit['duration_seconds']
            active = {'id': uuid4().hex, 'ticket_id': ticket['_id'], 'visit_date': today,
                      'started_at': now, 'expires_at': now + duration, 'duration_seconds': duration}
            match = {'_id': account_id, key + '.consumed': {'$lt': credit['quantity']},
                     key + '.revoked': {'$ne': True}, '$or': [{'active': {'$exists': False}},
                       {'active.expires_at': {'$lte': now}}, {'active.visit_date': {'$ne': today}}]}
            if renew:
                match['auto_renew'] = True
            row = self.db.visit_wallets.find_one_and_update(match,
                {'$inc': {key + '.consumed': 1}, '$set': {'active': active},
                 '$push': {'history': {'type': 'started', **active}}}, return_document=ReturnDocument.AFTER)
            if row:
                self.store.notify(account_id)
                break
        return self.state(account_id)

    def order_usage(self, account_id):
        wallet = self.db.visit_wallets.find_one({'_id': account_id}) or {}
        return wallet.get('orders', {})
