"""Ubuntu operator command to create an Admin without a default password."""
import argparse
from getpass import getpass

from fastapi import HTTPException
from pydantic import ValidationError

from .api.accounts import Credentials, add_account
from .config import get_settings
from .database.database import get_engine, runtime_sessions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email")
    args = parser.parse_args()
    password = getpass("Mật khẩu quản trị (ít nhất 10 ký tự): ")
    if password != getpass("Nhập lại mật khẩu: "):
        parser.error("Hai mật khẩu khác nhau.")
    try:
        credentials = Credentials(email=args.email, password=password)
    except ValidationError:
        parser.error("Email hoặc độ dài mật khẩu không hợp lệ.")
    settings = get_settings()
    if settings.operations_backend == 'mongo':
        from .database.mongo_operations import MongoOperations
        from .api.accounts import password_hash
        store = MongoOperations(settings)
        try:
            store.add_account(credentials, password_hash(password), role='admin')
        except HTTPException as exc:
            parser.error(str(exc.detail))
        finally:
            store.client.close()
        print('Đã tạo tài khoản Admin trong MongoDB.')
        return
    with runtime_sessions(settings.runtime_db_path, get_engine(settings.database_url))() as db:
        try:
            add_account(db, credentials, role="admin")
        except HTTPException as exc:
            parser.error(str(exc.detail))
    print("Đã tạo tài khoản Admin.")


if __name__ == "__main__":
    main()
