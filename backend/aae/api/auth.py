import hmac
import re
import secrets
import uuid

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import Field, field_validator
from sqlalchemy import delete, func, select

from .. import audit
from ..ai import claude_code
from ..ai.providers import ProviderError
from ..config import get_settings
from ..db.models import User, UserSession
from ..db.session import DB
from ..security.access import PERMISSIONS, ROLES, permissions_of
from ..security.auth import COOKIE, close_session, digest, hash_password, login_host_limiter, login_limiter, open_session, verify_password
from .common import Body, Can, Me, row

r = APIRouter(tags=["Acesso"])


class Email(Body):
    email: str = Field(max_length=254)

    @field_validator("email")
    @classmethod
    def ok(cls, v):
        v = v.lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+|[^@\s]+@localhost", v):
            raise ValueError("Informe um e-mail válido.")
        return v


def me_view(u: User) -> dict:
    return row(u, "id", "name", "email", "role_id", "professional_registration", role=u.role.name, permissions=sorted(permissions_of(u)), desktop=get_settings().aae_desktop)


def _enter(db, response: Response, user: User) -> dict:
    s = get_settings()
    response.set_cookie(COOKIE, open_session(db, user), max_age=s.session_hours * 3600, httponly=True, secure=s.production, samesite="lax", path="/")
    return me_view(user)


@r.get("/auth/status")
def status(db: DB):
    if get_settings().aae_desktop:
        return {"desktop": True, "setup_required": False, "token_required": False}
    first = not db.scalar(select(func.count()).select_from(User))
    return {"setup_required": first, "token_required": first and get_settings().production}


# --- Programa instalado: entra quem abriu o programa e está conectado no Claude Code ---------------------------------
class Launch(Body):
    key: str = Field(max_length=200)


class LocalLogin(Launch):
    adopt: bool = False


def _launched(key: str) -> None:
    """A chave nasce a cada abertura e só o programa a conhece: outra pessoa ou site no mesmo computador não entra."""
    s = get_settings()
    if not s.aae_desktop:
        raise HTTPException(404, "Disponível só no programa instalado.")
    if not s.aae_launch_key or not hmac.compare_digest(key.encode(), s.aae_launch_key.encode()):
        raise HTTPException(403, "Abra o AAE Corporation pelo ícone do programa.")


def _password_mode() -> None:
    if get_settings().aae_desktop:
        raise HTTPException(409, "Neste programa a entrada é feita pela conta do Claude Code.")


@r.post("/auth/local/status")
def local_status(b: Launch):
    _launched(b.key)
    return {k: v for k, v in claude_code.status().items() if k in ("installed", "connected", "email", "plan")} | {"link": claude_code.sign_in_link()}


@r.post("/auth/local/connect", status_code=202)
def local_connect(b: Launch):
    _launched(b.key)
    if not login_limiter.check("connect"):
        raise HTTPException(429, "Muitas tentativas. Aguarde alguns minutos.")
    try:
        claude_code.sign_in()
    except (ProviderError, OSError) as e:
        raise HTTPException(503, "Não foi possível abrir o Claude Code. Confira se ele está instalado.") from e
    return {"ok": True}


@r.post("/auth/local")
def local_login(b: LocalLogin, db: DB, response: Response):
    _launched(b.key)
    st = claude_code.status(fresh=True)
    if not st["connected"]:
        raise HTTPException(403, "Entre com a sua conta no Claude Code e tente de novo.")
    email = st["email"] or "conta-local@localhost"  # conectado por chave de API: não há e-mail
    db.execute(select(func.pg_advisory_xact_lock(4701)))
    u = db.scalar(select(User).where(User.email == email))
    owner = db.scalar(select(User).where(User.role_id == "admin", User.active).order_by(User.created_at).limit(1))
    if not u and not owner:
        u = User(email=email, name=re.sub(r"[._\-+]+", " ", email.split("@")[0]).strip().title() or "Responsável", role_id="admin", password_hash=hash_password(secrets.token_urlsafe(32)))
        db.add(u)
        db.flush()
        db.refresh(u)
        audit.record(db, "auth.setup", user=u)
    elif not u and b.adopt:
        u, old = owner, owner.email
        u.email = email
        audit.record(db, "auth.account_changed", user=u, before=old, after=email)
    elif not u:
        raise HTTPException(409, "Este estúdio foi criado com outra conta Claude.")
    if not u.active:
        raise HTTPException(403, "Este acesso está desativado.")
    audit.record(db, "auth.login", user=u)
    return _enter(db, response, u)


class Setup(Email):
    name: str = Field(min_length=2, max_length=120)
    password: str
    token: str = ""


@r.post("/auth/setup", status_code=201)
def setup(b: Setup, db: DB, request: Request, response: Response):
    s = get_settings()
    _password_mode()
    if not login_limiter.check(f"setup:{request.client.host}"):
        raise HTTPException(429, "Muitas tentativas. Aguarde alguns minutos.")
    if s.production and not (s.aae_setup_token and hmac.compare_digest(b.token.encode(), s.aae_setup_token.encode())):
        raise HTTPException(403, "Código de instalação incorreto. Ele está em AAE_SETUP_TOKEN, no servidor.")
    db.execute(select(func.pg_advisory_xact_lock(4701)))
    if db.scalar(select(func.count()).select_from(User)):
        raise HTTPException(409, "O administrador já foi criado.")
    u = User(email=b.email, name=b.name, password_hash=hash_password(b.password), role_id="admin")
    db.add(u)
    db.flush()
    db.refresh(u)
    audit.record(db, "auth.setup", user=u)
    return _enter(db, response, u)


class Login(Email):
    password: str = Field(max_length=200)


@r.post("/auth/login")
def login(b: Login, db: DB, request: Request, response: Response):
    _password_mode()
    if not login_host_limiter.check(request.client.host) or not login_limiter.check(f"{request.client.host}|{b.email}"):
        raise HTTPException(429, "Muitas tentativas. Aguarde cinco minutos.")
    u = db.scalar(select(User).where(User.email == b.email))
    if not verify_password(u.password_hash if u else None, b.password) or not u.active:
        audit.record(db, "auth.failed", target=b.email)
        db.commit()
        raise HTTPException(401, "E-mail ou senha incorretos.")
    audit.record(db, "auth.login", user=u)
    return _enter(db, response, u)


@r.post("/auth/logout", status_code=204)
def logout(db: DB, request: Request, response: Response):
    if t := request.cookies.get(COOKIE):
        close_session(db, t)
    response.delete_cookie(COOKIE, path="/")


@r.get("/auth/me")
def me(user: Me):
    return me_view(user)


class NewPassword(Body):
    current: str = Field(max_length=200)
    new: str


@r.post("/auth/password", status_code=204)
def password(b: NewPassword, user: Me, db: DB, request: Request, response: Response):
    _password_mode()
    if not login_limiter.check(f"pw|{user.id}"):
        raise HTTPException(429, "Muitas tentativas. Aguarde cinco minutos.")
    if not verify_password(user.password_hash, b.current):
        raise HTTPException(403, "A senha atual não confere.")
    user.password_hash = hash_password(b.new)
    db.execute(delete(UserSession).where(UserSession.user_id == user.id))
    audit.record(db, "auth.password_changed", user=user)
    _enter(db, response, user)


# --- Usuários ----------------------------------------------------------------
Admin = Can("users.manage")


def user_view(u: User) -> dict:
    return row(u, "id", "name", "email", "role_id", "professional_registration", "active", "created_at", role=u.role.name)


@r.get("/users")
def users(db: DB, admin: Can("projects.manage")):
    return [user_view(u) for u in db.scalars(select(User).order_by(User.name))]


@r.get("/roles")
def roles(admin: Admin):
    return [{"id": k, "name": v[0], "description": v[1], "all_projects": v[2], "permissions": [t for c, t in PERMISSIONS.items() if c in v[3]]} for k, v in ROLES.items()]


class NewUser(Email):
    name: str = Field(min_length=2, max_length=120)
    password: str
    role_id: str
    professional_registration: str | None = Field(None, max_length=60)


def _role(rid):
    if rid not in ROLES:
        raise HTTPException(422, "Perfil desconhecido.")


@r.post("/users", status_code=201)
def create_user(b: NewUser, db: DB, admin: Admin):
    _password_mode()
    _role(b.role_id)
    if db.scalar(select(User.id).where(User.email == b.email)):
        raise HTTPException(409, "Já existe um usuário com este e-mail.")
    u = User(email=b.email, name=b.name, password_hash=hash_password(b.password), role_id=b.role_id, professional_registration=b.professional_registration or None)
    db.add(u)
    db.flush()
    db.refresh(u)
    audit.record(db, "user.created", user=admin, target=u.id, role=b.role_id)
    return user_view(u)


class EditUser(Body):
    name: str | None = Field(None, min_length=2, max_length=120)
    role_id: str | None = None
    professional_registration: str | None = Field(None, max_length=60)
    active: bool | None = None
    password: str | None = None


@r.patch("/users/{user_id}")
def edit_user(user_id: uuid.UUID, b: EditUser, db: DB, admin: Admin, request: Request):
    db.execute(select(func.pg_advisory_xact_lock(4702)))
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(404, "Usuário não encontrado.")
    d = b.model_dump(exclude_unset=True)
    if d.get("role_id"):
        _role(d["role_id"])
    loses = u.role_id == "admin" and u.active and (d.get("role_id", "admin") != "admin" or d.get("active") is False)
    if loses and db.scalar(select(func.count()).select_from(User).where(User.role_id == "admin", User.active)) <= 1:
        raise HTTPException(409, "O sistema precisa de ao menos um administrador ativo.")
    if pw := d.pop("password", None):
        u.password_hash = hash_password(pw)
    for k, v in d.items():
        if v is not None or k == "professional_registration":
            setattr(u, k, v or None if k == "professional_registration" else v)
    if pw or d.get("active") is False or "role_id" in d:
        db.execute(delete(UserSession).where(UserSession.user_id == u.id, UserSession.token_hash != digest(request.cookies.get(COOKIE, ""))))  # só a sessão que fez a mudança continua
    audit.record(db, "user.updated", user=admin, target=u.id, fields=sorted(d) + (["password"] if pw else []))
    db.flush()
    db.refresh(u)
    return user_view(u)


