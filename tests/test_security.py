import json
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError

from aae.config import get_settings
from aae.db.models import AuditLog, ProjectAsset, ProjectMemory
from aae.db.session import session_scope
from aae.nexus.tools import ToolContext, ToolError, run
from aae.registry import registry
from aae.storage import FileRejected, LocalStore, safe_name


def test_everything_requires_login(app):
    c = TestClient(app)
    public = {"/api/auth/status", "/api/health", "/api/auth/logout", "/api/auth/login", "/api/auth/setup",
              "/api/auth/local", "/api/auth/local/status", "/api/auth/local/connect"}  # exigem a chave de abertura do programa: test_desktop.py
    for path, ops in app.openapi()["paths"].items():
        if path in public:
            continue
        url = path
        for name in ("project_id", "aid", "did", "mid", "tid", "eid", "uid", "cid", "nid", "user_id"):
            url = url.replace("{" + name + "}", str(uuid.uuid4()))
        for m in ops:
            assert c.request(m, url, headers={"x-aae": "1"}, json={}).status_code == 401, (m, path)


def test_setup_closes_after_first_user(app, admin):
    c = TestClient(app, headers={"x-aae": "1"})
    assert c.post("/api/auth/setup", json={"email": "x@example.com", "name": "Intruso", "password": "outra-senha-longa"}).status_code == 409


def test_wrong_password_and_rate_limit(app, login):
    u, c = login("collaborator"), TestClient(app, headers={"x-aae": "1"})
    codes = [c.post("/api/auth/login", json={"email": u.email, "password": "errada"}).status_code for _ in range(9)]
    assert codes[0] == 401 and codes[-1] == 429


def test_cross_site_writes_are_refused(admin):
    assert admin.post("/api/clients", json={"name": "Ataque"}, headers={"x-aae": ""}).status_code == 403
    assert admin.post("/api/clients", json={"name": "Ataque"}, headers={"origin": "https://malicioso.example"}).status_code == 403


def test_client_projects_are_isolated(admin, login, project):
    pm, other = login("project_manager"), login("client")
    pid = project["id"]
    for path in ("", "/assets", "/documents", "/memory", "/budget", "/schedule", "/versions"):
        assert pm.get(f"/api/projects/{pid}{path}").status_code == 404
    assert pm.get("/api/projects").json() == [] and pm.get(f"/api/tasks?project_id={pid}").json() == []
    assert project["client_id"] not in {c["id"] for c in pm.get("/api/clients").json()}
    assert pm.post("/api/projects", json={"name": "Invasão", "client_id": project["client_id"]}).status_code == 422
    assert other.get(f"/api/projects/{pid}").status_code == 404


def test_address_is_restricted(admin, login, project):
    c, cl = login("collaborator"), login("client")
    for u in (c, cl):
        admin.post(f"/api/projects/{project['id']}/members", json={"user_id": u.uid})
    assert project["address"] == "Rua Reservada 10"
    seen = c.get(f"/api/projects/{project['id']}")
    assert "Reservada" not in seen.text and seen.json()["has_address"] is True
    assert "Reservada" not in cl.get(f"/api/projects/{project['id']}").text and "briefing" not in cl.get(f"/api/projects/{project['id']}").json()
    with session_scope() as db:
        out = run(ToolContext(db, uuid.UUID(project["id"]), "ARC-01"), "project_read", {})
    assert "Reservada" not in json.dumps(out)


def test_client_sees_only_approved(admin, login, project):
    cl, pid = login("client"), project["id"]
    admin.post(f"/api/projects/{pid}/members", json={"user_id": cl.uid})
    did = admin.post(f"/api/projects/{pid}/documents", json={"title": "Rascunho interno", "content": "Conteúdo interno da equipe."}).json()["id"]
    assert cl.get(f"/api/projects/{pid}/documents").json() == [] and cl.get(f"/api/projects/{pid}/documents/{did}").status_code == 404
    for path in ("/api/tasks", "/api/company", "/api/dashboard", "/api/skills", "/api/operations", "/api/settings", "/api/users", f"/api/projects/{pid}/memory"):
        assert cl.get(path).status_code == 403, path
    assert cl.post(f"/api/projects/{pid}/requests", json={"text": "faça um projeto novo"}).status_code == 403


def test_agents_cannot_leave_their_permissions(project):
    pid = uuid.UUID(project["id"])
    with session_scope() as db:
        with pytest.raises(ToolError, match="não está autorizada"):
            run(ToolContext(db, pid, "ARC-01"), "experience_build", {})
        with pytest.raises(ToolError, match="Pasta não autorizada"):
            run(ToolContext(db, pid, "ARC-01"), "document_write", {"title": "Fora", "folder": "audit", "content": "conteúdo fora da pasta permitida"})
        with pytest.raises(ToolError, match="Argumentos inválidos"):
            run(ToolContext(db, pid, "ARC-01"), "memory_search", {"query": "x", "project_id": str(uuid.uuid4())})
        denied = db.scalars(select(AuditLog).where(AuditLog.project_id == pid, AuditLog.action == "tool.denied")).all()
        assert denied and denied[0].actor == "ARC-01"


def test_agent_reads_only_its_project(admin, project):
    cid = admin.post("/api/clients", json={"name": "Outro cliente"}).json()["id"]
    b = admin.post("/api/projects", json={"name": "Casa vizinha", "client_id": cid}).json()
    did = admin.post(f"/api/projects/{b['id']}/documents", json={"title": "Segredo do vizinho", "content": "Informação de outro cliente."}).json()["id"]
    with session_scope() as db:
        db.add(ProjectMemory(project_id=uuid.UUID(b["id"]), kind="fact", content="O vizinho prefere mármore calacata", source="teste"))
        db.flush()
        ctx = ToolContext(db, uuid.UUID(project["id"]), "ARC-01")
        with pytest.raises(ToolError, match="não encontrado"):
            run(ctx, "files_read", {"id": did})
        assert run(ctx, "memory_search", {"query": "mármore calacata"})["project"] == []


def test_audit_log_is_append_only(admin):
    for sql in ("UPDATE audit_logs SET actor='x'", "DELETE FROM audit_logs"):
        with pytest.raises(DBAPIError), session_scope() as db:
            db.execute(text(sql))


def test_uploads_are_checked(admin, project, tmp_path):
    up = lambda name, data, folder="bim": admin.post(f"/api/projects/{project['id']}/assets", files={"file": (name, data)}, data={"folder": folder})
    assert up("casa.ifc", b"MZ\x90 executavel").status_code == 422
    assert up("a.exe", b"MZ").status_code == 422 and up("a.svg", b"<svg onload='x'/>").status_code == 422 and up("a.txt", b"ok", "../../fora").status_code == 422
    r = up("../../../etc/plano.txt", b"texto")
    assert r.status_code == 201 and r.json()["name"] == "plano.txt"
    assert up("plano.txt", b"texto 2").json()["version"] == 2
    with session_scope() as db:
        assert db.get(ProjectAsset, uuid.UUID(r.json()["id"])).storage_key.startswith(project["id"] + "/bim/")
    with pytest.raises(FileRejected):
        LocalStore(tmp_path).get("../segredo")
    with pytest.raises(FileRejected):
        safe_name("..")


def test_no_secret_reaches_the_browser(admin, monkeypatch):
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "sk-segredo-de-teste")
    r = admin.get("/api/settings")
    assert "sk-segredo" not in r.text and next(p for p in r.json()["providers"] if p["id"] == "anthropic")["configured"] is True


def test_last_admin_and_disabled_user(admin, login):
    u = login("collaborator")
    assert admin.patch(f"/api/users/{u.uid}", json={"active": False}).status_code == 200
    assert u.get("/api/projects").status_code == 401
    assert login("project_manager").get("/api/roles").status_code == 403


def test_websocket_checks_origin_and_session(app, admin):
    from starlette.websockets import WebSocketDisconnect
    c = TestClient(app, cookies=admin.cookies)
    with pytest.raises(WebSocketDisconnect), c.websocket_connect("/api/ws", headers={"origin": "https://malicioso.example"}) as s:
        s.receive_json()
    with pytest.raises(WebSocketDisconnect), TestClient(app).websocket_connect("/api/ws", headers={"origin": "http://localhost:3000"}) as s:
        s.receive_json()


def test_roles_never_give_agents_approval():
    assert all(not a.permissions["approve"] for a in registry().agents.values())


def test_same_name_in_other_case_never_overwrites(admin, project):
    up = lambda n, c: admin.post(f"/api/projects/{project['id']}/assets", files={"file": (n, c)}, data={"folder": "documents"}).json()
    a, b = up("nota.txt", b"original"), up("nota.TXT", b"outro")
    assert (a["version"], b["version"], b["name"]) == (1, 2, "nota.txt")
    assert admin.get(f"/api/projects/{project['id']}/assets/{a['id']}/download").content == b"original"
    # Documento e arquivo com o mesmo nome também não se misturam
    m = up("memorial.md", b"# Enviado")
    admin.post(f"/api/projects/{project['id']}/documents", json={"title": "Memorial", "content": "Texto do documento interno."})
    assert admin.get(f"/api/projects/{project['id']}/assets/{m['id']}/download").content == b"# Enviado"


def test_upload_is_refused_before_reading_without_login(app, project):
    from fastapi.testclient import TestClient
    c = TestClient(app, headers={"x-aae": "1"})
    assert c.post(f"/api/projects/{project['id']}/assets", files={"file": ("a.txt", b"x")}, data={"folder": "documents"}).status_code == 401
    assert c.post("/api/auth/login", content=b"{}", headers={"content-type": "application/json", "content-length": str(11 * 1024 * 1024)}).status_code == 413


def test_many_accounts_from_one_host_are_limited(app):
    from fastapi.testclient import TestClient
    from aae.security import auth
    c, seen = TestClient(app, headers={"x-aae": "1"}), []
    try:
        for i in range(61):
            auth.write_limiter._hits.clear()
            seen.append(c.post("/api/auth/login", json={"email": f"x{i}@example.com", "password": "senha-errada-123"}).status_code)
        assert seen[-1] == 429
    finally:
        auth.login_host_limiter._hits.clear()


def test_password_has_a_maximum(admin):
    assert admin.post("/api/users", json={"email": "longa@example.com", "name": "Senha longa", "password": "a" * 201, "role_id": "client"}).status_code == 422


def test_exact_coordinates_follow_the_address(admin, login):
    cid = admin.post("/api/clients", json={"name": "Cliente das coordenadas"}).json()["id"]
    p = admin.post("/api/projects", json={"name": "Casa reservada", "client_id": cid, "address": "Rua A, 1", "latitude": -23.550521, "longitude": -46.633309}).json()
    team = login("collaborator")
    assert admin.post(f"/api/projects/{p['id']}/members", json={"user_id": team.uid}).status_code < 300
    seen = team.get(f"/api/projects/{p['id']}").json()
    assert seen["address"] is None and (seen["latitude"], seen["longitude"]) == (-23.55, -46.63)
    assert "46.633" not in team.get(f"/api/projects/{p['id']}/versions").text
    assert admin.get(f"/api/projects/{p['id']}").json()["latitude"] == -23.550521


def test_validation_messages_are_in_portuguese(admin, project):
    url = f"/api/projects/{project['id']}"
    for body, text in (({"latitude": 95}, "latitude: use 90 ou menos"), ({"name": "a"}, "use ao menos 3 caracteres"), ({"status": "x"}, "opção inválida"), ({"x": 1}, "campo não previsto")):
        r = admin.patch(url, json=body)
        assert r.status_code == 422 and text in r.json()["detail"], r.text
