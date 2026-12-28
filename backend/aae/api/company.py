"""Dashboard, agentes, skills, workflows, operações e configurações."""
import uuid
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import Field
from sqlalchemy import func, or_, select

from .. import audit, ops
from ..ai import providers, routing
from ..config import get_settings
from ..db.models import (Agent, AgentExecution, AgentMemory, AgentSkill, AiModel, AiProvider, Approval, AuditLog, Document, Integration, ModelUsage,
                         Notification, Project, ScheduleItem, Setting, Skill, Task, Workflow)
from ..db.session import DB
from ..nexus import approvals, memory
from ..nexus.tools import TOOLS
from ..registry import DEPARTMENTS, registry
from ..security.access import can, visible_projects
from .common import Body, Can, Staff, row

r = APIRouter(tags=["Empresa"])
WAITING = ("waiting_for_input", "waiting_for_approval", "blocked", "failed")


def _agent_states(db) -> dict:
    """Situação real de cada agente, derivada das tarefas abertas."""
    out = {}
    for a, s, n in db.execute(select(Task.agent_id, Task.status, func.count()).join(Project, Project.id == Task.project_id)
                              .where(Task.agent_id.isnot(None), Project.status == "active", Task.status.notin_(("completed", "cancelled"))).group_by(Task.agent_id, Task.status)):
        out.setdefault(a, {})[s] = n
    return out


def _agent_view(a: Agent, st: dict) -> dict:
    c = st.get(a.id, {})
    live = "paused" if a.status != "active" else "working" if c.get("running") or c.get("assigned") else "attention" if any(c.get(s) for s in WAITING) else "queued" if c.get("queued") else "idle"
    return row(a, "id", "name", "title", "department", "mission", "status", live=live, open_tasks=sum(c.values()))


@r.get("/company")
def company(db: DB, user: Staff):
    st = _agent_states(db)
    agents = [_agent_view(a, st) for a in db.scalars(select(Agent).order_by(Agent.id))]
    return {"departments": [{"id": k, "name": v, "agents": [a for a in agents if a["department"] == k]} for k, v in DEPARTMENTS.items()], "total": len(agents)}


@r.get("/dashboard")
def dashboard(db: DB, user: Staff):
    ids = [p.id for p in db.scalars(visible_projects(user))]
    now = datetime.now(timezone.utc)
    projects = []
    progress = {}
    for pid, s, n in db.execute(select(Task.project_id, Task.status, func.count()).where(Task.project_id.in_(ids)).group_by(Task.project_id, Task.status)):
        progress.setdefault(pid, {})[s] = n
    names = {w.id: w.name for w in db.scalars(select(Workflow))}
    for p in db.scalars(visible_projects(user).where(Project.status == "active").order_by(Project.created_at.desc()).limit(12)):
        c = progress.get(p.id, {})
        projects.append(row(p, "id", "code", "name", "phase", client=p.client.name, phase_name=names.get(p.phase, "Briefing"),
                            done=c.get("completed", 0), total=sum(v for k, v in c.items() if k != "cancelled"), attention=sum(c.get(s, 0) for s in WAITING)))
    pend = [a for a in db.scalars(select(Approval).where(Approval.project_id.in_(ids), Approval.status == "pending").order_by(Approval.created_at)) if not approvals.may_decide(user, a.kind)]
    code = {p["id"]: p["name"] for p in projects}
    tasks = {}
    for c in progress.values():
        for k, v in c.items():
            tasks[k] = tasks.get(k, 0) + v
    usage = ops.usage(db, 30) if can(user, "operations.view") else None
    notes = db.scalars(select(Notification).where(~Notification.resolved, or_(Notification.project_id.in_(ids), Notification.project_id.is_(None))).order_by(Notification.created_at.desc()).limit(12))
    docs = db.execute(select(Document, Project.name).join(Project, Project.id == Document.project_id).where(Document.project_id.in_(ids), Document.status != "superseded").order_by(Document.created_at.desc()).limit(8))
    running = db.execute(select(Task, Project.name).join(Project, Project.id == Task.project_id).where(Task.project_id.in_(ids), Task.status.in_(("running", "assigned"))).limit(8))
    return {"projects": projects, "projects_total": len(ids), "tasks": tasks,
            "approvals": [row(a, "id", "title", "kind", "created_at", kind_name=approvals.KINDS[a.kind][0], project=code.get(str(a.project_id), "")) for a in pend[:8]], "approvals_total": len(pend),
            "running": [row(t, "id", "title", "agent_id", "status", project=n) for t, n in running],
            "alerts": [row(n, "id", "level", "title", "link", "created_at") for n in notes if not (n.link or "").startswith("/approvals")],
            "deliveries": [row(d, "id", "title", "version", "status", "author_agent", "project_id", "created_at", project=n) for d, n in docs],
            "deadlines": _deadlines(db, ids), "usage": {"total_cost_usd": usage["total_cost_usd"], "calls": sum(m["calls"] for m in usage["by_model"]), "limit": routing.limits(db)["monthly_usd"]} if usage else None,
            "ai_ready": any(providers.configured(p.kind) and p.enabled for p in db.scalars(select(AiProvider))), "worker": ops.worker_alive(db), "generated_at": now.isoformat()}


def _deadlines(db, ids) -> list[dict]:
    from ..nexus.tools import ToolError, critical_path
    out, by = [], {}
    for i in db.scalars(select(ScheduleItem).where(ScheduleItem.project_id.in_(ids))):
        by.setdefault(i.project_id, []).append(i)
    for p in db.scalars(select(Project).where(Project.id.in_(ids), Project.status == "active", Project.start_date.isnot(None))):
        items = by.get(p.id)
        if not items:
            continue
        try:
            cp = critical_path([{"key": i.key, "name": i.name, "duration_days": i.duration_days, "depends_on": i.depends_on, "progress": i.progress} for i in items])
        except ToolError:
            continue
        out += [{"project": p.name, "project_id": str(p.id), "name": a["name"], "date": (p.start_date + timedelta(days=a["end_day"])).isoformat(), "critical": a["critical"]}
                for a in cp["activities"] if a["progress"] < 100]
    return sorted(out, key=lambda x: x["date"])[:6]


@r.post("/notifications/{nid}/resolve", status_code=204)
def resolve(nid: uuid.UUID, db: DB, user: Staff):
    n = db.get(Notification, nid)
    if not n or (n.project_id and not db.scalar(visible_projects(user).where(Project.id == n.project_id))):
        raise HTTPException(404, "Alerta não encontrado.")
    n.resolved = True


# --- Agentes e skills --------------------------------------------------------
@r.get("/agents/{agent_id}")
def agent(agent_id: str, db: DB, user: Staff):
    a = db.get(Agent, agent_id)
    if not a:
        raise HTTPException(404, "Agente não encontrado.")
    visible = visible_projects(user).with_only_columns(Project.id)
    tasks = db.execute(select(Task, Project.name).join(Project, Project.id == Task.project_id).where(Task.agent_id == agent_id, Task.project_id.in_(visible)).order_by(Task.updated_at.desc()).limit(15))
    runs = db.execute(select(AgentExecution, Task.title).join(Task, Task.id == AgentExecution.task_id).where(AgentExecution.agent_id == agent_id, Task.project_id.in_(visible)).order_by(AgentExecution.started_at.desc()).limit(10))
    skills = {s.id: s.title for s in db.scalars(select(Skill))}
    u = db.execute(select(func.count(), func.coalesce(func.sum(ModelUsage.cost_usd), 0)).where(ModelUsage.agent_id == agent_id)).one()
    names = dict(db.execute(select(Agent.id, Agent.title)).all())
    return {**_agent_view(a, _agent_states(db)), "department_name": DEPARTMENTS[a.department], "tier": a.config["model_tier"], "docs": a.config["docs"],
            "skills": [{"id": s, "title": skills.get(s, s), "shared": s in a.config["shared_skills"]} for s in a.config["skills"] + a.config["shared_skills"]],
            "tools": [{"id": t, "description": TOOLS[t].description} for t in a.config["tools"]], "permissions": a.config["permissions"],
            "collaborators": [{"id": c, "title": names[c]} for c in a.config["collaborators"]],
            "tasks": [row(t, "id", "title", "status", "updated_at", project=n) for t, n in tasks],
            "executions": [row(e, "id", "status", "model", "attempt", "started_at", "finished_at", "error", task=n) for e, n in runs],
            "usage": {"calls": u[0], "cost_usd": float(u[1])} if can(user, "operations.view") else None}


class Status(Body):
    status: Literal["active", "paused"]


@r.patch("/agents/{agent_id}")
def pause(agent_id: str, b: Status, db: DB, user: Can("agents.manage")):
    a = db.get(Agent, agent_id)
    if not a:
        raise HTTPException(404, "Agente não encontrado.")
    a.status = b.status
    audit.record(db, f"agent.{b.status}", user=user, target=agent_id)
    return _agent_view(a, _agent_states(db))


@r.get("/skills")
def skills(db: DB, user: Staff):
    owners = {}
    for a, s in db.execute(select(AgentSkill.agent_id, AgentSkill.skill_id).order_by(AgentSkill.agent_id)):
        owners.setdefault(s, []).append(a)
    return {"departments": DEPARTMENTS, "skills": [row(s, "id", "title", "description", "department", "status", "version", agents=owners.get(s.id, [])) for s in db.scalars(select(Skill).order_by(Skill.title))]}


@r.get("/skills/{skill_id}")
def skill(skill_id: str, db: DB, user: Staff):
    s = db.get(Skill, skill_id)
    if not s:
        raise HTTPException(404, "Skill não encontrada.")
    d = registry().skills.get(skill_id)
    return row(s, "id", "title", "description", "department", "status", "version", "content", "history", "updated_at", tools=d.tools if d else [], department_name=DEPARTMENTS.get(s.department),
               agents=[{"id": a, "title": t} for a, t in db.execute(select(Agent.id, Agent.title).join(AgentSkill, AgentSkill.agent_id == Agent.id).where(AgentSkill.skill_id == skill_id))])


@r.get("/workflows")
def workflows(db: DB, user: Staff):
    return [row(w, "id", "number", "name", "description", steps=w.definition["steps"], next=w.definition["next"]) for w in db.scalars(select(Workflow).order_by(Workflow.number))]


# --- Memória operacional -----------------------------------------------------
class OpMemory(Body):
    content: str = Field(min_length=10, max_length=1500)
    agent_id: str | None = None


@r.get("/operational-memory")
def op_memory(db: DB, user: Can("agents.manage")):
    return [row(m, "id", "agent_id", "content", "source", "confidence", "status", "created_at") for m in db.scalars(select(AgentMemory).where(AgentMemory.status != "archived").order_by(AgentMemory.created_at.desc()))]


@r.post("/operational-memory", status_code=201)
def add_op_memory(b: OpMemory, db: DB, user: Can("agents.manage")):
    if b.agent_id and not db.get(Agent, b.agent_id):
        raise HTTPException(404, "Agente não encontrado.")
    m = AgentMemory(agent_id=b.agent_id, content=b.content, source=f"Registro de {user.name}", confidence=1, status="active", embedding=memory.embed(b.content))
    db.add(m)
    db.flush()
    audit.record(db, "memory.operational_added", user=user, target=m.id)
    return {"id": str(m.id)}


@r.delete("/operational-memory/{mid}", status_code=204)
def archive_op_memory(mid: uuid.UUID, db: DB, user: Can("agents.manage")):
    m = db.get(AgentMemory, mid)
    if not m:
        raise HTTPException(404, "Registro não encontrado.")
    m.status = "archived"
    audit.record(db, "memory.operational_archived", user=user, target=mid)


# --- Operações ---------------------------------------------------------------
@r.get("/operations")
def operations(db: DB, user: Can("operations.view")):
    since = datetime.now(timezone.utc) - timedelta(days=13)
    day = func.date_trunc("day", ModelUsage.created_at)
    daily = db.execute(select(day, func.sum(ModelUsage.cost_usd), func.count()).where(ModelUsage.created_at >= since).group_by(day).order_by(day))
    runs = dict(db.execute(select(AgentExecution.status, func.count()).group_by(AgentExecution.status)).all())
    secs = db.scalar(select(func.avg(func.extract("epoch", AgentExecution.finished_at - AgentExecution.started_at))).where(AgentExecution.status == "succeeded"))
    return {"health": ops.health(db), "usage": ops.usage(db, 30), "daily": [{"day": d.date().isoformat(), "cost_usd": float(c), "calls": n} for d, c, n in daily],
            "executions": {"by_status": runs, "avg_seconds": round(float(secs), 1) if secs else None}, "limits": routing.limits(db)}


@r.get("/audit")
def audit_log(db: DB, user: Can("audit.view"), action: str = "", before: Annotated[int | None, Query(ge=1, lt=2**63)] = None):
    q = select(AuditLog)
    if action:
        q = q.where(AuditLog.action.startswith(action, autoescape=True))
    if before:
        q = q.where(AuditLog.id < before)
    return [row(x, "id", "actor_type", "actor", "action", "target", "detail", "created_at") for x in db.scalars(q.order_by(AuditLog.id.desc()).limit(100))]


# --- Configurações -----------------------------------------------------------
Cfg = Can("settings.manage")


@r.get("/settings")
def settings(db: DB, user: Cfg):
    s = get_settings()
    mine = (AiProvider.id == "claude_code") if s.aae_desktop else (AiProvider.id != "claude_code")
    skip = ("s3", "redis") if s.aae_desktop else ()
    return {"desktop": s.aae_desktop, "providers": [row(p, "id", "name", "kind", "local", "enabled", "credential_env", configured=providers.configured(p.kind)) for p in db.scalars(select(AiProvider).where(mine).order_by(AiProvider.id))],
            "models": [row(m, "id", "provider_id", "model", "tier", "priority", "input_usd_mtok", "output_usd_mtok", "max_output_tokens", "enabled") for m in db.scalars(select(AiModel).join(AiProvider, AiProvider.id == AiModel.provider_id).where(mine).order_by(AiModel.tier, AiModel.priority))],
            "limits": routing.limits(db), "integrations": [row(i, "id", "name", "status", "detail") for i in db.scalars(select(Integration).where(Integration.id.not_in(skip)).order_by(Integration.name))],
            "backups": ops.list_backups(), "backup_daily": bool(s.backup_dir), "environment": s.aae_env, "embeddings": bool(s.embedding_model and s.ollama_base_url)}


class Limits(Body):
    monthly_usd: float = Field(ge=0, le=100000)
    project_monthly_usd: float = Field(ge=0, le=100000)
    max_steps: int = Field(ge=2, le=40)
    allow_external_for_private: bool


@r.put("/settings/limits")
def set_limits(b: Limits, db: DB, user: Cfg):
    old = routing.limits(db)
    db.merge(Setting(key="ai_limits", value=b.model_dump()))
    audit.record(db, "settings.limits", user=user, before=old, after=b.model_dump())
    return b


class ModelIn(Body):
    provider_id: str
    model: str = Field(min_length=2, max_length=120)
    tier: Literal["light", "standard", "advanced"]
    priority: int = Field(100, ge=1, le=999)
    input_usd_mtok: float = Field(ge=0, le=1000)
    output_usd_mtok: float = Field(ge=0, le=1000)
    max_output_tokens: int = Field(16000, ge=1000, le=128000)
    enabled: bool = True


def _save_model(db, m: AiModel, b: ModelIn, user, action):
    if not db.get(AiProvider, b.provider_id):
        raise HTTPException(422, "Provedor desconhecido.")
    if db.scalar(select(AiModel.id).where(AiModel.provider_id == b.provider_id, AiModel.model == b.model, AiModel.id != m.id)):
        raise HTTPException(409, "Este modelo já está cadastrado neste provedor.")
    for k, v in b.model_dump().items():
        setattr(m, k, v)
    db.add(m)
    db.flush()
    audit.record(db, action, user=user, target=m.model, **b.model_dump(exclude={"model"}))
    return {"id": str(m.id)}


@r.post("/settings/models", status_code=201)
def add_model(b: ModelIn, db: DB, user: Cfg):
    return _save_model(db, AiModel(id=uuid.uuid4()), b, user, "settings.model_added")


@r.put("/settings/models/{mid}")
def edit_model(mid: uuid.UUID, b: ModelIn, db: DB, user: Cfg):
    m = db.get(AiModel, mid)
    if not m:
        raise HTTPException(404, "Modelo não encontrado.")
    return _save_model(db, m, b, user, "settings.model_updated")


class Enabled(Body):
    enabled: bool


@r.patch("/settings/providers/{pid}")
def toggle_provider(pid: str, b: Enabled, db: DB, user: Cfg):
    p = db.get(AiProvider, pid)
    if not p:
        raise HTTPException(404, "Provedor não encontrado.")
    p.enabled = b.enabled
    audit.record(db, "settings.provider", user=user, target=pid, enabled=b.enabled)
    return {"enabled": p.enabled}


@r.post("/settings/providers/{pid}/test")
def test_provider(pid: str, db: DB, user: Cfg):
    """Uma chamada real e curta. É o único jeito de afirmar que a integração funciona."""
    import time
    p = db.get(AiProvider, pid)
    if not p:
        raise HTTPException(404, "Provedor não encontrado.")
    if not providers.configured(p.kind):
        return {"ok": False, "message": "Entre com a sua conta no Claude Code." if p.kind == "claude_code" else f"Defina {p.credential_env} no arquivo .env e reinicie o servidor."}
    m = db.scalar(select(AiModel).where(AiModel.provider_id == pid, AiModel.enabled).order_by(AiModel.output_usd_mtok).limit(1))
    if not m:
        return {"ok": False, "message": "Cadastre um modelo deste provedor."}
    t0 = time.perf_counter()
    schema = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"], "additionalProperties": False}
    try:
        st = providers.start(p.kind, m.model, system="Teste de conexão.", user="Responda com ok verdadeiro.", tools=[], schema=schema, max_tokens=2000, effort="low").step()
    except providers.ProviderError as e:
        routing.record(db, m, None, t0, project_id=None, task_id=None, agent_id=None, ok=False)
        return {"ok": False, "message": str(e)}
    routing.record(db, m, st, t0, project_id=None, task_id=None, agent_id=None)
    audit.record(db, "settings.provider_tested", user=user, target=pid)
    return {"ok": True, "message": f"{st.model} respondeu em {time.perf_counter() - t0:.1f} s."}


@r.post("/settings/backups", status_code=201)
def backup(db: DB, user: Cfg):
    try:
        b = ops.run_backup()
    except ops.BackupError as e:
        raise HTTPException(503, str(e)) from e
    audit.record(db, "backup.created", user=user, target=b["name"], size=b["size"])
    return b


@r.get("/search")
def search(q: str, db: DB, user: Staff):
    """Busca rápida por projetos, agentes e skills."""
    like = f"%{q.strip()[:80]}%"
    if len(q.strip()) < 2:
        return []
    out = [{"type": "Projeto", "title": p.name, "detail": p.code, "link": f"/projects/{p.id}"} for p in db.scalars(visible_projects(user).where(or_(Project.name.ilike(like), Project.code.ilike(like))).limit(5))]
    out += [{"type": "Agente", "title": a.title, "detail": a.id, "link": f"/agents/{a.id}"} for a in db.scalars(select(Agent).where(or_(Agent.title.ilike(like), Agent.id.ilike(like))).limit(6))]
    out += [{"type": "Skill", "title": s.title, "detail": s.id, "link": f"/skills?id={s.id}"} for s in db.scalars(select(Skill).where(or_(Skill.title.ilike(like), Skill.id.ilike(like))).limit(6))]
    return out
