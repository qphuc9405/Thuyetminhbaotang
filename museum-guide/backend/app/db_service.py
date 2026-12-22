"""Kiểm tra CSDL nghiệp vụ PostgreSQL trước khi chạy backend; tự bật compose.postgres.yml trên máy dev."""
import shutil
import subprocess
import time
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError

from .config import Settings
from .database.database import runtime_url

COMPOSE = Path(__file__).resolve().parents[3] / "compose.postgres.yml"


def ping(url):
    engine = create_engine(url, connect_args={"connect_timeout": 2})
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except OperationalError:
        return False
    finally:
        engine.dispose()


def main():
    url = runtime_url(Settings())
    if not url:
        print("CSDL nghiệp vụ: SQLite (OPERATIONS_DATABASE_URL trống, chỉ nên dùng khi chạy thử).")
        return
    if ping(url):
        print("PostgreSQL: sẵn sàng.")
        return
    host = make_url(url).host
    if host not in ("localhost", "127.0.0.1") or not COMPOSE.is_file() or not shutil.which("docker"):
        raise SystemExit("Không kết nối được PostgreSQL theo OPERATIONS_DATABASE_URL. Kiểm tra dịch vụ và mật khẩu.")
    print("Đang bật PostgreSQL bằng Docker (compose.postgres.yml)...")
    subprocess.run(["docker", "compose", "-f", str(COMPOSE), "up", "-d", "--wait"], check=True)
    for _ in range(20):
        if ping(url):
            print("PostgreSQL: sẵn sàng.")
            return
        time.sleep(.5)
    raise SystemExit("PostgreSQL chưa sẵn sàng. Xem: docker compose -f compose.postgres.yml logs")


if __name__ == "__main__":
    main()
