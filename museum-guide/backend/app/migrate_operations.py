"""Idempotently copy SQL visitor operations to MongoDB; never overwrite Mongo records."""
import json
from datetime import datetime, timezone
from time import time
from sqlalchemy import select
from .config import Settings
from .database.database import get_engine, runtime_sessions
from .database.visitor_models import Account, AccountSession, Ticket
from .database.mongo_operations import MongoOperations


def main():
    s = Settings()
    if s.runtime_db_path:
        # SQLite backup API gives a consistent snapshot even if WAL is active.
        import sqlite3
        backup = s.runtime_db_path.with_name(f'state-before-mongo-{int(time())}.db')
        with sqlite3.connect(s.runtime_db_path) as src, sqlite3.connect(backup) as dst:
            src.backup(dst)
        backup.chmod(0o600)
    store = MongoOperations(s)
    counts = {}
    with runtime_sessions(s.runtime_db_path, get_engine(s.database_url))() as db:
        accounts = [{'_id': r.id, 'email': r.email, 'password_hash': r.password_hash, 'role': r.role}
                    for r in db.scalars(select(Account))]
        sessions = [{'_id': r.digest, 'account_id': r.account_id, 'expires_at': datetime.fromtimestamp(r.expires_at, timezone.utc)}
                    for r in db.scalars(select(AccountSession))]
        tickets = [{'_id': r.id, 'account_id': r.account_id, 'visit_date': r.visit_date, 'quantity': r.quantity,
                    'items': json.loads(r.items) if r.items else {'adult': r.quantity}, 'total_vnd': r.total_vnd,
                    'status': r.status, 'qr_token': r.qr_token, 'created_at': r.created_at, 'used_at': r.used_at,
                    'payment': 'demo', 'events': [{'type': 'imported_from_sqlite', 'at': int(time()), 'actor_id': 'migration'}]}
                   for r in db.scalars(select(Ticket))]
        for collection, rows in [('accounts', accounts), ('sessions', sessions), ('tickets', tickets)]:
            inserted = 0
            for row in rows:
                inserted += bool(store.db[collection].update_one({'_id': row['_id']}, {'$setOnInsert': row}, upsert=True).upserted_id)
            counts[collection] = {'source': len(rows), 'new': inserted}
    store.client.close()
    print(json.dumps(counts))


if __name__ == '__main__':
    main()
