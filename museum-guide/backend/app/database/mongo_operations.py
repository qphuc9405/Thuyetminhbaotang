"""Operational MongoDB store; ticket transitions and their audit events are atomic."""
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
from time import time

from pymongo import ASCENDING, MongoClient, ReturnDocument
from pymongo.errors import DuplicateKeyError
from fastapi import HTTPException


def account_object(doc):
    return SimpleNamespace(id=doc['_id'], email=doc['email'], role=doc['role'], password_hash=doc['password_hash'],
                           display_name=doc.get('display_name', ''), disabled=doc.get('disabled', False))


def public_ticket(doc):
    return {**{k: doc.get(k) for k in ('visit_date', 'quantity', 'total_vnd', 'status', 'created_at', 'used_at', 'items')},
            'id': doc['_id'], 'payment': 'demo'}


class MongoOperations:
    def __init__(self, settings):
        from ..services.live_events import LiveEvents
        self.events = LiveEvents()
        self.client = MongoClient(settings.mongodb_uri.get_secret_value(), serverSelectionTimeoutMS=3000, tz_aware=True)
        self.client.admin.command('ping')
        self.db = self.client[settings.mongodb_database]
        schemas = {
            'accounts': {'required': ['_id', 'email', 'password_hash', 'role'], 'properties': {
                '_id': {'bsonType': 'string'}, 'email': {'bsonType': 'string'},
                'password_hash': {'bsonType': 'string'}, 'role': {'enum': ['visitor', 'admin']}}},
            'sessions': {'required': ['_id', 'account_id', 'expires_at'], 'properties': {
                '_id': {'bsonType': 'string'}, 'account_id': {'bsonType': 'string'}, 'expires_at': {'bsonType': 'date'}}},
            'tickets': {'required': ['_id', 'account_id', 'visit_date', 'quantity', 'items', 'total_vnd', 'status', 'events'],
                'properties': {'_id': {'bsonType': 'string'}, 'account_id': {'bsonType': 'string'},
                    'visit_date': {'bsonType': 'string', 'pattern': '^\\d{4}-\\d{2}-\\d{2}$'},
                    'quantity': {'bsonType': ['int', 'long'], 'minimum': 1, 'maximum': 10},
                    'total_vnd': {'bsonType': ['int', 'long'], 'minimum': 0},
                    'status': {'enum': ['pending', 'paid', 'used', 'cancelled']},
                    'items': {'bsonType': 'object', 'minProperties': 1, 'additionalProperties': False,
                        'properties': {k: {'bsonType': ['int', 'long'], 'minimum': 0, 'maximum': 10}
                                       for k in ('adult', 'student', 'senior', 'child')}},
                    'events': {'bsonType': 'array', 'items': {'bsonType': 'object', 'required': ['type', 'at', 'actor_id']}}}},
        }
        schemas['journeys'] = {'required': ['_id', 'account_id', 'created_at', 'visited'], 'properties': {
            '_id': {'bsonType': 'string'}, 'account_id': {'bsonType': 'string'},
            'created_at': {'bsonType': ['double', 'int', 'long']},
            'visited': {'bsonType': 'array', 'uniqueItems': True, 'maxItems': 6,
                        'items': {'enum': ['museum', 'flag', 'bridge', 'donbienphong', 'union', 'monument']}}}}
        existing = self.db.list_collection_names()
        for name, schema in schemas.items():
            validator = {'$jsonSchema': {'bsonType': 'object', **schema}}
            if name not in existing:
                self.db.create_collection(name, validator=validator)
            else:
                self.db.command('collMod', name, validator=validator, validationLevel='strict')
        self.db.accounts.create_index('email', unique=True)
        self.db.sessions.create_index('expires_at', expireAfterSeconds=0)
        self.db.sessions.create_index('account_id')
        self.db.admin_setup_tokens.create_index('expires_at', expireAfterSeconds=0)
        self.db.tickets.create_index('qr_token', unique=True, partialFilterExpression={'qr_token': {'$type': 'string'}})
        self.db.tickets.create_index([('account_id', ASCENDING), ('created_at', -1)])
        self.db.tickets.create_index([('visit_date', ASCENDING), ('status', ASCENDING), ('created_at', -1)])
        self.db.tickets.create_index('payment_token', unique=True, partialFilterExpression={'payment_token': {'$type': 'string'}})
        self.db.admin_audit.create_index('at')
        self.db.journeys.create_index([('account_id', 1), ('created_at', -1)])
        from ..services.visit_wallet import VisitWallet
        self.wallet = VisitWallet(self)

    def notify(self, account_id):
        self.events.publish(account_id)

    def add_account(self, credentials, password_hash, role='visitor'):
        doc = {'_id': uuid4().hex, 'email': credentials.email, 'password_hash': password_hash,
               'role': role, 'display_name': getattr(credentials, 'display_name', '') or '', 'created_at': int(time())}
        try:
            self.db.accounts.insert_one(doc)
        except DuplicateKeyError as exc:
            raise HTTPException(409, 'Email đã đăng ký.') from exc
        return account_object(doc)

    def session_account(self, digest):
        session = self.db.sessions.find_one({'_id': digest, 'expires_at': {'$gt': datetime.now(timezone.utc)}})
        doc = self.db.accounts.find_one({'_id': session['account_id']}) if session else None
        if doc and doc.get('disabled'):
            raise HTTPException(403, 'Tài khoản đã bị khóa. Vui lòng liên hệ quản trị.')
        return account_object(doc) if doc else None

    def owned(self, account_id, ticket_id):
        ticket = self.db.tickets.find_one({'_id': ticket_id, 'account_id': account_id})
        if not ticket:
            raise HTTPException(404, 'Không tìm thấy vé.')
        return ticket

    def transition(self, account_id, ticket_id, status, **values):
        row = self.db.tickets.find_one_and_update(
            {'_id': ticket_id, 'account_id': account_id, 'status': 'pending'},
            {'$set': {'status': status, **values}, '$push': {'events': {'type': status, 'at': int(time()), 'actor_id': account_id}}},
            return_document=ReturnDocument.AFTER)
        if row is None:
            row = self.owned(account_id, ticket_id)
            if row['status'] != status:
                raise HTTPException(409, 'Trạng thái vé đã thay đổi.')
        if status == 'paid':
            self.wallet.sync(account_id)
        self.notify(account_id)
        return public_ticket(row)

    def inspect(self, code, consume, staff_id, today):
        import re
        token = code.strip().removeprefix('museum-ticket:')
        if not re.fullmatch(r'[\w-]{32}', token, re.ASCII):
            raise HTTPException(422, 'Mã QR vé không hợp lệ.')
        row = self.db.tickets.find_one({'qr_token': token})
        if not row:
            raise HTTPException(404, 'Không tìm thấy vé.')
        if row['status'] != 'paid':
            raise HTTPException(409, 'Vé đã sử dụng hoặc không còn hiệu lực.')
        if row['visit_date'] != today:
            raise HTTPException(409, 'Vé chỉ có hiệu lực vào ngày đã đặt.')
        if consume:
            now = int(time())
            row = self.db.tickets.find_one_and_update(
                {'_id': row['_id'], 'status': 'paid', 'visit_date': today},
                {'$set': {'status': 'used', 'used_at': now},
                 '$push': {'events': {'type': 'admitted', 'at': now, 'actor_id': staff_id}}},
                return_document=ReturnDocument.AFTER)
            if row is None:
                raise HTTPException(409, 'Vé đã được sử dụng.')
            self.notify(row['account_id'])
        return public_ticket(row)

    def statistics(self):
        rows = list(self.db.tickets.aggregate([{'$group': {'_id': '$status', 'orders': {'$sum': 1},
             'guests': {'$sum': '$quantity'}, 'total': {'$sum': '$total_vnd'}}}]))
        return {'visitors': self.db.accounts.count_documents({'role': 'visitor'}),
                'tickets': {r['_id']: r['orders'] for r in rows},
                'admissions': sum(r['guests'] for r in rows if r['_id'] == 'used'),
                'demo_total_vnd': sum(r['total'] for r in rows if r['_id'] in ('paid', 'used'))}
