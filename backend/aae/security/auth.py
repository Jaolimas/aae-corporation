import hashlib
import secrets
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, HTTPException, Request
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db.models import User, UserSession
from ..db.session import DB
from .access import can

COOKIE = "aae_session"
_hasher = PasswordHasher()
_DUMMY = _hasher.hash(secrets.token_hex(16))


def hash_password(pw: str) -> str:
    if not 12 <= len(pw) <= 200:
        raise HTTPException(422, "A senha precisa ter de 12 a 200 caracteres.")
    return _hasher.hash(pw)


def verify_password(stored: str | None, pw: str) -> bool:
    try:
        return _hasher.verify(stored or _DUMMY, pw) and stored is not None
    except (VerificationError, InvalidHashError):
        return False


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def open_session(db: Session, user: User) -> str:
    db.execute(delete(UserSession).where(UserSession.expires_at < datetime.now(timezone.utc)))
    token = secrets.token_urlsafe(32)
    db.add(UserSession(token_hash=digest(token), user_id=user.id,
                       expires_at=datetime.now(timezone.utc) + timedelta(hours=get_settings().session_hours)))
    return token


def close_session(db: Session, token: str) -> None:
    db.execute(delete(UserSession).where(UserSession.token_hash == digest(token)))


def user_from_token(db: Session, token: str | None) -> User | None:
    if not token:
        return None
    return db.scalar(select(User).join(UserSession, UserSession.user_id == User.id).where(
        UserSession.token_hash == digest(token), UserSession.expires_at > datetime.now(timezone.utc), User.active))


def current_user(request: Request, db: DB) -> User:
    user = user_from_token(db, request.cookies.get(COOKIE))
    if not user:
        raise HTTPException(401, "Entre para continuar.")
    return user


def require(permission: str):
    def dep(user: User = Depends(current_user)) -> User:
        if not can(user, permission):
            raise HTTPException(403, "Seu perfil não permite esta ação.")
        return user
    return dep


class RateLimiter:
    """Janela deslizante em memória, por processo."""

    def __init__(self, limit: int, seconds: int):
        self.limit, self.seconds = limit, seconds
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            q = self._hits[key]
            while q and q[0] < now - self.seconds:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(now)
            if len(self._hits) > 10000:
                self._hits = defaultdict(deque, {k: v for k, v in self._hits.items() if v and v[-1] > now - self.seconds})
            return True


login_limiter = RateLimiter(8, 300)
login_host_limiter = RateLimiter(60, 300)  # a mesma origem testando muitas contas
write_limiter = RateLimiter(240, 60)
