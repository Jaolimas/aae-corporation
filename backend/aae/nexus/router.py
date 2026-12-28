"""Transforma um pedido em linguagem natural em tarefas para o menor número de agentes."""
import json
import logging
import math
import time

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import audit
from ..ai import providers, routing
from ..db.models import Agent, Project, Task, User
from ..registry import registry
from .engine import create_task
from .tools import project_brief

log = logging.getLogger("aae.router")
PLAN_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["tasks"], "properties": {"tasks": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["key", "agent_id", "title", "objective", "deliverable", "acceptance_criteria", "depends_on"],
        "properties": {"key": {"type": "string"}, "agent_id": {"type": "string"}, "title": {"type": "string"}, "objective": {"type": "string"}, "deliverable": {"type": "string"},
                       "acceptance_criteria": {"type": "array", "items": {"type": "string"}}, "depends_on": {"type": "array", "items": {"type": "string"}, "description": "chaves de tarefas anteriores da lista"}}}}},
}


def rank(db: Session, text: str, limit=3) -> list[tuple[str, float]]:
    """Agentes ativos mais próximos do pedido. Termos raros no quadro pesam mais; termos do cargo pesam o dobro."""
    lex = lambda col: func.tsvector_to_array(col)
    terms = set(db.scalar(select(lex(func.to_tsvector("portuguese", text)))) or [])
    rows = db.execute(select(Agent.id, lex(Agent.search), lex(func.to_tsvector("portuguese", Agent.title + " " + Agent.config["keywords"].astext))).where(Agent.status == "active")).all()
    df = {t: sum(t in set(words) for _, words, _ in rows) for t in terms}
    score = {a: sum(math.log(1 + len(rows) / df[t]) * (2 if t in title else 1) for t in terms if t in words) for a, words, title in rows}
    return sorted(((a, round(s, 3)) for a, s in score.items() if s > 0), key=lambda x: (-x[1], x[0]))[:limit]


def _llm_plan(db: Session, p: Project, text: str) -> list[dict] | None:
    try:
        routing.check_budget(db, p.id)
        options = routing.route(db, "standard")
    except (routing.NoModel, routing.BudgetExceeded):
        return None
    active = set(db.scalars(select(Agent.id).where(Agent.status == "active")))
    roster = "\n".join(f"{a.id}: {a.title}. {a.mission}" for a in registry().agents.values() if a.id in active)
    system = ("Você planeja o trabalho do NEXUS, o orquestrador da AAE Corporation. Divida o pedido em tarefas para o menor número possível de agentes, um responsável por entregável. "
              "Declare só dependências reais. Critérios de aceitação devem ser verificáveis. Não planeje aprovação, publicação, compra ou assinatura: são decisões humanas.\n\nAgentes:\n" + roster)
    for m, prov in options[:2]:
        t0 = time.perf_counter()
        try:
            st = providers.start(prov.kind, m.model, system=system, user=json.dumps({"projeto": project_brief(p), "pedido": text}, ensure_ascii=False, default=str), tools=[],
                                 schema=PLAN_SCHEMA, max_tokens=m.max_output_tokens).step()
            routing.record(db, m, st, t0, project_id=p.id, task_id=None, agent_id=None)
            tasks, seen = json.loads(st.text)["tasks"], set()
            for x in tasks:
                if x["agent_id"] not in active or x["key"] in seen or any(d not in seen for d in x["depends_on"]):
                    raise ValueError("plano inconsistente")
                seen.add(x["key"])
            if 1 <= len(tasks) <= 12:
                return tasks
        except (providers.ProviderError, ValueError, KeyError) as e:
            if isinstance(e, providers.ProviderError):
                routing.record(db, m, e.step, t0, project_id=p.id, task_id=None, agent_id=None, ok=False)
            log.warning("planejamento com %s falhou: %s", m.model, e)
    return None


def handle(db: Session, p: Project, text: str, user: User) -> dict:
    plan, method = _llm_plan(db, p, text), "ia"
    if not plan:
        best = rank(db, text, 1)
        if not best:
            return {"method": "nenhum", "tasks": []}
        a, method = registry().agents[best[0][0]], "busca"
        plan = [{"key": "t1", "agent_id": a.id, "title": text.strip().split("\n")[0][:120], "objective": text.strip(), "deliverable": a.config["docs"]["outputs"].split("- ", 1)[1].split("\n")[0],
                 "acceptance_criteria": [], "depends_on": []}]
    ids, out = {}, []
    for n, x in enumerate(plan, 1):
        t: Task = create_task(db, p.id, title=x["title"], objective=x["objective"], deliverable=x["deliverable"], agent_id=x["agent_id"], acceptance_criteria=x["acceptance_criteria"],
                              depends_on=[ids[d] for d in x["depends_on"]], user=user, sequence=n, inputs={"pedido": text})
        ids[x["key"]] = t.id
        out.append(t)
    audit.record(db, "request.routed", user=user, project_id=p.id, method=method, agents=[t.agent_id for t in out])
    return {"method": method, "tasks": out}
