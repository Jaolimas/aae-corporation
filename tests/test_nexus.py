import uuid
from datetime import timedelta

import pytest
from sqlalchemy import func, select, update

from aae import worker
from aae.db.models import AgentExecution, AuditLog, Task, TaskEvent
from aae.db.session import new_session, session_scope
from aae.nexus import approvals, engine, router, tools
from aae.nexus.tools import ToolError, cost_summary, critical_path
from aae.registry import registry
from conftest import good_result


def tasks(c, pid):
    return {t["step_key"]: t for t in c.get(f"/api/tasks?project_id={pid}").json()}


def deliver(c, t):
    d = c.get(f"/api/tasks/{t['id']}").json()
    return c.post(f"/api/tasks/{t['id']}/submit", json={k: v for k, v in good_result(d["acceptance_criteria"]).items() if k != "blocking_questions"})


def decide(c, aid, ok=True, why="Conferido e adequado."):
    return c.post(f"/api/approvals/{aid}/decision", json={"approve": ok, "justification": why})


@pytest.mark.parametrize("wid", ["new-client", "architecture", "engineering", "interiors", "bim", "experience", "cost-construction", "delivery"])
def test_workflow_runs_to_the_end(wid, admin, engineer, project):
    """Percorre cada um dos 8 workflows até concluir, com entregas humanas e ferramentas reais."""
    import json
    from aae.demo import residence
    pid = project["id"]
    admin.post(f"/api/projects/{pid}/members", json={"user_id": engineer.uid})
    up = admin.post(f"/api/projects/{pid}/assets", files={"file": ("casa.json", json.dumps(residence()).encode())}, data={"folder": "bim"})
    decide(engineer, admin.post(f"/api/projects/{pid}/assets/{up.json()['id']}/approval").json()["id"])
    did = admin.post(f"/api/projects/{pid}/documents", json={"title": "Memorial", "content": "Memorial aprovado do projeto."}).json()["id"]
    decide(engineer, admin.post(f"/api/projects/{pid}/documents/{did}/approval", json={"kind": "technical_document", "reason": "Memorial final"}).json()["id"])
    ex = admin.post(f"/api/projects/{pid}/workflows/{wid}")
    assert ex.status_code == 201, ex.text
    assert admin.post(f"/api/projects/{pid}/workflows/{wid}").status_code == 409  # não duplica
    for _ in range(60):
        ts = [t for t in admin.get(f"/api/tasks?project_id={pid}").json() if t["workflow_execution_id"] == ex.json()["id"]]
        if all(t["status"] == "completed" for t in ts):
            break
        worker.drain()  # sem IA: tarefas de agente bloqueiam com motivo; ferramentas rodam de verdade
        for t in sorted(admin.get(f"/api/tasks?project_id={pid}").json(), key=lambda t: t["sequence"]):
            if t["status"] == "blocked" and t["executor"] == "agent":
                assert "Nenhum provedor de IA" in t["status_reason"]
                assert (r := deliver(admin, t)).status_code == 200, r.text
            assert not (t["status"] == "blocked" and t["executor"] == "tool"), t["status_reason"]
        for a in admin.get(f"/api/approvals?project_id={pid}").json():
            who = engineer if a["blocked_reason"] else admin
            assert (r := decide(who, a["id"])).status_code == 200, r.text
    else:
        raise AssertionError([(t["step_key"], t["status"], t["status_reason"]) for t in ts])
    assert admin.get(f"/api/projects/{pid}").json()["executions"][0]["status"] == "completed"


def test_order_and_dependencies(admin, project):
    pid = project["id"]
    admin.post(f"/api/projects/{pid}/workflows/new-client")
    worker.drain()
    ts = tasks(admin, pid)
    for t in ts.values():
        ready = all(next(x for x in ts.values() if x["id"] == d)["status"] == "completed" for d in t["depends_on"])
        assert ready or t["status"] == "queued", t["step_key"]
    later = next(t for t in ts.values() if t["depends_on"])
    assert deliver(admin, later).status_code == 409


def test_parallel_claims_never_repeat(admin, project):
    with session_scope() as db:
        db.execute(update(Task).where(Task.status == "queued").values(run_after=func.now() + timedelta(days=1)))
        ids = {engine.create_task(db, uuid.UUID(project["id"]), title=f"T{i}", objective="objetivo", deliverable="d", agent_id="ARC-01").id for i in range(4)}
    a, b = new_session(), new_session()
    try:
        x, y = engine.claim(a), engine.claim(b)  # duas transações abertas ao mesmo tempo
        assert x.id != y.id and {x.id, y.id} <= ids
    finally:
        a.rollback(), b.rollback(), a.close(), b.close()


def test_lost_worker_is_recovered(project):
    with session_scope() as db:
        t = engine.create_task(db, uuid.UUID(project["id"]), title="Interrompida", objective="objetivo", deliverable="d", agent_id="ARC-01")
        engine.transition(db, t, "assigned", "nexus")
        engine.begin(db, t)
        t.lease_until = engine.now() - timedelta(minutes=1)
        tid = t.id
    with session_scope() as db:
        engine.recover_expired(db)
    with session_scope() as db:
        t = db.get(Task, tid)
        assert t.status == "queued" and "worker parou" in t.status_reason and t.run_after > engine.now()


def test_failure_exhausts_attempts(project):
    with session_scope() as db:
        t = engine.create_task(db, uuid.UUID(project["id"]), title="Falha", objective="objetivo", deliverable="d", agent_id="ARC-01")
        for _ in range(3):
            engine.transition(db, t, "assigned", "nexus")
            engine.begin(db, t)
            engine.fail(db, t, "erro de teste")
        assert t.status == "failed" and t.attempts == 3


def test_invalid_transition_is_refused(admin, project):
    admin.post(f"/api/projects/{project['id']}/workflows/new-client")
    t = next(iter(tasks(admin, project["id"]).values()))
    assert admin.post(f"/api/tasks/{t['id']}/retry").status_code == 409


def test_rejection_needs_reason_and_returns_work(admin, director, engineer, project):
    pid = project["id"]
    admin.post(f"/api/projects/{pid}/members", json={"user_id": engineer.uid})
    admin.post(f"/api/projects/{pid}/workflows/new-client")
    ap = None
    for _ in range(20):
        worker.drain()
        for t in tasks(admin, pid).values():
            if t["status"] == "blocked":
                deliver(admin, t)
        if ap := admin.get(f"/api/approvals?project_id={pid}").json():
            break
    who = engineer if ap[0]["blocked_reason"] else admin
    assert decide(who, ap[0]["id"], False, "").status_code == 422
    assert decide(who, ap[0]["id"], False, "Rever o programa de necessidades.").status_code == 200
    assert decide(who, ap[0]["id"], True).status_code == 409  # decisão é final
    revised = [admin.get(f"/api/tasks/{t['id']}").json() for t in tasks(admin, pid).values()]
    assert any("Rever o programa" in str(t["revisions"]) and t["status"] == "queued" for t in revised)


def test_technical_approval_needs_registration(admin, engineer, project):
    pid = project["id"]
    admin.post(f"/api/projects/{pid}/members", json={"user_id": engineer.uid})
    did = admin.post(f"/api/projects/{pid}/documents", json={"title": "Cálculo", "content": "Memória de cálculo preliminar."}).json()["id"]
    aid = admin.post(f"/api/projects/{pid}/documents/{did}/approval", json={"kind": "engineering_final", "reason": "Validação técnica"}).json()["id"]
    r = decide(admin, aid)
    assert r.status_code == 403 and "registro profissional" in r.json()["detail"]
    assert decide(engineer, aid).status_code == 200
    assert admin.get(f"/api/projects/{pid}/documents/{did}").json()["status"] == "approved"
    assert any("CREA-TESTE-0001" in m["content"] for m in admin.get(f"/api/projects/{pid}/memory").json())


def test_cancel_cascades(admin, project):
    pid = project["id"]
    admin.post(f"/api/projects/{pid}/workflows/new-client")
    first = min(tasks(admin, pid).values(), key=lambda t: t["sequence"])
    assert admin.post(f"/api/tasks/{first['id']}/cancel", json={"text": "Cliente desistiu"}).status_code == 200
    assert {t["status"] for t in tasks(admin, pid).values()} == {"cancelled"}
    assert admin.get(f"/api/projects/{pid}").json()["executions"][0]["status"] == "cancelled"


def test_paused_agent_gets_no_work(admin, project):
    admin.patch("/api/agents/ARC-02", json={"status": "paused"})
    with session_scope() as db:
        db.execute(update(Task).where(Task.status == "queued").values(run_after=func.now() + timedelta(days=1)))
        engine.create_task(db, uuid.UUID(project["id"]), title="Pausada", objective="objetivo", deliverable="d", agent_id="ARC-02")
    with session_scope() as db:
        assert engine.claim(db) is None
    admin.patch("/api/agents/ARC-02", json={"status": "active"})


@pytest.mark.parametrize("text,dept", [
    ("Dimensionar as vigas e pilares da estrutura de concreto", "engineering"), ("Criar passeio virtual interativo 3D da residência", "visualization"),
    ("Estimar o orçamento da obra e comparar cotações de fornecedores", "cost-construction"), ("Escolher tecidos, mobiliário e acabamentos da sala", "interiors"),
    ("Verificar interferências entre disciplinas no modelo IFC", "bim"), ("Projetar a rede hidráulica e o esgoto", "engineering")])
def test_routing_picks_the_right_department(app, text, dept):
    with session_scope() as db:
        best = router.rank(db, text)
        assert registry().agents[best[0][0]].department == dept, best


def test_request_creates_a_real_task(admin, project):
    r = admin.post(f"/api/projects/{project['id']}/requests", json={"text": "Estudar a insolação e a ventilação do terreno"}).json()
    assert r["method"] == "busca" and len(r["tasks"]) == 1 and r["tasks"][0]["status"] == "queued"


def test_every_step_leaves_a_trace(admin, project):
    pid = project["id"]
    admin.post(f"/api/projects/{pid}/workflows/new-client")
    worker.drain()
    with session_scope() as db:
        t = db.scalar(select(Task).where(Task.project_id == uuid.UUID(pid), Task.status == "blocked"))
        assert [e.to_status for e in db.scalars(select(TaskEvent).where(TaskEvent.task_id == t.id).order_by(TaskEvent.id))] == ["queued", "assigned", "running", "blocked"]
        assert db.scalar(select(func.count()).select_from(AgentExecution).where(AgentExecution.task_id == t.id)) == 0  # sem IA, nada é simulado


def test_critical_path_and_costs():
    a = lambda k, d, *dep: {"key": k, "name": k, "duration_days": d, "depends_on": list(dep)}
    r = critical_path([a("A", 3), a("B", 5, "A"), a("C", 2, "A"), a("D", 4, "B", "C")])
    assert r["total_days"] == 12 and r["critical_path"] == ["A", "B", "D"] and next(x for x in r["activities"] if x["key"] == "C")["slack_days"] == 3
    with pytest.raises(ToolError, match="ciclo"):
        critical_path([a("A", 1, "B"), a("B", 1, "A")])
    c = cost_summary([{"category": "X", "description": "a", "quantity": 2, "unit": "m", "unit_cost": 10.5, "source": "Cotação"}, {"category": "X", "description": "b", "quantity": 1, "unit": "m", "unit_cost": None, "source": ""}])
    assert c["total"] == 21 and c["without_quote"] == ["b"] and c["coverage_percent"] == 50


def _run_until_gate(admin, engineer, pid, wid):
    """Percorre o workflow com entregas manuais até o primeiro pedido pendente."""
    admin.post(f"/api/projects/{pid}/members", json={"user_id": engineer.uid})
    admin.post(f"/api/projects/{pid}/workflows/{wid}")
    for _ in range(30):
        worker.drain()
        for t in sorted(tasks(admin, pid).values(), key=lambda t: t["sequence"]):
            if t["status"] == "blocked":
                assert deliver(admin, t).status_code == 200
        if ap := admin.get(f"/api/approvals?project_id={pid}").json():
            return ap[0]
    raise AssertionError("nenhum pedido de aprovação")


def test_side_approval_never_completes_the_step(admin, engineer, project):
    pid = project["id"]
    gate = _run_until_gate(admin, engineer, pid, "new-client")
    tid = next(t["id"] for t in tasks(admin, pid).values() if t["status"] == "waiting_for_approval")
    with session_scope() as db:
        for kind in ("purchase", gate["kind"]):  # outro tipo, e o mesmo tipo pedido à parte
            side = approvals.request(db, project_id=uuid.UUID(pid), kind=kind, title="Pedido lateral", task_id=uuid.UUID(tid), agent="CLI-04").id
            db.commit()
            assert decide(admin, side).status_code == 200
            assert admin.get(f"/api/tasks/{tid}").json()["status"] == "waiting_for_approval"
    assert decide(admin, gate["id"]).status_code == 200
    assert admin.get(f"/api/tasks/{tid}").json()["status"] == "completed"


def test_rejected_documents_are_all_redone(admin, engineer, project):
    pid = project["id"]
    gate = _run_until_gate(admin, engineer, pid, "engineering")
    assert decide(engineer, gate["id"], False, "Erro no pilar P3 da estrutura.").status_code == 200
    ts = tasks(admin, pid)
    assert {t["status"] for t in ts.values()} == {"queued"}
    assert "Erro no pilar P3" in str(admin.get(f"/api/tasks/{ts['structure']['id']}").json()["revisions"])
    second = _run_until_gate(admin, engineer, pid, "engineering")
    assert decide(engineer, second["id"]).status_code == 200
    docs = admin.get(f"/api/projects/{pid}/documents").json()
    approved = [d for d in docs if d["status"] == "approved"]
    assert len(approved) == 9 and {d["version"] for d in approved} == {2}


def test_lost_worker_closes_the_execution(project):
    with session_scope() as db:
        t = engine.create_task(db, uuid.UUID(project["id"]), title="Interrompida", objective="objetivo", deliverable="d", agent_id="ARC-01")
        engine.transition(db, t, "assigned", "nexus")
        engine.begin(db, t)
        db.add(AgentExecution(task_id=t.id, agent_id="ARC-01", attempt=1, skills_used=[]))
        t.lease_until, tid = engine.now() - timedelta(minutes=1), t.id
    with session_scope() as db:
        engine.recover_expired(db)
    with session_scope() as db:
        assert db.scalar(select(AgentExecution.status).where(AgentExecution.task_id == tid)) == "failed"


def test_denied_tool_stays_in_the_audit(project):
    pid = uuid.UUID(project["id"])
    with pytest.raises(ToolError), session_scope() as db:
        tools.run(tools.ToolContext(db, pid, "ARC-01", None), "experience_build", {})
    with session_scope() as db:
        assert db.scalar(select(func.count()).select_from(AuditLog).where(AuditLog.action == "tool.denied", AuditLog.project_id == pid)) == 1


def test_two_people_saving_the_budget_do_not_add_up(admin, project):
    from concurrent.futures import ThreadPoolExecutor
    url = f"/api/projects/{project['id']}/budget"
    rows = [{"category": "Obra", "description": f"Item {i}", "quantity": 1, "unit": "un", "unit_cost": 10, "source": "Cotação"} for i in range(60)]
    with ThreadPoolExecutor(2) as pool:
        for n in range(4):
            seen = admin.get(url).json()["revision"]
            mine = lambda who: admin.put(f"{url}?revision={seen}", json=[r | {"quantity": 10 * n + who + 1.23456} for r in rows])
            assert sorted(r.status_code for r in pool.map(mine, range(2))) == [200, 409], "a segunda gravação é avisada"
            assert len(admin.get(url).json()["items"]) == 60


@pytest.mark.parametrize("path,items,row", [
    ("budget", "items", {"category": "Obra", "description": "Piso", "quantity": 1.23456, "unit": "m²", "unit_cost": 10.129, "source": "Cotação"}),
    ("schedule", "activities", {"key": "A", "name": "Fundação", "duration_days": 10})])
def test_stale_save_is_refused_and_says_who_saved(admin, login, project, path, items, row):
    url, ana = f"/api/projects/{project['id']}/{path}", login("director")
    opened = admin.get(url).json()
    assert opened["saved"] is None and admin.put(url, json=[row]).status_code == 422, "sem dizer qual versão viu, não grava"
    hers = ana.put(f"{url}?revision={opened['revision']}", json=[row])
    assert hers.status_code == 200 and hers.json()["revision"] == admin.get(url).json()["revision"] != opened["revision"], "a marca devolvida vale para a próxima gravação"
    late = admin.put(f"{url}?revision={opened['revision']}", json=[])
    now = admin.get(url).json()
    assert late.status_code == 409 and len(now[items]) == 1 and now["saved"]["user_id"] == ana.uid and now["saved"]["by"] and now["saved"]["at"]
    assert admin.put(f"{url}?revision={now['revision']}", json=[]).json()[items] == []


def test_stale_briefing_is_refused_and_palette_can_be_removed(admin, login, project):
    url, ana = f"/api/projects/{project['id']}/briefing", login("director")
    seen = admin.get(url).json()["revision"]
    assert admin.put(url, json={"residents": "Casal"}).status_code == 422, "sem dizer qual versão viu, não grava"
    hers = ana.put(f"{url}?revision={seen}", json={"residents": "Casal e dois filhos", "signature": {"floor": "#aabbcc"}})
    assert hers.status_code == 200 and hers.json()["revision"] == admin.get(url).json()["revision"] != seen
    assert admin.put(f"{url}?revision={seen}", json={"residents": "Outra coisa"}).status_code == 409
    now = admin.get(url).json()
    assert now["briefing"]["residents"] == "Casal e dois filhos" and now["saved"]["user_id"] == ana.uid
    mine = admin.put(f"{url}?revision={now['revision']}", json={"residents": "Casal e dois filhos"}).json()
    assert "signature" not in mine["briefing"] and mine["saved"]["user_id"] != ana.uid


def test_saving_the_same_data_creates_no_version(admin, project):
    url = f"/api/projects/{project['id']}"
    before = admin.get(url).json()["version"]
    assert admin.patch(url, json={"name": project["name"], "status": None}).json()["version"] == before
    assert admin.patch(url, json={"name": "Casa renomeada"}).json()["version"] == before + 1
    assert admin.patch(url, json={"start_date": "9999-12-31"}).status_code == 422 and admin.patch(url, json={"name": "Casa\u0000x"}).status_code == 422
    assert admin.get("/api/tasks?limit=-1").status_code == 422
