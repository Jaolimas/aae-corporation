"""Banco PostgreSQL real, criado do zero a cada execução, e armazenamento em pasta temporária."""
import os
import shutil
import tempfile
import uuid
from pathlib import Path

import psycopg
import pytest

_tmp = Path(tempfile.mkdtemp(prefix="aae-test-"))
_admin = os.environ.get("AAE_TEST_DATABASE_URL")
if not _admin:
    import pgserver
    _home = Path.home() / ".aae" / "pgtest"
    _home.parent.mkdir(parents=True, exist_ok=True)
    _server = pgserver.get_server(_home, cleanup_mode="stop")
    _admin = _server.get_uri()
_name = f"aae_test_{uuid.uuid4().hex[:10]}"
with psycopg.connect(_admin, autocommit=True) as c:
    c.execute(f'CREATE DATABASE "{_name}"')
_base, _, _query = _admin.partition("?")
for k in ("ANTHROPIC_API_KEY", "OPENAI_COMPAT_BASE_URL", "OLLAMA_BASE_URL", "REDIS_URL", "BACKUP_DIR", "EMBEDDING_MODEL", "S3_BUCKET"):
    os.environ[k] = ""
os.environ |= {"DATABASE_URL": _base.rsplit("/", 1)[0] + f"/{_name}" + (f"?{_query}" if _query else ""), "STORAGE_ROOT": str(_tmp / "storage"), "STORAGE_BACKEND": "local",
               "AAE_HOME": str(_tmp / "home"), "AAE_EMBEDDED_WORKER": "false", "AAE_ENV": "development", "AAE_ALLOWED_ORIGINS": "http://localhost:3000"}

from fastapi.testclient import TestClient  # noqa: E402

from aae.api.app import create_app  # noqa: E402
from aae.db.models import User  # noqa: E402
from aae.db.session import engine, session_scope  # noqa: E402
from aae.security import auth  # noqa: E402

PW = "senha-de-teste-123"


@pytest.fixture(scope="session")
def app():
    a = create_app()
    with TestClient(a):
        yield a
    engine().dispose()
    with psycopg.connect(_admin, autocommit=True) as c:
        c.execute(f'DROP DATABASE IF EXISTS "{_name}" WITH (FORCE)')
    shutil.rmtree(_tmp, ignore_errors=True)


@pytest.fixture(scope="session")
def login(app):
    """login('client') devolve um cliente HTTP autenticado com um usuário novo daquele perfil."""
    def go(role, registration=None):
        auth.login_limiter._hits.clear(); auth.login_host_limiter._hits.clear()
        email = f"{role}-{uuid.uuid4().hex[:8]}@example.com"
        with session_scope() as db:
            u = User(email=email, name=f"Teste {role}", role_id=role, password_hash=auth.hash_password(PW), professional_registration=registration)
            db.add(u)
            db.flush()
            uid = str(u.id)
        c = TestClient(app, headers={"x-aae": "1"})
        assert c.post("/api/auth/login", json={"email": email, "password": PW}).status_code == 200
        c.uid, c.email = uid, email
        return c
    return go


@pytest.fixture(autouse=True)
def _reset_limits():
    auth.write_limiter._hits.clear()


@pytest.fixture(scope="session")
def admin(login):
    return login("admin")


@pytest.fixture(scope="session")
def director(login):
    return login("director", None)


@pytest.fixture(scope="session")
def engineer(login):
    return login("licensed_professional", "CREA-TESTE-0001")


@pytest.fixture
def project(admin):
    cid = admin.post("/api/clients", json={"name": f"Cliente {uuid.uuid4().hex[:6]}"}).json()["id"]
    return admin.post("/api/projects", json={"name": "Casa de teste", "client_id": cid, "address": "Rua Reservada 10", "latitude": -23.5, "longitude": -46.6}).json()


def good_result(criteria):
    return {"summary": "Trabalho concluído com as informações disponíveis.", "deliverable": "## Conteúdo\n\nTexto do entregável com detalhes suficientes para a próxima etapa.",
            "assumptions": ["Premissa declarada"], "open_points": [], "blocking_questions": [], "confidence": "média", "sources": ["Briefing"],
            "criteria_check": [{"criterion": c, "met": True, "evidence": "Verificado no texto"} for c in criteria]}
