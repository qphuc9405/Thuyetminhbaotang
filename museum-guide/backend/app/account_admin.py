"""Ubuntu operator command to create an Admin without a default password."""
import argparse
from getpass import getpass

from fastapi import HTTPException
from pydantic import ValidationError

from .api.accounts import Registration, add_account, admin_count, check_new_admin
from .config import get_settings
from .database.database import get_engine, runtime_sessions, runtime_url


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
    sessions = runtime_sessions(settings.runtime_db_path, get_engine(settings.database_url), runtime_url(settings))
    with sessions() as db:
        try:
            check_new_admin(credentials.email, admin_count(db), settings)
            add_account(db, credentials, role="admin")
        except HTTPException as exc:
            parser.error(str(exc.detail))
    sessions.kw["bind"].dispose()
    print("Đã tạo tài khoản Admin.")


if __name__ == "__main__":
    main()
