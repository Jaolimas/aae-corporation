"""Programa instalado: entrada pela conta do Claude Code e agentes usando a conta de quem abriu o programa."""
import os
import subprocess
import sys
import time
import uuid
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select, update

from aae import worker
from aae.ai import claude_code, providers, routing
from aae.config import get_settings
from aae.db.models import AiModel, AuditLog, ModelUsage, Task, User
from aae.db.session import session_scope
from aae.security import auth
from test_ai import new_task, state

KEY = "chave-de-abertura"


@pytest.fixture
def desktop(app, monkeypatch):
    for k, v in {"aae_desktop": True, "aae_launch_key": KEY}.items():
        monkeypatch.setattr(get_settings(), k, v)
    monkeypatch.setattr(claude_code, "command", lambda: [sys.executable, str(Path(__file__).with_name("fake_claude.py"))])
    monkeypatch.setattr(claude_code, "_cache", (0.0, {}))
    auth.login_limiter._hits.clear()
    with session_scope() as db:
        db.execute(update(Task).where(Task.status == "queued").values(status="cancelled"))
        routing.seed(db)
    yield monkeypatch
    with session_scope() as db:
        db.execute(delete(AiModel).where(AiModel.provider_id == "claude_code"))


def test_only_the_program_opens_the_door(desktop, app):
    c = TestClient(app, headers={"x-aae": "1"})
    assert c.get("/api/auth/status").json()["desktop"] is True
    for path in ("/api/auth/local", "/api/auth/local/status", "/api/auth/local/connect"):
        assert c.post(path, json={"key": "errada"}).status_code == 403
        assert TestClient(app).post(path, json={"key": KEY}).status_code == 403, "formulário de outro site"
    assert c.post("/api/auth/login", json={"email": "a@example.com", "password": "x" * 12}).status_code == 409
    assert c.post("/api/auth/setup", json={"email": "a@example.com", "name": "Ana", "password": "x" * 12}).status_code == 409
    desktop.setattr(get_settings(), "aae_launch_key", "")
    assert c.post("/api/auth/local", json={"key": ""}).status_code == 403, "sem chave definida ninguém entra"
    desktop.setattr(get_settings(), "aae_desktop", False)
    assert c.post("/api/auth/local", json={"key": KEY}).status_code == 404, "o servidor compartilhado não tem esta entrada"
    assert not providers.configured("claude_code")


def test_account_enters_and_change_of_account_is_explicit(desktop, app, admin):
    c, mail = TestClient(app, headers={"x-aae": "1"}), f"dona-{uuid.uuid4().hex[:6]}@example.com"
    desktop.setenv("FAKE_CLAUDE", "off")
    assert c.post("/api/auth/local", json={"key": KEY}).status_code == 403
    desktop.setenv("FAKE_CLAUDE", "ok")
    desktop.setenv("FAKE_CLAUDE_EMAIL", mail.upper())
    assert c.post("/api/auth/local", json={"key": KEY}).status_code == 409, "outra conta não entra sozinha"
    with session_scope() as db:
        owner = db.scalar(select(User).where(User.role_id == "admin", User.active).order_by(User.created_at).limit(1))
        uid, old = owner.id, owner.email
    try:
        r = c.post("/api/auth/local", json={"key": KEY, "adopt": True})
        assert r.status_code == 200 and r.json()["email"] == mail and r.json()["id"] == str(uid) and r.json()["desktop"] is True
        assert c.get("/api/auth/me").status_code == 200 and c.post("/api/auth/local", json={"key": KEY}).status_code == 200
        with session_scope() as db:
            log = db.scalar(select(AuditLog).where(AuditLog.action == "auth.account_changed").order_by(AuditLog.id.desc()).limit(1))
            assert log.detail["before"] == old and log.detail["after"] == mail
        s = c.get("/api/settings").json()
        assert [p["id"] for p in s["providers"]] == ["claude_code"] and {m["model"] for m in s["models"]} == {"haiku", "sonnet", "opus"} and s["providers"][0]["configured"]
        assert c.post("/api/settings/providers/claude_code/test").json()["ok"] is True
        assert c.post("/api/users", json={"email": "x@example.com", "name": "Xis", "password": "x" * 12, "role_id": "director"}).status_code == 409
    finally:
        with session_scope() as db:
            db.get(User, uid).email = old


def test_agent_works_with_the_account(desktop, project):
    tid = new_task(project)
    worker.drain()
    t = state(tid)
    assert t.status == "completed", t.status_reason
    with session_scope() as db:
        u = db.scalars(select(ModelUsage).where(ModelUsage.task_id == tid)).all()
        assert len(u) == 2 and all(x.provider_id == "claude_code" and x.cost_usd == 0 and x.input_tokens == 100 for x in u), "o uso da assinatura não vira gasto"


@pytest.mark.parametrize("mode,words", [("limit", "limite de uso da sua conta"), ("crash", "encerrou antes"), ("bad", "fora do formato")])
def test_failures_are_explained_and_leave_nothing_running(desktop, mode, words):
    desktop.setenv("FAKE_CLAUDE", mode)
    c = providers.start("claude_code", "haiku", system="s", user="u", tools=[], schema={"type": "object"}, max_tokens=1000)
    with pytest.raises(providers.ProviderError, match=words):
        c.step()
    assert c.p.poll() is not None and not Path(c.dir).exists()


def test_api_key_account_keeps_the_real_cost(desktop):
    c = providers.start("claude_code", "haiku", system="s", user="u", tools=[{"name": "project_read", "description": "lê", "schema": {"type": "object"}}], schema={"type": "object"}, max_tokens=1000)
    c.subscription = False
    a = c.step()
    b = c.step([(a.calls[0].id, "ok", False)])
    assert a.cost_usd == b.cost_usd == 0.5 and b.text and c.p.poll() is not None


def test_missing_program_says_what_to_do(desktop):
    desktop.setattr(claude_code, "command", lambda: None)
    assert claude_code.status(fresh=True)["installed"] is False
    with pytest.raises(providers.ProviderError, match="claude.com/claude-code"):
        providers.start("claude_code", "haiku", system="s", user="u", tools=[], schema={}, max_tokens=1000)


def test_first_start_in_a_folder_with_accents_locks_the_database(tmp_path):
    """A pasta de quem se chama João tem acento, e o banco não pode ficar aberto aos outros usuários do computador."""
    home = tmp_path / "João Ação"
    code = """
import psycopg
from aae.db import session
url = session.database_url().replace("+psycopg", "")
assert psycopg.connect(url).execute("select 1").fetchone() == (1,)
try:
    psycopg.connect(url.split("://")[0] + "://postgres:@" + url.split("@")[1])
except psycopg.OperationalError:
    print("PROTEGIDO")
"""
    env = {k: v for k, v in os.environ.items() if not k.startswith("AAE_") and k != "DATABASE_URL"} | {"AAE_DESKTOP": "true", "AAE_HOME": str(home), "DATABASE_URL": ""}
    for _ in range(2):  # na segunda abertura a senha já existe
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", code], capture_output=True, env=env, timeout=120)
        assert b"PROTEGIDO" in r.stdout, r.stderr[-1500:]
    (home / "banco.chave").unlink()
    assert b"PROTEGIDO" in subprocess.run([sys.executable, "-X", "utf8", "-c", code], capture_output=True, env=env, timeout=120).stdout


def test_restore_keeps_the_current_data_and_survives_a_bad_file(tmp_path):
    home = tmp_path / "João"
    env = {k: v for k, v in os.environ.items() if not k.startswith("AAE_") and k != "DATABASE_URL"} | {"AAE_HOME": str(home), "PYTHONUTF8": "1"}
    py = lambda *a: subprocess.run([sys.executable, *a], capture_output=True, env=env, timeout=170, encoding="utf-8")
    start = "from pathlib import Path; from aae import desktop, ops; desktop._configure(desktop._data_dir()); from aae.bootstrap import prepare; from aae.db import session; from aae.db.models import Client; from sqlalchemy import select\n"
    r = py("-c", start + "prepare()\nfrom aae.storage import store\nstore().put('p/a.txt', b'original')\nwith session.session_scope() as db: db.add(Client(name='Antes'))\nprint(ops.run_backup()['name'])\nwith session.session_scope() as db: db.add(Client(name='Depois'))\nstore().put('p/b.txt', b'novo')")
    name = r.stdout.strip().split("\n")[-1]
    assert name.endswith(".zip"), r.stderr[-1500:]
    bad = home / "backups" / "aae-ruim.zip"
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("database.sql", "ISTO NÃO É SQL;")
    names = start + "with session.session_scope() as db: print(sorted(db.scalars(select(Client.name))))"
    assert py("-m", "aae.cli", "desktop-restore", str(bad)).returncode == 1 and "['Antes', 'Depois']" in py("-c", names).stdout
    assert not [*home.glob("anterior-*"), *home.glob("restauracao-*")], "a tentativa que falhou não deixa sobras"
    r = py("-m", "aae.cli", "desktop-restore", str(home / "backups" / name))
    assert r.returncode == 0, r.stdout + r.stderr[-1500:]
    assert "['Antes']" in py("-c", names).stdout and (home / "projetos/p/a.txt").read_bytes() == b"original" and not (home / "projetos/p/b.txt").exists()
    assert (next(home.glob("anterior-*")) / "projetos/p/b.txt").read_bytes() == b"novo", "os dados de antes continuam guardados"


def test_sign_in_shows_the_official_page_and_never_uses_an_api_key(desktop, monkeypatch, tmp_path):
    fake = tmp_path / "login.py"
    fake.write_text("import os,sys,time\nassert sys.argv[1:]==['auth','login','--claudeai'] and 'ANTHROPIC_API_KEY' not in os.environ\nprint('https://golpe.example/x ')\nprint('Abra https://claude.ai/oauth/authorize?code=1 ',flush=True)\ntime.sleep(30)", "utf-8")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "chave-esquecida")
    monkeypatch.setattr(claude_code, "command", lambda: [sys.executable, str(fake)])
    claude_code.sign_in()
    p, end = claude_code._login["process"], time.monotonic() + 15
    while not claude_code.sign_in_link() and time.monotonic() < end:
        time.sleep(0.05)
    assert claude_code.sign_in_link() == "https://claude.ai/oauth/authorize?code=1"
    claude_code.cancel_sign_in()
    assert p.wait(5) is not None and claude_code.sign_in_link() is None


def test_finds_the_newest_claude_from_the_desktop_app(monkeypatch, tmp_path):
    for v in ("2.1.9", "2.1.30"):
        (tmp_path / "Claude/claude-code" / v).mkdir(parents=True)
        (tmp_path / "Claude/claude-code" / v / "claude.exe").write_bytes(b"")
    monkeypatch.setenv("APPDATA", str(tmp_path)); monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert "2.1.30" in claude_code._bundled()[0]
