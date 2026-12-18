"""Ubuntu operator command to create an Admin without a default password."""
import argparse
from getpass import getpass

from fastapi import HTTPException
from pydantic import ValidationError

from .api.accounts import Registration, add_account, check_new_admin
from .config import get_settings
from .database.database import get_engine, runtime_sessions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email")
    parser.add_argument("--name", required=True, help="Họ và tên của quản trị viên")
    args = parser.parse_args()
    password = getpass("Mật khẩu quản trị (ít nhất 10 ký tự): ")
    if password != getpass("Nhập lại mật khẩu: "):
        parser.error("Hai mật khẩu khác nhau.")
    try:
        credentials = Registration(email=args.email, password=password, display_name=args.name)
    except ValidationError:
        parser.error("Email, họ tên hoặc độ dài mật khẩu không hợp lệ.")
    settings = get_settings()
    if settings.operations_backend == 'mongo':
        from .database.mongo_operations import MongoOperations
        from .api.accounts import password_hash
        store = MongoOperations(settings)
        try:
            check_new_admin(credentials.email, store.db.accounts.count_documents({'role': 'admin'}), settings)
            store.add_account(credentials, password_hash(password), role='admin')
        except HTTPException as exc:
            parser.error(str(exc.detail))
        finally:
            store.client.close()
        print('Đã tạo tài khoản Admin trong MongoDB.')
        return
    with runtime_sessions(settings.runtime_db_path, get_engine(settings.database_url))() as db:
        try:
            from sqlalchemy import func, select
            from .database.visitor_models import Account
            check_new_admin(credentials.email, db.scalar(select(func.count()).select_from(Account).where(Account.role == "admin")), settings)
            add_account(db, credentials, role="admin")
        except HTTPException as exc:
            parser.error(str(exc.detail))
    print("Đã tạo tài khoản Admin.")


if __name__ == "__main__":
    main()
