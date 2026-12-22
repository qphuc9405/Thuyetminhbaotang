"""Issue a private, one-use first-admin setup link. No default admin password."""
from hashlib import sha256
from pathlib import Path
from secrets import token_urlsafe
from time import time

from sqlalchemy import delete

from .api.accounts import admin_count
from .config import Settings
from .database.database import get_engine, runtime_sessions, runtime_url
from .database.visitor_models import AdminSetupToken


def main():
    settings = Settings()
    sessions = runtime_sessions(settings.runtime_db_path, get_engine(settings.database_url), runtime_url(settings))
    try:
        with sessions() as db:
            if admin_count(db):
                raise SystemExit('Đã có admin. Dùng trang /admin để đăng nhập.')
            token = token_urlsafe(32)
            db.execute(delete(AdminSetupToken))
            db.add(AdminSetupToken(digest=sha256(token.encode()).hexdigest(), used=False,
                                   expires_at=int(time()) + 24 * 3600))
            db.commit()
    finally:
        sessions.kw["bind"].dispose()
    target = (settings.runtime_db_path or Path('data/runtime/state.db')).parent / 'admin-setup-link.txt'
    target.parent.mkdir(parents=True, exist_ok=True)
    # Địa chỉ web đầu tiên trong CORS_ORIGINS (production: https://tên-miền), mặc định máy dev.
    origin = next((o.strip().rstrip('/') for o in settings.cors_origins.split(',') if o.strip()), 'http://localhost:5173')
    target.write_text(origin + '/admin/setup#token=' + token + '\n')
    target.chmod(0o600)
    print('Đã lưu link thiết lập admin dùng một lần, hiệu lực 24 giờ tại:', target)


if __name__ == '__main__':
    main()
