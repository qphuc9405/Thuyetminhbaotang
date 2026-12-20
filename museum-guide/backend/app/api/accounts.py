"""Local Visitor accounts, opaque sessions and Admin authorization."""
from collections import deque
from hashlib import scrypt, sha256
from hmac import compare_digest
from secrets import token_bytes, token_urlsafe
from threading import Lock
from time import monotonic, time
from uuid import uuid4
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
import re

from ..database.database import get_runtime_session
from ..database.visitor_models import Account, AccountSession

router = APIRouter(prefix="/api/account", tags=["account"])
COOKIE = "museum_session"
SESSION_SECONDS = 12 * 3600


class Credentials(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=10, max_length=128)

    @field_validator("email")
    @classmethod
    def clean_email(cls, value):
        value = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Email không hợp lệ.")
        return value


class Registration(Credentials):
    display_name: str = Field(min_length=2, max_length=80)

    @field_validator("display_name", mode="before")
    @classmethod
    def clean_name(cls, value):
        return " ".join(str(value or "").split())


class AdminSetup(Registration):
    token: str = Field(min_length=32, max_length=200)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=10, max_length=128)


MAX_ADMINS = 2


def admin_emails(settings) -> set[str]:
    return {e.strip().lower() for e in (getattr(settings, "admin_emails", "") or "").split(",") if e.strip()}


def admin_allowed(email: str, settings) -> bool:
    allowed = admin_emails(settings)
    return not allowed or email.lower() in allowed


def check_new_admin(email: str, admin_count: int, settings):
    """Chỉ cho tạo admin khi email nằm trong ADMIN_EMAILS (nếu có khai báo) và chưa đủ MAX_ADMINS."""
    if not admin_allowed(email, settings):
        raise HTTPException(403, "Email này không nằm trong danh sách quản trị (ADMIN_EMAILS).")
    if admin_count >= MAX_ADMINS:
        raise HTTPException(409, f"Đã đủ {MAX_ADMINS} tài khoản quản trị.")


class AccountLimits:
    def __init__(self):
        self._recent = deque()
        self._lock = Lock()

    def check(self, address):
        now = monotonic()
        with self._lock:
            while self._recent and self._recent[0][0] <= now - 300:
                self._recent.popleft()
            if len(self._recent) >= 200 or sum(ip == address for _, ip in self._recent) >= 20:
                raise HTTPException(429, "Quá nhiều lượt thử. Vui lòng chờ vài phút.")
            self._recent.append((now, address))


def password_hash(password: str, salt: bytes | None = None) -> str:
    salt = salt or token_bytes(16)
    key = scrypt(password.encode(), salt=salt, n=32768, r=8, p=1, maxmem=64 * 1024 * 1024, dklen=32)
    return f"{salt.hex()}:{key.hex()}"


def check_password(password, stored):
    salt = bytes.fromhex(stored.split(":")[0])
    return compare_digest(stored, password_hash(password, salt))


def add_account(db, credentials, role="visitor"):
    # Bảng SQLite cũ chưa có cột họ tên; họ tên chỉ lưu khi chạy MongoDB.
    account = Account(id=uuid4().hex, email=credentials.email, password_hash=password_hash(credentials.password), role=role)
    db.add(account)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Email đã đăng ký.") from exc
    return account


def check_write(request: Request):
    # A cross-site HTML form cannot supply this header. The app uses a same-origin proxy.
    if (request.headers.get("X-Museum-Action") != "1"
            or request.headers.get("Sec-Fetch-Site") in {"cross-site", "same-site"}):
        raise HTTPException(403, "Thiếu xác nhận yêu cầu từ ứng dụng.")


def _digest(token):
    return sha256(token.encode()).hexdigest()


def _public(account):
    return {"id": account.id, "email": account.email, "role": account.role,
            "display_name": getattr(account, "display_name", "") or ""}


def _effective(account, request, db=None):
    """Admin có email ngoài ADMIN_EMAILS bị hạ thành khách tham quan cho phiên này (không sửa dữ liệu gốc)."""
    if account.role == "admin" and not admin_allowed(account.email, request.app.state.settings):
        if db is not None:
            db.expunge(account)
        account.role = "visitor"
    return account


def active_account(request: Request, db: Session = Depends(get_runtime_session)):
    token = request.cookies.get(COOKIE)
    if token and len(token) <= 128:
        digest = _digest(token)
        if getattr(request.app.state, 'mongo', None) is not None:
            account = request.app.state.mongo.session_account(digest)
            if account:
                return _effective(account, request)
            raise HTTPException(401, 'Vui lòng đăng nhập.')
        account = db.scalar(select(Account).join(AccountSession).where(
            AccountSession.digest == digest, AccountSession.expires_at > int(time())))
        if account:
            return _effective(account, request, db)
    raise HTTPException(401, "Vui lòng đăng nhập.")


def admin_account(account: Account = Depends(active_account)):
    if account.role != "admin":
        raise HTTPException(403, "Chức năng dành cho quản trị viên.")
    return account


def _session(request, response, db, account):
    token = token_urlsafe(32)
    now = int(time())
    old = request.cookies.get(COOKIE)
    mongo = getattr(request.app.state, 'mongo', None)
    if mongo is not None:
        if old:
            mongo.db.sessions.delete_one({'_id': _digest(old)})
        mongo.db.sessions.insert_one({'_id': _digest(token), 'account_id': account.id,
                                    'expires_at': datetime.fromtimestamp(now + SESSION_SECONDS, timezone.utc)})
        mongo.notify(account.id)
        response.headers['Cache-Control'] = 'no-store'
        response.set_cookie(COOKIE, token, max_age=SESSION_SECONDS, httponly=True,
                            samesite='strict', secure=request.app.state.settings.account_secure_cookies)
        return _public(account)
    if old:
        db.execute(delete(AccountSession).where(AccountSession.digest == _digest(old)))
    db.execute(delete(AccountSession).where(AccountSession.expires_at <= now))
    db.add(AccountSession(digest=_digest(token), account_id=account.id, expires_at=now+SESSION_SECONDS))
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(COOKIE, token, max_age=SESSION_SECONDS, httponly=True,
                        samesite="strict", secure=request.app.state.settings.account_secure_cookies)
    return _public(account)


@router.post("/register", status_code=201, dependencies=[Depends(check_write)])
def register(body: Registration, request: Request, response: Response, db: Session = Depends(get_runtime_session)):
    request.app.state.account_limits.check(request.client.host if request.client else "local")
    mongo = getattr(request.app.state, 'mongo', None)
    account = mongo.add_account(body, password_hash(body.password)) if mongo is not None else add_account(db, body)
    return _session(request, response, db, account)


@router.post("/login", dependencies=[Depends(check_write)])
def login(body: Credentials, request: Request, response: Response, db: Session = Depends(get_runtime_session)):
    request.app.state.account_limits.check(request.client.host if request.client else "local")
    mongo = getattr(request.app.state, 'mongo', None)
    if mongo is not None:
        from ..database.mongo_operations import account_object
        doc = mongo.db.accounts.find_one({'email': body.email})
        account = account_object(doc) if doc else None
    else:
        account = db.scalar(select(Account).where(Account.email == body.email))
    stored = account.password_hash if account else "00" * 16 + ":" + "00" * 32
    if not check_password(body.password, stored) or account is None:
        raise HTTPException(401, "Email hoặc mật khẩu không đúng.")
    if getattr(account, 'disabled', False):
        raise HTTPException(403, 'Tài khoản đã bị khóa. Vui lòng liên hệ quản trị.')
    return _session(request, response, db, _effective(account, request, None if mongo is not None else db))


@router.post('/admin-setup', status_code=201, dependencies=[Depends(check_write)])
def admin_setup(body: AdminSetup, request: Request, response: Response, db: Session = Depends(get_runtime_session)):
    request.app.state.account_limits.check(request.client.host if request.client else 'local')
    store = getattr(request.app.state, 'mongo', None)
    if store is None or store.db.accounts.count_documents({'role': 'admin'}):
        raise HTTPException(403, 'Thiết lập admin đầu tiên không khả dụng.')
    check_new_admin(body.email, 0, request.app.state.settings)
    claimed = store.db.admin_setup_tokens.find_one_and_update({'_id': _digest(body.token), 'used': False,
        'expires_at': {'$gt': datetime.now(timezone.utc)}}, {'$set': {'used': True}})
    if claimed is None:
        raise HTTPException(403, 'Link thiết lập không hợp lệ, đã dùng hoặc đã hết hạn.')
    try:
        account = store.add_account(body, password_hash(body.password), role='admin')
    except HTTPException:
        store.db.admin_setup_tokens.update_one({'_id': claimed['_id']}, {'$set': {'used': False}})
        raise
    return _session(request, response, db, account)


@router.get("/me")
def me(response: Response, account: Account = Depends(active_account)):
    response.headers["Cache-Control"] = "no-store"
    return _public(account)


@router.post("/password", dependencies=[Depends(check_write)])
def change_password(
    body: PasswordChange,
    request: Request,
    response: Response,
    account: Account = Depends(active_account),
    db: Session = Depends(get_runtime_session),
):
    request.app.state.account_limits.check(request.client.host if request.client else "local")
    if not check_password(body.current_password, account.password_hash):
        raise HTTPException(401, "Mật khẩu hiện tại không đúng.")
    if body.new_password == body.current_password:
        raise HTTPException(400, "Mật khẩu mới cần khác mật khẩu hiện tại.")
    new_hash = password_hash(body.new_password)
    mongo = getattr(request.app.state, "mongo", None)
    if mongo is not None:
        mongo.db.accounts.update_one({"_id": account.id}, {"$set": {"password_hash": new_hash}})
        mongo.db.sessions.delete_many({"account_id": account.id})
    else:
        row = db.get(Account, account.id)
        if row is None:
            raise HTTPException(404, "Không tìm thấy tài khoản.")
        row.password_hash = new_hash
        db.execute(delete(AccountSession).where(AccountSession.account_id == account.id))
        db.commit()
    account.password_hash = new_hash
    return _session(request, response, db, account)


@router.post("/logout", status_code=204, dependencies=[Depends(check_write)])
def logout(request: Request, response: Response, db: Session = Depends(get_runtime_session)):
    token = request.cookies.get(COOKIE)
    if token:
        mongo = getattr(request.app.state, 'mongo', None)
        if mongo is not None:
            mongo.db.sessions.delete_one({'_id': _digest(token)})
        else:
            db.execute(delete(AccountSession).where(AccountSession.digest == _digest(token)))
            db.commit()
    response.delete_cookie(COOKIE, httponly=True, samesite="strict",
                           secure=request.app.state.settings.account_secure_cookies)


def access_state(request, db):
    from .tickets import today
    try:
        account = active_account(request, db)
    except HTTPException as exc:
        if exc.status_code not in (401, 403):
            raise
        return {'allowed': False, 'account': None, 'reason': 'account_disabled' if exc.status_code == 403 else 'login_required'}
    if account.role == 'admin':
        mongo = getattr(request.app.state, 'mongo', None)
        wallet = mongo.wallet.state(account.id) if mongo is not None else {}
        return {**wallet, 'allowed': True, 'account': _public(account), 'reason': 'admin'}
    visit = today().isoformat()
    mongo = getattr(request.app.state, 'mongo', None)
    if mongo is not None:
        return {**mongo.wallet.state(account.id), 'account': _public(account)}
    else:
        from ..database.visitor_models import Ticket
        ticket_id = db.scalar(select(Ticket.id).where(Ticket.account_id == account.id,
            Ticket.visit_date == visit, Ticket.status.in_(('paid', 'used'))).limit(1))
    return {'allowed': bool(ticket_id), 'account': _public(account),
            'reason': 'valid_ticket' if ticket_id else 'ticket_required', 'ticket_id': ticket_id, 'visit_date': visit}


@router.get('/access')
def access(request: Request, response: Response, db: Session = Depends(get_runtime_session)):
    response.headers['Cache-Control'] = 'no-store'
    return access_state(request, db)
