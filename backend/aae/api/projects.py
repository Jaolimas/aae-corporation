"""Clientes, projetos, arquivos, documentos, memória, cronograma, orçamento, tarefas, aprovações e experiências."""
import hashlib
import json
import uuid
from datetime import date, datetime
from typing import Annotated, Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, HTTPException, Query, Response, UploadFile
from pydantic import Field
from sqlalchemy import delete, func, select

from .. import audit
from ..config import get_settings
from ..db.models import (Agent, AgentExecution, Approval, AuditLog, BudgetItem, Client, Document, Experience, Project, ProjectAsset, ProjectMember, ProjectMemory,
                         ProjectVersion, ScheduleItem, Task, TaskDependency, TaskEvent, User, WorkflowExecution)
from ..db.session import DB
from ..nexus import approvals, engine, memory, router
from ..nexus.events import emit
from ..nexus.tools import ToolError, build_experience, cost_summary, critical_path, latest_model
from ..registry import registry
from ..security.access import can, is_client, project_or_404, visible_projects
from ..storage import FOLDERS, FileRejected, save_asset, store
from .common import Body, Can, Me, Staff, project, row

r = APIRouter(tags=["Projetos"])
P = Annotated[Project, Depends(project)]
Manage, Operate = Can("projects.manage"), Can("tasks.operate")


# --- Clientes ----------------------------------------------------------------
class ClientIn(Body):
    name: str = Field(min_length=2, max_length=160)
    email: str | None = Field(None, max_length=254)
    phone: str | None = Field(None, max_length=40)
    notes: str = Field("", max_length=4000)


def _visible_clients(user):
    q = select(Client)
    if not user.role.all_projects:  # só clientes dos projetos de que participa ou que cadastrou
        q = q.where((Client.created_by == user.id) | Client.id.in_(visible_projects(user).with_only_columns(Project.client_id)))
    return q


@r.get("/clients")
def clients(db: DB, user: Can("clients.manage")):
    return [row(c, "id", "name", "email", "phone", "notes") for c in db.scalars(_visible_clients(user).order_by(Client.name))]


@r.post("/clients", status_code=201)
def add_client(b: ClientIn, db: DB, user: Can("clients.manage")):
    c = Client(**b.model_dump(), created_by=user.id)
    db.add(c)
    db.flush()
    audit.record(db, "client.created", user=user, target=c.id)
    return row(c, "id", "name", "email", "phone", "notes")


@r.put("/clients/{cid}")
def edit_client(cid: uuid.UUID, b: ClientIn, db: DB, user: Can("clients.manage")):
    c = db.scalar(_visible_clients(user).where(Client.id == cid))
    if not c:
        raise HTTPException(404, "Cliente não encontrado.")
    for k, v in b.model_dump().items():
        setattr(c, k, v)
    audit.record(db, "client.updated", user=user, target=cid)
    return row(c, "id", "name", "email", "phone", "notes")


# --- Projetos ----------------------------------------------------------------

def _hold(db, p):
    """Quem regrava uma lista inteira espera a vez: duas gravações juntas somariam os itens."""
    db.execute(select(Project.id).where(Project.id == p.id).with_for_update())


def _revisable(db, p, action: str, items: list[dict] | dict) -> dict:
    """Marca da versão atual do conteúdo e quem a gravou. A marca vem do conteúdo: itens iguais, marca igual."""
    a = db.scalar(select(AuditLog).where(AuditLog.project_id == p.id, AuditLog.action == action).order_by(AuditLog.id.desc()).limit(1))
    return {"revision": hashlib.sha256(json.dumps(items, sort_keys=True).encode()).hexdigest()[:16],
            "saved": {"user_id": a.actor, "by": a.detail.get("user_name", "Outra pessoa"), "at": a.created_at} if a else None}


def _same(seen: str, now: dict, what: str) -> None:
    if seen != now["revision"]:
        raise HTTPException(409, f"{what} foi alterado por outra pessoa depois que você abriu. Atualize e confira antes de gravar.")


def _phase(p):
    w = registry().workflows.get(p.phase)
    return w["name"] if w else "Briefing"


def _near(d: dict) -> dict:
    """Coordenadas aproximadas (cerca de 1 km) para quem não pode ver o endereço."""
    return {k: None if d.get(k) is None else round(d[k], 2) for k in ("latitude", "longitude")}


def project_view(p: Project, user: User) -> dict:
    d = row(p, "id", "code", "name", "status", "phase", "version", "start_date", "created_at", client=p.client.name, phase_name=_phase(p))
    if not is_client(user):
        d |= row(p, "client_id", "briefing", "latitude", "longitude", "ai_budget_usd")
        d |= {"address": p.address, "address_visible": True} if can(user, "projects.address") else {"address": None, "address_visible": False, "has_address": bool(p.address), **_near(d)}
    return d


@r.get("/projects")
def projects(db: DB, user: Me):
    ps = db.scalars(visible_projects(user).order_by(Project.created_at.desc())).all()
    counts = {}
    for pid, s, n in db.execute(select(Task.project_id, Task.status, func.count()).where(Task.project_id.in_([p.id for p in ps]), Task.status != "cancelled").group_by(Task.project_id, Task.status)):
        counts.setdefault(pid, {})[s] = n
    return [row(p, "id", "code", "name", "status", "phase", "created_at", client=p.client.name, phase_name=_phase(p), done=counts.get(p.id, {}).get("completed", 0),
                total=sum(counts.get(p.id, {}).values())) for p in ps]


class ProjectIn(Body):
    name: str = Field(min_length=3, max_length=160)
    client_id: uuid.UUID
    address: str | None = Field(None, max_length=500)
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    start_date: date | None = Field(None, ge=date(2000, 1, 1), le=date(2100, 12, 31))


@r.post("/projects", status_code=201)
def create_project(b: ProjectIn, db: DB, user: Manage):
    if not db.scalar(_visible_clients(user).where(Client.id == b.client_id)):
        raise HTTPException(422, "Cliente não encontrado.")
    db.execute(select(func.pg_advisory_xact_lock(4703)))
    prefix = f"AAE-{datetime.now():%Y}-"
    last = db.scalar(select(func.max(Project.code)).where(Project.code.startswith(prefix)))
    p = Project(**b.model_dump(), code=f"{prefix}{int(last.rsplit('-', 1)[1]) + 1 if last else 1:03d}", briefing={}, created_by=user.id)
    db.add(p)
    db.flush()
    db.add(ProjectMember(project_id=p.id, user_id=user.id))
    db.add(ProjectVersion(project_id=p.id, version=1, change="Projeto criado", user_id=user.id, snapshot={"name": p.name}))
    db.refresh(p)
    audit.record(db, "project.created", user=user, project_id=p.id, target=p.code)
    return project_view(p, user)


@r.get("/projects/{project_id}")
def get_project(p: P, user: Me, db: DB):
    d = project_view(p, user)
    if not is_client(user):
        d["members"] = [row(u, "id", "name", "role_id", role=u.role.name) for u in db.scalars(select(User).join(ProjectMember, ProjectMember.user_id == User.id).where(ProjectMember.project_id == p.id))]
        d["executions"] = [row(e, "id", "workflow_id", "status", "created_at", "finished_at") for e in db.scalars(select(WorkflowExecution).where(WorkflowExecution.project_id == p.id).order_by(WorkflowExecution.created_at.desc()))]
    return d


class ProjectEdit(Body):
    name: str | None = Field(None, min_length=3, max_length=160)
    status: Literal["active", "on_hold", "completed", "cancelled"] | None = None
    address: str | None = Field(None, max_length=500)
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    start_date: date | None = Field(None, ge=date(2000, 1, 1), le=date(2100, 12, 31))
    ai_budget_usd: float | None = Field(None, ge=0, le=100000)


@r.patch("/projects/{project_id}")
def edit_project(p: P, b: ProjectEdit, db: DB, user: Manage):
    d = b.model_dump(exclude_unset=True)
    if "address" in d and not can(user, "projects.address"):
        raise HTTPException(403, "Seu perfil não vê o endereço deste projeto.")
    d = {k: v for k, v in d.items() if (v is not None or k not in ("name", "status")) and v != getattr(p, k)}
    if not d:
        return project_view(p, user)
    for k, v in d.items():
        setattr(p, k, v)
    engine.snapshot(db, p, "Dados do projeto: " + ", ".join(sorted(d)), user)
    audit.record(db, "project.updated", user=user, project_id=p.id, target=p.code, fields=sorted(d))
    return project_view(p, user)


class Signature(Body):
    floor: str = Field("", pattern=r"^(#[0-9a-fA-F]{6})?$")
    wall: str = Field("", pattern=r"^(#[0-9a-fA-F]{6})?$")
    wood: str = Field("", pattern=r"^(#[0-9a-fA-F]{6})?$")
    stone: str = Field("", pattern=r"^(#[0-9a-fA-F]{6})?$")
    metal: str = Field("", pattern=r"^(#[0-9a-fA-F]{6})?$")
    fabric: str = Field("", pattern=r"^(#[0-9a-fA-F]{6})?$")
    floor_kind: Literal["wood", "marble", "stone"] = "wood"
    description: str = Field("", max_length=300)


class Briefing(Body):
    residents: str = Field("", max_length=2000)
    program: str = Field("", max_length=6000)
    routine: str = Field("", max_length=4000)
    style: str = Field("", max_length=3000)
    land: str = Field("", max_length=3000)
    budget: str = Field("", max_length=1000)
    deadline: str = Field("", max_length=1000)
    restrictions: str = Field("", max_length=3000)
    references: str = Field("", max_length=3000)
    signature: Signature | None = None


BRIEF_LABELS = {"residents": "Moradores", "program": "Programa", "routine": "Rotina", "style": "Preferências", "land": "Terreno", "budget": "Investimento", "deadline": "Prazo", "restrictions": "Restrições", "references": "Referências"}


def _briefing(db, p):
    return {"briefing": p.briefing or {}, **_revisable(db, p, "project.briefing", p.briefing or {})}


@r.get("/projects/{project_id}/briefing")
def briefing(p: P, db: DB, user: Staff):
    return _briefing(db, p)


@r.put("/projects/{project_id}/briefing")
def set_briefing(p: P, b: Briefing, db: DB, user: Manage, revision: str):
    _hold(db, p)
    db.refresh(p)
    _same(revision, _briefing(db, p), "O briefing")
    new, old = b.model_dump(exclude_none=True), p.briefing or {}
    changed = [k for k in new | old if new.get(k) != old.get(k) and (new.get(k) or old.get(k))]
    if not changed:
        return _briefing(db, p)
    p.briefing = new
    for k in changed:
        src = f"briefing: {BRIEF_LABELS.get(k, 'Assinatura')}"
        for m in db.scalars(select(ProjectMemory).where(ProjectMemory.project_id == p.id, ProjectMemory.source == src, ProjectMemory.active)):
            m.active = False
        if k in BRIEF_LABELS and new.get(k):
            memory.remember(db, p.id, f"{BRIEF_LABELS[k]}: {new[k]}", kind="briefing", source=src)
    engine.snapshot(db, p, "Briefing: " + ", ".join(BRIEF_LABELS.get(k, "assinatura").lower() for k in changed), user)
    audit.record(db, "project.briefing", user=user, project_id=p.id, fields=changed)
    db.flush()
    emit(db, "project.briefing", p.id)
    return _briefing(db, p)


class MemberIn(Body):
    user_id: uuid.UUID


@r.post("/projects/{project_id}/members", status_code=201)
def add_member(p: P, b: MemberIn, db: DB, user: Manage):
    if not db.get(User, b.user_id):
        raise HTTPException(404, "Usuário não encontrado.")
    db.merge(ProjectMember(project_id=p.id, user_id=b.user_id))
    audit.record(db, "project.member_added", user=user, project_id=p.id, target=b.user_id)
    return {"ok": True}


@r.delete("/projects/{project_id}/members/{uid}", status_code=204)
def remove_member(p: P, uid: uuid.UUID, db: DB, user: Manage):
    db.execute(delete(ProjectMember).where(ProjectMember.project_id == p.id, ProjectMember.user_id == uid))
    audit.record(db, "project.member_removed", user=user, project_id=p.id, target=uid)


@r.get("/projects/{project_id}/versions")
def versions(p: P, db: DB, user: Staff):
    q = select(ProjectVersion, User.name).outerjoin(User, User.id == ProjectVersion.user_id).where(ProjectVersion.project_id == p.id).order_by(ProjectVersion.version.desc())
    exact = can(user, "projects.address")
    return [row(v, "version", "change", "created_at", user=n, snapshot=v.snapshot if exact else {**v.snapshot, **_near(v.snapshot)}) for v, n in db.execute(q)]


@r.get("/projects/{project_id}/audit")
def project_audit(p: P, db: DB, user: Can("audit.view")):
    return [row(x, "id", "actor_type", "actor", "action", "target", "detail", "created_at") for x in db.scalars(select(AuditLog).where(AuditLog.project_id == p.id).order_by(AuditLog.id.desc()).limit(200))]


# --- Arquivos ----------------------------------------------------------------
@r.get("/projects/{project_id}/assets")
def assets(p: P, db: DB, user: Me):
    q = select(ProjectAsset).where(ProjectAsset.project_id == p.id)
    if is_client(user):
        q = q.where(ProjectAsset.status == "approved")
    return {"folders": FOLDERS if not is_client(user) else [], "assets": [row(a, "id", "folder", "name", "version", "size", "status", "media_type", "created_at") for a in db.scalars(q.order_by(ProjectAsset.created_at.desc()))]}


@r.post("/projects/{project_id}/assets", status_code=201)
async def upload(p: P, db: DB, user: Can("files.upload"), file: UploadFile, folder: Annotated[str, Form()]):
    limit = get_settings().max_upload_mb * 1024 * 1024
    data = await file.read(limit + 1)
    try:
        a = save_asset(db, p.id, folder, file.filename or "", data, user.id)
    except FileRejected as e:
        raise HTTPException(422, str(e)) from e
    audit.record(db, "asset.uploaded", user=user, project_id=p.id, target=a.id, name=a.name, version=a.version, sha256=a.sha256)
    return row(a, "id", "folder", "name", "version", "size", "status")


def _asset(db, p, aid, user) -> ProjectAsset:
    a = db.scalar(select(ProjectAsset).where(ProjectAsset.id == aid, ProjectAsset.project_id == p.id))
    if not a or (is_client(user) and a.status != "approved"):
        raise HTTPException(404, "Arquivo não encontrado.")
    return a


@r.get("/projects/{project_id}/assets/{aid}/download")
def download(p: P, aid: uuid.UUID, db: DB, user: Me):
    a = _asset(db, p, aid, user)
    audit.record(db, "asset.downloaded", user=user, project_id=p.id, target=a.id, name=a.name)
    return Response(store().get(a.storage_key), media_type=a.media_type, headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(a.name)}"})


@r.post("/projects/{project_id}/assets/{aid}/approval", status_code=201)
def asset_approval(p: P, aid: uuid.UUID, db: DB, user: Operate):
    a = _asset(db, p, aid, user)
    if a.status == "approved":
        raise HTTPException(409, "Este arquivo já está aprovado.")
    _no_duplicate(db, p.id, "asset_ids", aid)
    x = approvals.request(db, project_id=p.id, kind="architectural_final", title=f"{a.name} v{a.version}", reason="Aprovar este arquivo como origem definitiva do projeto.", payload={"asset_ids": [str(a.id)]}, user=user)
    return {"id": str(x.id)}


def _no_duplicate(db, pid, key, i):
    if db.scalar(select(Approval.id).where(Approval.project_id == pid, Approval.status == "pending", Approval.payload[key].contains([str(i)]))):
        raise HTTPException(409, "Já existe uma aprovação pendente para este item.")


# --- Documentos --------------------------------------------------------------
def _client_docs(db, pid) -> set[str]:
    return {d for a in db.scalars(select(Approval).where(Approval.project_id == pid, Approval.kind == "client_presentation", Approval.status == "pending")) for d in a.payload.get("document_ids", [])}


@r.get("/projects/{project_id}/documents")
def documents(p: P, db: DB, user: Me):
    q = select(Document).where(Document.project_id == p.id)
    q = q.where(Document.status == "approved") if is_client(user) else q.where(Document.status != "superseded")
    return [row(d, "id", "title", "folder", "version", "status", "author_agent", "created_at") for d in db.scalars(q.order_by(Document.created_at.desc()))]


@r.get("/projects/{project_id}/documents/{did}")
def document(p: P, did: uuid.UUID, db: DB, user: Me):
    d = db.scalar(select(Document).where(Document.id == did, Document.project_id == p.id))
    if not d or (is_client(user) and d.status != "approved" and str(d.id) not in _client_docs(db, p.id)):
        raise HTTPException(404, "Documento não encontrado.")
    hist = [] if is_client(user) else [row(x, "id", "version", "status", "created_at") for x in db.scalars(select(Document).where(Document.project_id == p.id, Document.slug == d.slug).order_by(Document.version.desc()))]
    return row(d, "id", "title", "folder", "version", "status", "content", "author_agent", "created_at", versions=hist)


class DocIn(Body):
    title: str = Field(min_length=3, max_length=200)
    folder: Literal[tuple(FOLDERS)] = "documents"
    content: str = Field(min_length=10, max_length=200_000)


@r.post("/projects/{project_id}/documents", status_code=201)
def add_document(p: P, b: DocIn, db: DB, user: Operate):
    d = engine.save_document(db, project_id=p.id, title=b.title, folder=b.folder, content=b.content, user=user)
    return {"id": str(d.id), "version": d.version}


class ApprovalIn(Body):
    kind: Literal[tuple(approvals.KINDS)]
    reason: str = Field(min_length=5, max_length=2000)


@r.post("/projects/{project_id}/documents/{did}/approval", status_code=201)
def document_approval(p: P, did: uuid.UUID, b: ApprovalIn, db: DB, user: Operate):
    d = db.scalar(select(Document).where(Document.id == did, Document.project_id == p.id))
    if not d:
        raise HTTPException(404, "Documento não encontrado.")
    if d.status not in ("draft", "rejected"):
        raise HTTPException(409, "Só rascunhos podem ser enviados para aprovação.")
    _no_duplicate(db, p.id, "document_ids", did)
    d.status = "draft"
    x = approvals.request(db, project_id=p.id, kind=b.kind, title=f"{d.title} v{d.version}", reason=b.reason, payload={"document_ids": [str(d.id)]}, user=user)
    return {"id": str(x.id)}


# --- Memória -----------------------------------------------------------------
@r.get("/projects/{project_id}/memory")
def project_memory(p: P, db: DB, user: Staff, q: str = ""):
    items = memory.search_project(db, p.id, q, 30) if q.strip() else db.scalars(select(ProjectMemory).where(ProjectMemory.project_id == p.id, ProjectMemory.active).order_by(ProjectMemory.created_at.desc()).limit(200))
    return [row(m, "id", "kind", "content", "source", "confidence", "created_at") for m in items]


class MemoryIn(Body):
    content: str = Field(min_length=5, max_length=1500)
    kind: Literal["fact", "preference", "decision"] = "fact"


@r.post("/projects/{project_id}/memory", status_code=201)
def add_memory(p: P, b: MemoryIn, db: DB, user: Can("memory.manage")):
    m = memory.remember(db, p.id, b.content, kind=b.kind, source=f"Registro de {user.name}")
    audit.record(db, "memory.added", user=user, project_id=p.id, target=m.id)
    return {"id": str(m.id)}


@r.put("/projects/{project_id}/memory/{mid}")
def correct_memory(p: P, mid: uuid.UUID, b: MemoryIn, db: DB, user: Can("memory.manage")):
    m = db.scalar(select(ProjectMemory).where(ProjectMemory.id == mid, ProjectMemory.project_id == p.id, ProjectMemory.active))
    if not m:
        raise HTTPException(404, "Registro não encontrado.")
    n = memory.correct(db, m, b.content, f"Correção de {user.name}")
    audit.record(db, "memory.corrected", user=user, project_id=p.id, target=mid, replacement=str(n.id))
    return {"id": str(n.id)}


# --- Cronograma e orçamento --------------------------------------------------
class ScheduleRow(Body):
    key: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=2, max_length=200)
    duration_days: int = Field(ge=0, le=3650)
    depends_on: list[str] = []
    progress: int = Field(0, ge=0, le=100)


def _schedule(db, p):
    db.expire_all()  # os números como o banco guardou
    items = [row(i, "key", "name", "duration_days", "depends_on", "progress") for i in db.scalars(select(ScheduleItem).where(ScheduleItem.project_id == p.id).order_by(ScheduleItem.position))]
    return {"start_date": p.start_date, **_revisable(db, p, "schedule.updated", items), **(critical_path(items) if items else {"total_days": 0, "critical_path": [], "activities": []})}


@r.get("/projects/{project_id}/schedule")
def schedule(p: P, db: DB, user: Staff):
    return _schedule(db, p)


@r.put("/projects/{project_id}/schedule")
def set_schedule(p: P, b: list[ScheduleRow], db: DB, user: Operate, revision: str):
    if len(b) > 300:
        raise HTTPException(422, "Use até 300 atividades.")
    if b:
        try:
            critical_path([x.model_dump() for x in b])
        except ToolError as e:
            raise HTTPException(422, str(e)) from e
    _hold(db, p)
    _same(revision, _schedule(db, p), "O cronograma")
    db.execute(delete(ScheduleItem).where(ScheduleItem.project_id == p.id))
    db.add_all([ScheduleItem(project_id=p.id, position=n, **x.model_dump()) for n, x in enumerate(b)])
    db.flush()
    audit.record(db, "schedule.updated", user=user, project_id=p.id, activities=len(b))
    db.flush()
    emit(db, "schedule.updated", p.id)
    return _schedule(db, p)


class BudgetRow(Body):
    category: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=2, max_length=240)
    quantity: float = Field(ge=0, le=1e9)
    unit: str = Field(min_length=1, max_length=20)
    unit_cost: float | None = Field(None, ge=0, le=1e10)
    source: str = Field("", max_length=200)


def _budget(db, p):
    db.expire_all()
    items = [row(i, "category", "description", "quantity", "unit", "unit_cost", "source") for i in db.scalars(select(BudgetItem).where(BudgetItem.project_id == p.id).order_by(BudgetItem.position))]
    return {"items": items, "summary": cost_summary(items), **_revisable(db, p, "budget.updated", items)}


@r.get("/projects/{project_id}/budget")
def budget(p: P, db: DB, user: Staff):
    return _budget(db, p)


@r.put("/projects/{project_id}/budget")
def set_budget(p: P, b: list[BudgetRow], db: DB, user: Operate, revision: str):
    if len(b) > 1000:
        raise HTTPException(422, "Use até 1000 itens.")
    if bad := [x.description for x in b if x.unit_cost is not None and not x.source]:
        raise HTTPException(422, f"Informe a fonte do custo de: {', '.join(bad[:5])}.")
    _hold(db, p)
    _same(revision, _budget(db, p), "O orçamento")
    db.execute(delete(BudgetItem).where(BudgetItem.project_id == p.id))
    db.add_all([BudgetItem(project_id=p.id, position=n, **x.model_dump()) for n, x in enumerate(b)])
    db.flush()
    audit.record(db, "budget.updated", user=user, project_id=p.id, items=len(b))
    db.flush()
    emit(db, "budget.updated", p.id)
    return _budget(db, p)


# --- NEXUS: pedidos, workflows e tarefas -------------------------------------
class RequestIn(Body):
    text: str = Field(min_length=10, max_length=6000)


@r.post("/projects/{project_id}/requests", status_code=201)
def ask_nexus(p: P, b: RequestIn, db: DB, user: Operate):
    if p.status != "active":
        raise HTTPException(409, "O projeto não está ativo.")
    out = router.handle(db, p, b.text, user)
    if not out["tasks"]:
        raise HTTPException(422, "Nenhum agente reconheceu o pedido. Descreva a entrega que você espera.")
    return {"method": out["method"], "tasks": [task_view(t) for t in out["tasks"]]}


@r.post("/projects/{project_id}/workflows/{workflow_id}", status_code=201)
def start(p: P, workflow_id: str, db: DB, user: Operate):
    ex = engine.start_workflow(db, p, workflow_id, user)
    return {"id": str(ex.id)}


def task_view(t: Task, **extra) -> dict:
    return row(t, "id", "project_id", "workflow_execution_id", "parent_id", "step_key", "sequence", "title", "agent_id", "executor", "tier", "status", "status_reason", "approval_kind", "attempts", "max_attempts",
               "created_at", "updated_at", "finished_at", **extra)


@r.get("/tasks")
def tasks(db: DB, user: Staff, project_id: uuid.UUID | None = None, status: str = "", limit: Annotated[int, Query(ge=1)] = 200):
    q = select(Task, Project.name).join(Project, Project.id == Task.project_id).where(Task.project_id.in_(visible_projects(user).with_only_columns(Project.id)))
    if project_id:
        q = q.where(Task.project_id == project_id)
    if status:
        q = q.where(Task.status.in_(status.split(",")))
    rows = db.execute(q.order_by(Task.created_at.desc(), Task.sequence).limit(min(limit, 500))).all()
    deps = {}
    for a, b in db.execute(select(TaskDependency.task_id, TaskDependency.depends_on).where(TaskDependency.task_id.in_([t.id for t, _ in rows]))):
        deps.setdefault(a, []).append(str(b))
    return [task_view(t, project=n, depends_on=deps.get(t.id, [])) for t, n in rows]


def _task(db, user, tid) -> Task:
    t = db.get(Task, tid)
    if not t:
        raise HTTPException(404, "Tarefa não encontrada.")
    project_or_404(db, user, t.project_id)
    return engine.lock(db, tid)


@r.get("/tasks/{tid}")
def task(tid: uuid.UUID, db: DB, user: Staff):
    t = db.get(Task, tid)
    if not t:
        raise HTTPException(404, "Tarefa não encontrada.")
    p = project_or_404(db, user, t.project_id)
    deps = db.scalars(select(Task).join(TaskDependency, TaskDependency.depends_on == Task.id).where(TaskDependency.task_id == t.id))
    who = {str(u.id): u.name for u in db.scalars(select(User))}
    ev = db.scalars(select(TaskEvent).where(TaskEvent.task_id == t.id).order_by(TaskEvent.id))
    appr = db.scalar(select(Approval.id).where(Approval.task_id == t.id, Approval.status == "pending"))
    a = db.get(Agent, t.agent_id) if t.agent_id else None
    return task_view(t, project=p.name, agent=a.title if a else None, objective=t.objective, deliverable=t.deliverable, acceptance_criteria=t.acceptance_criteria, inputs=t.inputs, tool=t.tool,
                     questions=t.context.get("questions", []), answers=t.context.get("answers", []), revisions=t.context.get("revisions", []), result=t.result, approval_id=str(appr) if appr else None,
                     collaborators=t.collaborators, dependencies=[row(d, "id", "title", "status") for d in deps],
                     events=[row(e, "from_status", "to_status", "note", "created_at", actor=who.get(e.actor, e.actor)) for e in ev],
                     executions=[row(e, "id", "agent_id", "attempt", "status", "model", "skills_used", "steps", "error", "started_at", "finished_at")
                                 for e in db.scalars(select(AgentExecution).where(AgentExecution.task_id == t.id).order_by(AgentExecution.started_at.desc()))])


class Text(Body):
    text: str = Field(min_length=2, max_length=8000)


@r.post("/tasks/{tid}/answer")
def answer(tid: uuid.UUID, b: Text, db: DB, user: Operate):
    t = _task(db, user, tid)
    engine.answer(db, t, user, b.text)
    return task_view(t)


class Criterion(Body):
    criterion: str
    met: bool
    evidence: str = ""


class Submission(Body):
    summary: str = Field(min_length=5, max_length=2000)
    deliverable: str = Field(min_length=40, max_length=200_000)
    assumptions: list[str] = []
    open_points: list[str] = []
    sources: list[str] = []
    confidence: Literal["baixa", "média", "alta"] = "média"
    criteria_check: list[Criterion] = []


@r.post("/tasks/{tid}/submit")
def submit(tid: uuid.UUID, b: Submission, db: DB, user: Operate):
    t = _task(db, user, tid)
    engine.manual_submit(db, t, user, {**b.model_dump(), "blocking_questions": []})
    return task_view(t)


@r.post("/tasks/{tid}/retry")
def retry(tid: uuid.UUID, db: DB, user: Operate):
    t = _task(db, user, tid)
    engine.retry(db, t, user)
    audit.record(db, "task.retried", user=user, project_id=t.project_id, target=t.id)
    return task_view(t)


@r.post("/tasks/{tid}/cancel")
def cancel(tid: uuid.UUID, b: Text, db: DB, user: Operate):
    t = _task(db, user, tid)
    engine.cancel(db, t, user, b.text)
    return task_view(t)


# --- Aprovações --------------------------------------------------------------
@r.get("/approvals")
def list_approvals(db: DB, user: Me, status: Literal["pending", "decided"] = "pending", project_id: uuid.UUID | None = None):
    q = select(Approval, Project.name).join(Project, Project.id == Approval.project_id).where(Approval.project_id.in_(visible_projects(user).with_only_columns(Project.id)))
    q = q.where(Approval.status == "pending") if status == "pending" else q.where(Approval.status.in_(("approved", "rejected")))
    if project_id:
        q = q.where(Approval.project_id == project_id)
    if is_client(user):
        q = q.where(Approval.kind == "client_presentation")
    rows = db.execute(q.order_by(Approval.created_at.desc()).limit(200)).all()
    ids = {d for a, _ in rows for d in a.payload.get("document_ids", [])}
    docs = {str(d.id): row(d, "id", "title", "version", "status") for d in db.scalars(select(Document).where(Document.id.in_(ids)))} if ids else {}
    fids = {d for a, _ in rows for d in a.payload.get("asset_ids", [])}
    files = {str(d.id): row(d, "id", "name", "version", "status") for d in db.scalars(select(ProjectAsset).where(ProjectAsset.id.in_(fids)))} if fids else {}
    who = {u.id: u.name for u in db.scalars(select(User))}
    return [row(a, "id", "project_id", "task_id", "kind", "title", "reason", "status", "requested_by_agent", "justification", "created_at", "decided_at", project=n, kind_name=approvals.KINDS[a.kind][0],
                requested_by=who.get(a.requested_by_user), decided_by=who.get(a.decided_by), blocked_reason=approvals.may_decide(user, a.kind), experience_id=a.payload.get("experience_id"),
                documents=[docs[d] for d in a.payload.get("document_ids", []) if d in docs], assets=[files[d] for d in a.payload.get("asset_ids", []) if d in files]) for a, n in rows]


class Decision(Body):
    approve: bool
    justification: str = Field("", max_length=4000)


@r.post("/approvals/{aid}/decision")
def decide(aid: uuid.UUID, b: Decision, db: DB, user: Me):
    pid = db.scalar(select(Approval.project_id).where(Approval.id == aid))
    if not pid:
        raise HTTPException(404, "Aprovação não encontrada.")
    project_or_404(db, user, pid)
    a = approvals.decide(db, user, aid, b.approve, b.justification)
    return row(a, "id", "status", "decided_at")


# --- Experiências ------------------------------------------------------------
def _exp_view(e: Experience, user, **extra) -> dict:
    d = row(e, "id", "project_id", "version", "status", "fidelity", "created_at", "published_at", levels=list(e.files["plans"]), **extra)
    return d if is_client(user) else {**d, "report": e.report}


@r.get("/experiences")
def experiences(db: DB, user: Me, project_id: uuid.UUID | None = None):
    q = select(Experience, Project.name).join(Project, Project.id == Experience.project_id).where(Experience.project_id.in_(visible_projects(user).with_only_columns(Project.id)))
    if project_id:
        q = q.where(Experience.project_id == project_id)
    if is_client(user):
        q = q.where(Experience.status == "published")
    return [_exp_view(e, user, project=n) for e, n in db.execute(q.order_by(Experience.created_at.desc()).limit(200))]


class BuildIn(Body):
    asset_id: uuid.UUID | None = None


@r.post("/projects/{project_id}/experiences", status_code=201)
def build(p: P, b: BuildIn, db: DB, user: Operate):
    try:
        src = _asset(db, p, b.asset_id, user) if b.asset_id else latest_model(db, p.id)
        e = build_experience(db, p, src, user=user)
    except (ToolError, FileRejected) as x:
        raise HTTPException(422, str(x)) from x
    return _exp_view(e, user, project=p.name)


def _exp(db, user, eid) -> Experience:
    e = db.get(Experience, eid)
    if not e:
        raise HTTPException(404, "Experiência não encontrada.")
    project_or_404(db, user, e.project_id)
    if is_client(user) and e.status != "published":
        raise HTTPException(404, "Experiência não encontrada.")
    return e


@r.get("/experiences/{eid}")
def experience(eid: uuid.UUID, db: DB, user: Me):
    e = _exp(db, user, eid)
    return _exp_view(e, user, project=db.get(Project, e.project_id).name)


def _file(db, e, aid, media, **headers):
    a = db.get(ProjectAsset, uuid.UUID(aid))
    # Cada versão é imutável: o navegador pode guardar, mas só para este usuário
    return Response(store().get(a.storage_key), media_type=media, headers={"Cache-Control": "private, max-age=86400, immutable", **headers})


@r.get("/experiences/{eid}/scene")
def scene(eid: uuid.UUID, db: DB, user: Me):
    e = _exp(db, user, eid)
    a = db.get(ProjectAsset, uuid.UUID(e.files["scene"]))
    d = json.loads(store().get(a.storage_key))
    p = db.get(Project, e.project_id)
    from ..vis import styles
    d["styles"], d["material_roles"] = styles.for_project(p.briefing), styles.ROLES  # a assinatura acompanha o briefing atual
    return d


@r.get("/experiences/{eid}/model.glb")
def model(eid: uuid.UUID, db: DB, user: Me):
    e = _exp(db, user, eid)
    return _file(db, e, e.files["model"], "model/gltf-binary")


@r.get("/experiences/{eid}/plans/{level}.svg")
def plan(eid: uuid.UUID, level: str, db: DB, user: Me):
    e = _exp(db, user, eid)
    if level not in e.files["plans"]:
        raise HTTPException(404, "Planta não encontrada.")
    return _file(db, e, e.files["plans"][level], "image/svg+xml", **{"Content-Security-Policy": "sandbox; default-src 'none'; style-src 'unsafe-inline'"})


@r.post("/experiences/{eid}/publication", status_code=201)
def publication(eid: uuid.UUID, db: DB, user: Operate):
    e = _exp(db, user, eid)
    if e.status != "ready":
        raise HTTPException(409, "Só uma versão aprovada nos testes e ainda não publicada pode ser enviada para publicação.")
    if db.scalar(select(Approval.id).where(Approval.status == "pending", Approval.payload["experience_id"].astext == str(eid))):
        raise HTTPException(409, "Já existe um pedido de publicação para esta versão.")
    x = approvals.request(db, project_id=e.project_id, kind="publication", title=f"Publicar experiência v{e.version}",
                          reason="Prévia aproximada: a origem ainda não foi aprovada ou está incompleta." if e.fidelity != "source_faithful" else "Versão fiel ao modelo aprovado.", payload={"experience_id": str(e.id)}, user=user)
    return {"id": str(x.id)}
