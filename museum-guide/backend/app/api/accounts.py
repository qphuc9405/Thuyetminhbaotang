"""Local Visitor accounts, opaque sessions and Admin authorization."""
from collections import deque
from hashlib import scrypt, sha256
from hmac import compare_digest
from secrets import token_bytes, token_urlsafe
from threading import Lock
from time import monotonic, time
from uuid import uuid4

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
    return {"id": account.id, "email": account.email, "role": account.role}


def active_account(request: Request, db: Session = Depends(get_runtime_session)):
    token = request.cookies.get(COOKIE)
    if token and len(token) <= 128:
        digest = _digest(token)
        account = db.scalar(select(Account).join(AccountSession).where(
            AccountSession.digest == digest, AccountSession.expires_at > int(time())))
        if account:
            return account
    raise HTTPException(401, "Vui lòng đăng nhập.")


def admin_account(account: Account = Depends(active_account)):
    if account.role != "admin":
        raise HTTPException(403, "Chức năng dành cho quản trị viên.")
    return account


def _session(request, response, db, account):
    token = token_urlsafe(32)
    now = int(time())
    old = request.cookies.get(COOKIE)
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
def register(body: Credentials, request: Request, response: Response, db: Session = Depends(get_runtime_session)):
    request.app.state.account_limits.check(request.client.host if request.client else "local")
    return _session(request, response, db, add_account(db, body))


@router.post("/login", dependencies=[Depends(check_write)])
def login(body: Credentials, request: Request, response: Response, db: Session = Depends(get_runtime_session)):
    request.app.state.account_limits.check(request.client.host if request.client else "local")
    account = db.scalar(select(Account).where(Account.email == body.email))
    stored = account.password_hash if account else "00" * 16 + ":" + "00" * 32
    if not check_password(body.password, stored) or account is None:
        raise HTTPException(401, "Email hoặc mật khẩu không đúng.")
    return _session(request, response, db, account)


@router.get("/me")
def me(response: Response, account: Account = Depends(active_account)):
    response.headers["Cache-Control"] = "no-store"
    return _public(account)


@router.post("/logout", status_code=204, dependencies=[Depends(check_write)])
def logout(request: Request, response: Response, db: Session = Depends(get_runtime_session)):
    token = request.cookies.get(COOKIE)
    if token:
        db.execute(delete(AccountSession).where(AccountSession.digest == _digest(token)))
        db.commit()
    response.delete_cookie(COOKIE, httponly=True, samesite="strict",
                           secure=request.app.state.settings.account_secure_cookies)
