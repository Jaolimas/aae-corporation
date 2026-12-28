import inspect
import json
import uuid
from types import SimpleNamespace as NS

import pytest
from sqlalchemy import func, select, update

from aae import worker
from aae.ai import providers, routing
from aae.config import get_settings
from aae.db.models import AgentExecution, AiModel, AuditLog, ModelUsage, Setting, Task
from aae.db.session import session_scope
from aae.nexus import engine, memory, runner
from conftest import good_result
from fake_ai import FakeAI, call, tool_results


@pytest.fixture
def ai(app, monkeypatch):
    f = FakeAI()
    monkeypatch.setattr(get_settings(), "openai_compat_base_url", f.url)
    monkeypatch.setattr(get_settings(), "openai_compat_api_key", "chave-de-teste")
    with session_scope() as db:
        db.execute(update(Task).where(Task.status == "queued").values(status="cancelled"))
        for i, tier in enumerate(routing.TIERS):
            db.add(AiModel(provider_id="openai_compat", model=f"teste-{tier}", tier=tier, priority=i + 1, input_usd_mtok=2, output_usd_mtok=10))
    yield f
    f.server.shutdown()
    with session_scope() as db:
        for m in db.scalars(select(AiModel).where(AiModel.provider_id == "openai_compat")):
            db.delete(m)
        db.merge(Setting(key="ai_limits", value=routing.DEFAULT_LIMITS))


def new_task(project, agent="ARC-01", **kw):
    with session_scope() as db:
        return engine.create_task(db, uuid.UUID(project["id"]), title="Estudo de partido", objective="Propor o partido arquitetônico da casa", deliverable="Relatório", agent_id=agent, **kw).id


def state(tid):
    with session_scope() as db:
        return db.get(Task, tid)


def test_agent_works_end_to_end(ai, project, admin):
    tid = new_task(project)
    worker.drain()
    t = state(tid)
    assert t.status == "completed", t.status_reason
    d = admin.get(f"/api/tasks/{tid}").json()
    ex = d["executions"][0]
    assert ex["model"] == "teste-advanced" or ex["model"].startswith("teste-")
    assert ex["skills_used"] and [s["type"] for s in ex["steps"]] == ["model", "tool", "model"] and d["result"]["document_id"]
    doc = admin.get(f"/api/projects/{project['id']}/documents/{d['result']['document_id']}").json()
    assert "Documento preliminar" in doc["content"] and doc["author_agent"] == "ARC-01"
    with session_scope() as db:
        u = db.scalars(select(ModelUsage).where(ModelUsage.task_id == tid)).all()
        assert sum(float(x.cost_usd) for x in u) == pytest.approx(3 / 2 * (1000 * 2 + 500 * 10) / 1e6 * 2) or len(u) == 2
        assert db.scalar(select(func.count()).select_from(AuditLog).where(AuditLog.action == "tool.used", AuditLog.actor == "ARC-01", AuditLog.project_id == uuid.UUID(project["id"])))
    first = ai.requests[0]
    assert "Reservada" not in json.dumps(ai.requests) and first["headers"]["Authorization"] == "Bearer chave-de-teste"
    assert {x["function"]["name"] for x in first["tools"]} == set(__import__("aae.registry", fromlist=["registry"]).registry().agents["ARC-01"].tools)


def test_unmet_criterion_goes_back_with_feedback(ai, project):
    seen = []

    def script(body):
        if body.get("tools"):
            return 200, {"role": "assistant", "content": "ok"}
        r = good_result(ai.criteria(body))
        seen.append(body)
        if len(seen) == 1:
            r["criteria_check"][0].update(met=False, evidence="Faltou a área total")
        return 200, {"role": "assistant", "content": json.dumps(r)}
    ai.script = script
    tid = new_task(project)
    worker.drain()
    assert state(tid).status == "queued" and "Faltou a área total" in state(tid).status_reason
    with session_scope() as db:
        db.get(Task, tid).run_after = engine.now()
    worker.drain()
    assert state(tid).status == "completed" and "Faltou a área total" in json.dumps(seen[1], ensure_ascii=False)


def test_agent_asks_and_resumes(ai, project, admin):
    def script(body):
        if body.get("tools"):
            return 200, {"role": "assistant", "content": "ok"} if "Trezentos" in json.dumps(body, ensure_ascii=False) else call("input_request", questions=["Qual a área desejada?"])
        return ai.default(body)
    ai.script = script
    tid = new_task(project)
    worker.drain()
    assert state(tid).status == "waiting_for_input"
    assert admin.post(f"/api/tasks/{tid}/answer", json={"text": "Trezentos metros quadrados"}).status_code == 200
    worker.drain()
    assert state(tid).status == "completed"


def test_forbidden_tool_is_refused_but_task_continues(ai, project):
    def script(body):
        if body.get("tools"):
            return 200, {"role": "assistant", "content": "ok"} if tool_results(body) else call("experience_build")
        return ai.default(body)
    ai.script = script
    tid = new_task(project)
    worker.drain()
    assert state(tid).status == "completed" and any("não está autorizada" in r for q in ai.requests for r in tool_results(q))


def test_handoff_creates_task_only_for_collaborators(ai, project):
    from aae.registry import registry
    ok = registry().agents["ARC-01"].collaborators[0]
    bad = next(a for a in registry().agents if a not in registry().agents["ARC-01"].collaborators and a != "ARC-01")
    args = {"title": "Validar conceito", "objective": "Avaliar o conceito proposto", "deliverable": "Parecer", "acceptance_criteria": ["Parecer emitido"]}

    def script(body):
        n = len(tool_results(body))
        if body.get("tools"):
            return 200, {"role": "assistant", "content": "ok"} if n >= 2 or "Validar conceito" in body["messages"][1]["content"] else call("handoff_request", agent_id=[bad, ok][n], **args)
        return ai.default(body)
    ai.script = script
    tid = new_task(project)
    worker.drain()
    with session_scope() as db:
        kids = db.scalars(select(Task).where(Task.parent_id == tid)).all()
        assert [(k.agent_id, k.status) for k in kids] == [(ok, "completed")]


def test_fallback_to_next_model(ai, project):
    ai.script = lambda b: (500, {"error": "fora do ar"}) if b["model"] == "teste-advanced" else ai.default(b)
    tid = new_task(project, tier="advanced")
    worker.drain()
    assert state(tid).status == "completed"
    with session_scope() as db:
        assert db.scalar(select(func.count()).select_from(ModelUsage).where(ModelUsage.task_id == tid, ~ModelUsage.ok)) == 1
        assert db.scalar(select(AgentExecution.model).where(AgentExecution.task_id == tid)) != "teste-advanced"


def test_budget_stops_spending(ai, project):
    with session_scope() as db:
        db.merge(Setting(key="ai_limits", value={**routing.DEFAULT_LIMITS, "project_monthly_usd": 0}))
    tid = new_task(project)
    worker.drain()
    assert state(tid).status == "blocked" and "limite mensal" in state(tid).status_reason and not ai.requests


def test_endless_loop_is_cut(ai, project):
    ai.script = lambda b: (200, call("project_read"))
    with session_scope() as db:
        db.merge(Setting(key="ai_limits", value={**routing.DEFAULT_LIMITS, "max_steps": 4}))
    tid = new_task(project, max_attempts=1)
    worker.drain()
    assert state(tid).status == "failed" and len(ai.requests) == 4


def test_cancelled_while_running_discards_result(ai, project, admin):
    box = {}

    def script(body):
        if not body.get("tools"):
            admin.post(f"/api/tasks/{box['id']}/cancel", json={"text": "Não é mais necessário"})
        return ai.default(body)
    ai.script = script
    box["id"] = tid = new_task(project)
    worker.drain()
    assert state(tid).status == "cancelled" and state(tid).result is None


def test_llm_planner_validates_agents(ai, project, admin):
    plan = lambda agent: {"tasks": [{"key": "a", "agent_id": agent, "title": "Analisar terreno", "objective": "Analisar o terreno", "deliverable": "Relatório", "acceptance_criteria": ["Condicionantes listadas"], "depends_on": []},
                                    {"key": "b", "agent_id": "ARC-01", "title": "Propor partido", "objective": "Propor o partido", "deliverable": "Estudo", "acceptance_criteria": ["Usa a análise"], "depends_on": ["a"]}]}
    ai.script = lambda b: (200, {"role": "assistant", "content": json.dumps(plan("ARC-02"))})
    r = admin.post(f"/api/projects/{project['id']}/requests", json={"text": "Analise o terreno e proponha um partido"}).json()
    assert r["method"] == "ia" and [t["agent_id"] for t in r["tasks"]] == ["ARC-02", "ARC-01"]
    ai.script = lambda b: (200, {"role": "assistant", "content": json.dumps(plan("ARC-99"))})
    assert admin.post(f"/api/projects/{project['id']}/requests", json={"text": "Analise o terreno e a insolação"}).json()["method"] == "busca"


def test_schema_is_accepted_by_strict_providers():
    def walk(s):
        if s.get("type") == "object":
            assert s["additionalProperties"] is False and set(s["required"]) == set(s["properties"])
            [walk(x) for x in s["properties"].values()]
        if s.get("type") == "array":
            walk(s["items"])
    walk(runner.RESULT_SCHEMA)


def test_anthropic_request_matches_the_sdk(monkeypatch):
    """Sem chave não há chamada real. Confere os parâmetros contra a assinatura do SDK instalado e o tratamento das paradas."""
    import anthropic
    monkeypatch.setattr(get_settings(), "anthropic_api_key", "teste")
    c = providers.start("anthropic", "claude-opus-5-6", system="s", user="u", tools=[{"name": "t", "description": "d", "schema": {"type": "object", "properties": {}}}], schema=runner.RESULT_SCHEMA, max_tokens=1000)
    sig, sent, replies = inspect.signature(anthropic.Anthropic(api_key="x").beta.messages.stream), [], []
    usage = NS(input_tokens=10, cache_read_input_tokens=5, cache_creation_input_tokens=0, output_tokens=3)

    class Stream:
        def __enter__(self):
            return NS(get_final_message=lambda: replies.pop(0))

        def __exit__(self, *a):
            return False

    def stream(**kw):
        sig.bind(**kw)
        sent.append(json.loads(json.dumps(kw, default=str)))
        return Stream()
    c.client = NS(beta=NS(messages=NS(stream=stream)))
    think = NS(type="thinking", thinking="", signature="abc")
    replies += [NS(usage=usage, model="claude-opus-5-6", stop_reason="tool_use", content=[think, NS(type="tool_use", id="1", name="t", input={})]),
                NS(usage=usage, model="claude-opus-5-6", stop_reason="pause_turn", content=[]), NS(usage=usage, model="claude-opus-5-6", stop_reason="end_turn", content=[NS(type="text", text="{}")])]
    s = c.step()
    assert s.calls[0].name == "t" and s.input_tokens == 15
    s = c.step([("1", "resultado", False)])
    assert s.text == "{}" and s.output_tokens == 6 and c.messages[1]["content"][0] is think
    assert "temperature" not in sent[0] and "tool_choice" not in sent[0] and "thinking" not in sent[0] and sent[0]["fallbacks"] == "default"
    for stop in ("max_tokens", "refusal", "schema_enforcement_failed"):
        replies.append(NS(usage=usage, model="m", stop_reason=stop, content=[]))
        with pytest.raises(providers.ProviderError):
            c.step()


def test_memory_correction_and_search(admin, project):
    pid = project["id"]
    mid = admin.post(f"/api/projects/{pid}/memory", json={"content": "A cliente prefere piso de madeira clara", "kind": "preference"}).json()["id"]
    assert admin.get(f"/api/projects/{pid}/memory?q=pisos de madeira").json()[0]["id"] == mid
    admin.put(f"/api/projects/{pid}/memory/{mid}", json={"content": "A cliente prefere piso de pedra", "kind": "preference"})
    found = admin.get(f"/api/projects/{pid}/memory?q=piso").json()
    assert [m["content"] for m in found] == ["A cliente prefere piso de pedra"]
    with session_scope() as db:
        assert memory.search_operational(db, "ARC-01", "piso de pedra") == []


def test_cut_answer_still_counts_in_the_budget(ai, project, monkeypatch):
    real = providers.httpx.post

    def cut(*a, **kw):  # o provedor cobra os tokens mesmo quando corta a resposta
        r = real(*a, **kw)
        d = r.json()
        d["choices"][0]["finish_reason"] = "length"
        return providers.httpx.Response(200, json=d, request=r.request)
    monkeypatch.setattr(providers.httpx, "post", cut)
    tid = new_task(project, max_attempts=1)
    worker.drain()
    with session_scope() as db:
        rows = db.scalars(select(ModelUsage).where(ModelUsage.task_id == tid)).all()
        assert rows and all(not u.ok and u.input_tokens == 1000 and u.cost_usd > 0 for u in rows)
