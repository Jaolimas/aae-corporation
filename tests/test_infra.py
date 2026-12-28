import json
import threading
import time
import uuid

import psycopg
import pytest
from sqlalchemy import select

from aae import ops, storage
from aae.config import get_settings
from aae.db.models import Project
from aae.db.session import raw_dsn, session_scope
from aae.nexus import events


def test_backup_and_restore_round_trip(admin, project, monkeypatch, tmp_path):
    admin.post(f"/api/projects/{project['id']}/assets", files={"file": ("nota.txt", b"conteudo importante")}, data={"folder": "documents"})
    b = admin.post("/api/settings/backups")
    assert b.status_code == 201, b.text
    path = ops.backup_dir() / b.json()["name"]
    name = f"aae_restore_{uuid.uuid4().hex[:8]}"
    base, _, query = raw_dsn().partition("?")
    target = base.rsplit("/", 1)[0] + f"/{name}" + (f"?{query}" if query else "")
    with psycopg.connect(raw_dsn(), autocommit=True) as c:
        c.execute(f'CREATE DATABASE "{name}"')
    try:
        monkeypatch.setattr(storage, "store", lambda s=storage.LocalStore(tmp_path): s)
        ops.restore(path, target)
        with psycopg.connect(target) as c:
            assert c.execute("SELECT name FROM projects WHERE id=%s", [project["id"]]).fetchone() == ("Casa de teste",)
            assert c.execute("SELECT count(*) FROM agents").fetchone()[0] == 47
            with pytest.raises(psycopg.Error):
                c.execute("DELETE FROM audit_logs")
        assert (tmp_path / project["id"] / "documents" / "nota.v1.txt").read_bytes() == b"conteudo importante"
        with pytest.raises(ops.BackupError, match="não está vazio"):
            ops.restore(path, target)
    finally:
        with psycopg.connect(raw_dsn(), autocommit=True) as c:
            c.execute(f'DROP DATABASE "{name}" WITH (FORCE)')


def _collect(fn):
    got, stop = [], threading.Event()
    th = threading.Thread(target=events.listen, args=(got.append, stop), daemon=True)
    th.start()
    time.sleep(0.8)
    fn()
    for _ in range(40):
        if got:
            break
        time.sleep(0.1)
    stop.set()
    th.join(5)
    return got


def _emit():
    with session_scope() as db:
        events.emit(db, "teste", uuid.UUID(int=1), n=1)
    try:
        with session_scope() as db:
            events.emit(db, "nao-deve-sair")
            raise RuntimeError
    except RuntimeError:
        pass


def test_events_through_postgres(app):
    assert [e["type"] for e in _collect(_emit)] == ["teste"]


def test_events_through_redis(app, monkeypatch):
    """Emulador em processo: confere publicação só após a confirmação e a leitura do canal."""
    import fakeredis
    monkeypatch.setattr(get_settings(), "redis_url", "redis://emulado")
    monkeypatch.setattr(events, "_redis", fakeredis.FakeRedis())
    assert [e["type"] for e in _collect(_emit)] == ["teste"]


def test_s3_storage(app, project, monkeypatch):
    import boto3
    from moto import mock_aws
    for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(k, "teste")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    with mock_aws():
        boto3.client("s3").create_bucket(Bucket="aae")
        s3 = storage.S3Store("aae", None)
        monkeypatch.setattr(storage, "store", lambda: s3)
        with session_scope() as db:
            a = storage.save_asset(db, uuid.UUID(project["id"]), "documents", "s3.txt", b"na nuvem")
            assert s3.get(a.storage_key) == b"na nuvem" and s3.exists(a.storage_key) and not s3.exists("nada") and list(s3.keys()) == [a.storage_key]


def test_live_updates_reach_the_browser(app, admin, project):
    from fastapi.testclient import TestClient
    with TestClient(app, cookies=admin.cookies).websocket_connect("/api/ws", headers={"origin": "http://localhost:3000"}) as s:
        time.sleep(1.2)
        admin.post(f"/api/projects/{project['id']}/requests", json={"text": "Estudar a insolação do terreno"})
        e = s.receive_json()
        assert e["type"] == "task.created" and e["project_id"] == project["id"]


def test_demo_is_labelled_and_idempotent(app, admin):
    from aae.demo import seed
    assert "criado" in seed() and "já existe" in seed()
    with session_scope() as db:
        p = db.scalar(select(Project).where(Project.code == "DEMO-001"))
        assert "Demonstração" in p.name and "demonstração" in p.client.name


def test_logs_are_structured():
    import logging
    from aae.logs import JsonFormatter
    r = logging.LogRecord("aae.x", logging.INFO, "", 0, "olá", (), None)
    r.request_id = "abc"
    d = json.loads(JsonFormatter().format(r))
    assert d["message"] == "olá" and d["request_id"] == "abc" and d["level"] == "info"


def test_health_dashboard_and_operations(admin, project):
    assert admin.get("/api/operations").json()["health"]["database"]["ok"]
    d = admin.get("/api/dashboard").json()
    assert d["projects_total"] >= 1 and d["ai_ready"] is False
    assert admin.get("/api/company").json()["total"] == 47
    assert len(admin.get("/api/skills").json()["skills"]) == 176 and admin.get("/api/skills/luxury-architectural-experience").json()["agents"][0]["id"] == "VIS-04"
    assert admin.get("/api/agents/VIS-04").json()["skills"] and len(admin.get("/api/workflows").json()) == 8


def test_backup_timeout_hides_the_password(monkeypatch):
    def slow(cmd, **kw):
        raise ops.subprocess.TimeoutExpired(cmd, 1)
    monkeypatch.setattr(ops.subprocess, "run", slow)
    with pytest.raises(ops.BackupError) as e:
        ops.run_backup()
    assert "postgresql://" not in str(e.value) and e.value.__cause__ is None


def test_operations_opens_before_the_first_file(admin, monkeypatch, tmp_path):
    monkeypatch.setattr(get_settings(), "storage_root", tmp_path / "ainda-nao-existe")
    assert admin.get("/api/operations").status_code == 200
