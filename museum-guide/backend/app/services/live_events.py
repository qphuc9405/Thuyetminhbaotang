"""Small revision bus for the single-process demo; payloads contain no personal data."""
from threading import Lock


class LiveEvents:
    def __init__(self):
        self.lock = Lock()
        self.global_revision = 0
        self.revisions = {}

    def publish(self, account_id):
        with self.lock:
            self.global_revision += 1
            self.revisions[account_id] = self.global_revision

    def revision(self, account_id, admin=False):
        with self.lock:
            return self.global_revision if admin else max(self.revisions.get(account_id, 0), self.revisions.get('*', 0))
