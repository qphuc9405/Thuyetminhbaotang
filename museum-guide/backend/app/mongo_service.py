"""Start only the project's loopback MongoDB when needed; never open legacy data."""
import shutil
import socket
import subprocess
import time
from urllib.parse import urlparse
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from .config import Settings


def main():
    s = Settings()
    if s.operations_backend != 'mongo':
        return
    uri = s.mongodb_uri.get_secret_value()
    client = MongoClient(uri, serverSelectionTimeoutMS=1000)
    try:
        try:
            client.admin.command('ping')
            print('MongoDB: sẵn sàng.')
            return
        except PyMongoError:
            pass
        url = urlparse(uri)
        if url.hostname not in ('localhost', '127.0.0.1') or url.username or url.query:
            raise SystemExit('Không kết nối được MongoDB đã cấu hình. Kiểm tra dịch vụ và thông tin kết nối.')
        port = url.port or 27017
        with socket.socket() as sock:
            if sock.connect_ex(('127.0.0.1', port)) == 0:
                raise SystemExit('Cổng MongoDB đang dùng nhưng không xác thực được kết nối.')
        binary = shutil.which('mongod')
        if not binary:
            raise SystemExit('Chưa tìm thấy mongod. Hãy khởi động MongoDB trước.')
        root = s.runtime_db_path.parent
        data = root / 'mongodb'
        data.mkdir(parents=True, exist_ok=True)
        process = subprocess.Popen([binary, '--dbpath', str(data), '--bind_ip', '127.0.0.1',
            '--port', str(port), '--logpath', str(root / 'mongodb.log')],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        (root / 'mongodb.pid').write_text(str(process.pid))
        for _ in range(20):
            if process.poll() is not None:
                raise SystemExit('MongoDB dừng khi khởi động. Xem data/runtime/mongodb.log.')
            try:
                client.admin.command('ping')
                print('Đã khởi động MongoDB dự án, chỉ lắng nghe 127.0.0.1.')
                return
            except PyMongoError:
                time.sleep(.25)
        raise SystemExit('MongoDB chưa sẵn sàng. Xem data/runtime/mongodb.log.')
    finally:
        client.close()


if __name__ == '__main__':
    main()
