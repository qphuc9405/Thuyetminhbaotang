"""Issue a private, one-use first-admin setup link. No default admin password."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe
from .config import Settings
from .database.mongo_operations import MongoOperations


def main():
    settings = Settings()
    if settings.operations_backend != 'mongo':
        raise SystemExit('Cần OPERATIONS_BACKEND=mongo.')
    store = MongoOperations(settings)
    try:
        if store.db.accounts.count_documents({'role': 'admin'}):
            raise SystemExit('Đã có admin. Dùng trang /admin để đăng nhập.')
        token = token_urlsafe(32)
        store.db.admin_setup_tokens.delete_many({})
        store.db.admin_setup_tokens.insert_one({'_id': sha256(token.encode()).hexdigest(),
            'used': False, 'expires_at': datetime.now(timezone.utc) + timedelta(days=1)})
        target = settings.runtime_db_path.parent / 'admin-setup-link.txt'
        target.write_text('http://localhost:5173/admin/setup#token=' + token + '\n')
        target.chmod(0o600)
        print('Đã lưu link thiết lập admin dùng một lần, hiệu lực 24 giờ tại:', target)
    finally:
        store.client.close()


if __name__ == '__main__':
    main()
