"""Conexão com o PostgreSQL. Sem DATABASE_URL, sobe o PostgreSQL embutido (só em desenvolvimento)."""
import secrets
import subprocess
import tempfile
import time
from contextlib import contextmanager
from functools import lru_cache, partial
from types import SimpleNamespace
from pathlib import Path
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from ..config import get_settings

_embedded = None


def _normalize(url: str) -> str:
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


@lru_cache
def database_url() -> str:
    global _embedded
    s = get_settings()
    if s.database_url:
        return _normalize(s.database_url)
    if s.production:
        raise RuntimeError("DATABASE_URL é obrigatória em produção.")
    try:
        import pgserver
    except ImportError as e:
        raise RuntimeError("Defina DATABASE_URL ou instale o extra de desenvolvimento: pip install -e .[dev]") from e
    data = s.aae_home / "pgdata"
    data.parent.mkdir(parents=True, exist_ok=True)
    # Os programas do PostgreSQL escrevem o caminho na codificação do Windows: uma pasta com acento quebrava a leitura
    pgserver._commands.tempfile = SimpleNamespace(TemporaryFile=partial(tempfile.TemporaryFile, errors="replace"))
    if s.aae_desktop:
        _reopen(data)
    # Depois de uma queda de energia o PostgreSQL leva até um minuto para se recuperar, mais que a espera do pgserver
    end = time.monotonic() + 90
    while True:
        try:
            _embedded = pgserver.get_server(data, cleanup_mode="stop")
            break
        except (subprocess.TimeoutExpired, AssertionError, UnicodeDecodeError):
            pgserver.PostgresServer._instances.pop(data.expanduser().resolve(), None)  # senão a próxima chamada devolve a tentativa que falhou
            if time.monotonic() > end:
                raise
            time.sleep(2)
    uri = _embedded.get_uri()
    return _normalize(_protect(data, uri) if s.aae_desktop else uri)


def _hba(data: Path, method: str) -> None:
    (data / "pg_hba.conf").write_text("".join(f"host {db} all {ip} {method}\n" for db in ("all", "replication") for ip in ("127.0.0.1/32", "::1/128")), "ascii")


def _reopen(data: Path) -> None:
    """Se o arquivo da senha sumiu, volta ao estado inicial para gerar outra. Só quem já lê a pasta do usuário chega aqui."""
    if (data / "PG_VERSION").exists() and not (data.parent / "banco.chave").exists():
        _hba(data, "trust")


def _protect(data: Path, uri: str) -> str:
    """O banco nasce sem senha e atenderia qualquer usuário deste Windows. Aqui ele passa a exigir uma senha própria."""
    import psycopg
    f = data.parent / "banco.chave"
    if not f.exists():
        f.write_text(secrets.token_urlsafe(32), "ascii")
    key = f.read_text("ascii").strip()
    if "trust" in (data / "pg_hba.conf").read_text("utf-8", errors="replace"):
        with psycopg.connect(uri, autocommit=True) as c:
            c.execute(psycopg.sql.SQL("ALTER USER postgres PASSWORD {}").format(psycopg.sql.Literal(key)))
            _hba(data, "scram-sha-256")
            c.execute("SELECT pg_reload_conf()")
    return uri.replace("postgres:@", f"postgres:{key}@", 1)


@lru_cache
def engine():
    return create_engine(database_url(), pool_size=15, max_overflow=15, pool_pre_ping=True)


@lru_cache
def _maker():
    return sessionmaker(engine(), expire_on_commit=False)


def new_session() -> Session:
    return _maker()()


@contextmanager
def session_scope():
    db = new_session()
    try:
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def get_db():
    """Dependência do FastAPI: uma transação por requisição."""
    with session_scope() as db:
        yield db


# scope="function": confirma a transação antes de enviar a resposta
DB = Annotated[Session, Depends(get_db, scope="function")]


def raw_dsn() -> str:
    return database_url().replace("postgresql+psycopg://", "postgresql://")
