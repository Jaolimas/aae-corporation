"""AAE NEXUS: criação de tarefas, estados, dependências, validação de resultados e workflows."""
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import exists, func, select, update
from sqlalchemy.orm import Session, aliased

from .. import audit
from ..db.models import (Agent, AgentExecution, Approval, Document, Experience, Notification, Project, ProjectVersion, Task,
                         TaskDependency, TaskEvent, User, WorkflowExecution)
from ..registry import registry
from ..storage import slugify, store
from . import approvals
from .events import emit

LEASE = timedelta(minutes=5)
MAX_HANDOFF_DEPTH = 2
OPEN = ("queued", "assigned", "running", "waiting_for_input", "waiting_for_approval", "blocked", "failed", "rejected", "approved")

TRANSITIONS = {
    "queued": {"assigned", "blocked", "cancelled", "waiting_for_approval", "running"},
    "assigned": {"running", "queued", "cancelled"},
    "running": {"waiting_for_input", "waiting_for_approval", "completed", "failed", "blocked", "queued", "cancelled"},
    "waiting_for_input": {"queued", "running", "cancelled"},
    "waiting_for_approval": {"approved", "rejected", "cancelled"},
    "approved": {"completed"},
    "rejected": {"queued", "cancelled"},
    "blocked": {"queued", "running", "cancelled"},
    "failed": {"queued", "running", "cancelled"},
    "completed": {"queued"},  # só para retrabalho após rejeição
    "cancelled": set(),
}


def now():
    return datetime.now(timezone.utc)


def lock(db: Session, task_id) -> Task:
    t = db.scalar(select(Task).where(Task.id == task_id).with_for_update().execution_options(populate_existing=True))
    if not t:
        raise HTTPException(404, "Tarefa não encontrada.")
    return t


def transition(db: Session, t: Task, to: str, actor: str, note: str = "") -> None:
    if to not in TRANSITIONS[t.status]:
        raise HTTPException(409, f"A tarefa está em '{t.status}' e não pode passar para '{to}'.")
    db.add(TaskEvent(task_id=t.id, from_status=t.status, to_status=to, actor=actor, note=note[:4000]))
    t.status, t.status_reason = to, note[:4000] or None
    if to not in ("assigned", "running"):
        t.lease_until = None
    t.finished_at = now() if to in ("completed", "cancelled") else None
    db.flush()
    emit(db, "task.updated", t.project_id, id=t.id, status=to, agent_id=t.agent_id)


def create_task(db: Session, project_id, *, title, objective, deliverable, agent_id=None, depends_on=(), actor="nexus",
                user: User | None = None, **kw) -> Task:
    if agent_id:
        a = registry().agents.get(agent_id)
        if not a:
            raise ValueError(f"Agente inexistente: {agent_id}")
        kw.setdefault("folder", a.folder)
        kw.setdefault("tier", a.tier)
        kw.setdefault("collaborators", a.collaborators)
    criteria = kw.pop("acceptance_criteria", None) or ["Responde ao objetivo", "Premissas e dados ausentes estão declarados"]
    t = Task(project_id=project_id, title=title[:240], objective=objective, deliverable=deliverable, agent_id=agent_id,
             acceptance_criteria=criteria, created_by=user.id if user else None, **kw)
    db.add(t)
    db.flush()
    for d in set(depends_on):
        db.add(TaskDependency(task_id=t.id, depends_on=d))
    db.add(TaskEvent(task_id=t.id, to_status="queued", actor=str(user.id) if user else actor, note="Tarefa criada"))
    db.flush()
    emit(db, "task.created", project_id, id=t.id, agent_id=agent_id)
    return t


def snapshot(db: Session, p: Project, change: str, user: User | None = None) -> None:
    db.flush()
    p.version += 1
    db.add(ProjectVersion(project_id=p.id, version=p.version, change=change, user_id=user.id if user else None,
                          snapshot={"name": p.name, "status": p.status, "phase": p.phase, "briefing": p.briefing,
                                    "latitude": p.latitude, "longitude": p.longitude}))
    db.flush()


# --- Workflows ---------------------------------------------------------------
def start_workflow(db: Session, p: Project, workflow_id: str, user: User) -> WorkflowExecution:
    w = registry().workflows.get(workflow_id)
    if not w:
        raise HTTPException(404, "Workflow não encontrado.")
    if p.status != "active":
        raise HTTPException(409, "O projeto não está ativo.")
    db.execute(select(Project.id).where(Project.id == p.id).with_for_update())
    if db.scalar(select(WorkflowExecution.id).where(WorkflowExecution.project_id == p.id, WorkflowExecution.workflow_id == workflow_id,
                                                     WorkflowExecution.status == "running")):
        raise HTTPException(409, "Este workflow já está em andamento neste projeto.")
    ex = WorkflowExecution(workflow_id=workflow_id, project_id=p.id, started_by=user.id)
    db.add(ex)
    db.flush()
    ids: dict[str, uuid.UUID] = {}
    for n, s in enumerate(w["steps"], 1):
        kw = {k: s[k] for k in ("executor", "tool", "tier", "acceptance_criteria") if k in s}
        t = create_task(db, p.id, title=s["title"], objective=s["objective"], deliverable=s["deliverable"], agent_id=s.get("agent"),
                        depends_on=[ids[d] for d in s["depends_on"]], user=user, step_key=s["key"], sequence=n,
                        workflow_execution_id=ex.id, approval_kind=s.get("approval"), **kw)
        ids[s["key"]] = t.id
    p.phase = workflow_id
    snapshot(db, p, f"Workflow iniciado: {w['name']}", user)
    audit.record(db, "workflow.started", user=user, project_id=p.id, target=ex.id, workflow=workflow_id)
    emit(db, "workflow.started", p.id, id=ex.id)
    promote_human_steps(db)
    return ex


def _refresh_execution(db: Session, t: Task) -> None:
    if not t.workflow_execution_id:
        return
    db.flush()
    ex = db.scalar(select(WorkflowExecution).where(WorkflowExecution.id == t.workflow_execution_id).with_for_update())
    states = set(db.scalars(select(Task.status).where(Task.workflow_execution_id == ex.id)))
    if ex.status == "running" and states <= {"completed", "cancelled"}:
        ex.status = "completed" if states == {"completed"} else "cancelled"
        ex.finished_at = now()
        w = registry().workflows[ex.workflow_id]
        names = ", ".join(registry().workflows[n]["name"] for n in w["next"])
        db.add(Notification(project_id=ex.project_id, link=f"/projects/{ex.project_id}",
                            title=f"{w['name']} {'concluído' if ex.status == 'completed' else 'encerrado'}." + (f" Próximo: {names}." if names and ex.status == "completed" else "")))
        audit.record(db, f"workflow.{ex.status}", project_id=ex.project_id, target=ex.id, workflow=ex.workflow_id)
        emit(db, "workflow.finished", ex.project_id, id=ex.id, status=ex.status)


# --- Fila --------------------------------------------------------------------
def _deps_done():
    dep = aliased(Task)
    return ~exists().where(TaskDependency.task_id == Task.id, TaskDependency.depends_on == dep.id, dep.status != "completed")


def claim(db: Session) -> Task | None:
    """Reserva a próxima tarefa pronta. SKIP LOCKED permite vários workers sem duplicar trabalho."""
    t = db.scalar(select(Task).join(Project, Project.id == Task.project_id).join(Agent, Agent.id == Task.agent_id).where(
        Task.status == "queued", Task.executor != "human", Task.run_after <= func.now(), Project.status == "active",
        Agent.status == "active", _deps_done()).order_by(Task.created_at, Task.sequence).limit(1).with_for_update(skip_locked=True, of=Task))
    if not t:
        return None
    transition(db, t, "assigned", "nexus", f"Atribuída a {t.agent_id}")
    t.lease_until = now() + LEASE
    db.flush()
    return t


def begin(db: Session, t: Task) -> None:
    transition(db, t, "running", t.agent_id or "nexus")
    t.attempts += 1
    t.lease_until = now() + LEASE


def renew(db: Session, task_id) -> bool:
    r = db.execute(update(Task).where(Task.id == task_id, Task.status == "running").values(lease_until=now() + LEASE))
    return r.rowcount == 1


def recover_expired(db: Session) -> int:
    rows = db.scalars(select(Task).where(Task.status.in_(("assigned", "running")), Task.lease_until < func.now())
                      .with_for_update(skip_locked=True)).all()
    for t in rows:
        if t.status == "assigned":
            transition(db, t, "queued", "nexus", "Execução interrompida antes de começar")
        else:
            db.execute(update(AgentExecution).where(AgentExecution.task_id == t.id, AgentExecution.status == "running")
                       .values(status="failed", finished_at=now(), error="A execução foi interrompida (worker parou)."))
            fail(db, t, "A execução foi interrompida (worker parou).")
    return len(rows)


def promote_human_steps(db: Session) -> int:
    rows = db.scalars(select(Task).where(Task.status == "queued", Task.executor == "human", _deps_done())
                      .with_for_update(skip_locked=True)).all()
    for t in rows:
        _ask_approval(db, t)
    return len(rows)


# --- Resultado ---------------------------------------------------------------
def fail(db: Session, t: Task, reason: str, retry=True) -> None:
    """Repete com espera crescente até max_attempts; depois, falha visível."""
    if retry and t.attempts < t.max_attempts:
        transition(db, t, "queued", "nexus", f"Nova tentativa ({t.attempts}/{t.max_attempts}): {reason}")
        t.run_after = now() + timedelta(seconds=15 * 4 ** (t.attempts - 1))
        return
    transition(db, t, "failed", "nexus", reason)
    db.add(Notification(project_id=t.project_id, level="error", title=f"Tarefa falhou: {t.title}"[:240], link=f"/operations?task={t.id}"))


def block(db: Session, t: Task, reason: str) -> None:
    transition(db, t, "blocked", "nexus", reason)
    title = f"Tarefa bloqueada: {t.title}"[:240]
    db.add(Notification(project_id=t.project_id, level="warning", title=title, link=f"/operations?task={t.id}"))


def ask_input(db: Session, t: Task, questions: list[str]) -> None:
    t.context = {**t.context, "questions": questions}
    transition(db, t, "waiting_for_input", t.agent_id or "nexus", " ".join(questions))
    db.add(Notification(project_id=t.project_id, level="warning", title=f"Informação necessária: {t.title}"[:240], link=f"/operations?task={t.id}"))


def result_problems(t: Task, r: dict) -> list[str]:
    """Verificação do NEXUS antes de liberar a próxima etapa."""
    out = []
    if len((r.get("deliverable") or "").strip()) < 40:
        out.append("O entregável está vazio ou curto demais.")
    if not (r.get("summary") or "").strip():
        out.append("Falta o resumo.")
    checks = {c.get("criterion"): c for c in r.get("criteria_check", [])}
    for c in t.acceptance_criteria:
        got = checks.get(c)
        if not got:
            out.append(f"Critério não verificado: {c}")
        elif not got.get("met"):
            out.append(f"Critério não atendido: {c}. {got.get('evidence', '')}".strip())
    return out


def save_document(db: Session, *, project_id, title, folder, content, task_id=None, agent=None, user: User | None = None) -> Document:
    slug = slugify(title)
    db.execute(select(func.pg_advisory_xact_lock(func.hashtext(f"doc/{project_id}/{slug}"))))
    v = (db.scalar(select(func.max(Document.version)).where(Document.project_id == project_id, Document.slug == slug)) or 0) + 1
    while store().exists(key := f"{project_id}/{folder}/{slug}.v{v}.md"):  # nunca grava por cima de um arquivo enviado
        v += 1
    db.execute(update(Document).where(Document.project_id == project_id, Document.slug == slug,
                                      Document.status.in_(("draft", "in_review", "rejected"))).values(status="superseded"))
    d = Document(project_id=project_id, task_id=task_id, slug=slug, title=title[:240], folder=folder, version=v, content=content,
                 author_agent=agent, author_user=user.id if user else None)
    db.add(d)
    db.flush()
    store().put(key, content.encode())
    audit.record(db, "document.created", user=user, agent=agent, project_id=project_id, target=d.id, title=title, version=v)
    return d


def submit(db: Session, t: Task, result: dict, *, user: User | None = None) -> None:
    """Recebe o resultado estruturado de um agente, ferramenta ou pessoa. A tarefa deve estar em 'running'."""
    actor = str(user.id) if user else t.agent_id or "nexus"
    if not user and (qs := [q for q in result.get("blocking_questions", []) if q.strip()]):
        t.result = result
        return ask_input(db, t, qs)
    if t.executor != "tool" and (problems := result_problems(t, result)):
        if user:
            raise HTTPException(422, " ".join(problems))
        t.context = {**t.context, "revisions": [*t.context.get("revisions", []), {"from": "nexus", "note": " ".join(problems)}][-5:]}
        return fail(db, t, " ".join(problems))
    author = {"user": user} if user else {"agent": t.agent_id}
    doc = save_document(db, project_id=t.project_id, title=t.title, folder=t.folder, content=render(t, result, user), task_id=t.id, **author)
    t.result = {**result, "document_id": str(doc.id)}
    audit.record(db, "task.delivered", project_id=t.project_id, target=t.id, title=t.title, step=t.step_key,
                 confidence=result.get("confidence"), **author)
    if t.approval_kind:
        return _ask_approval(db, t)
    transition(db, t, "completed", actor, result.get("summary", ""))
    _refresh_execution(db, t)
    promote_human_steps(db)


def render(t: Task, r: dict, user: User | None) -> str:
    who = f"{user.name} (entrega manual)" if user else t.agent_id
    def sec(title, items):
        return f"\n\n## {title}\n\n" + "\n".join(f"- {i}" for i in items) if items else ""
    return (f"# {t.title}\n\n> Documento preliminar. Autor: {who}. Confiança: {r.get('confidence', 'não informada')}.\n\n"
            f"{r.get('summary', '')}\n\n{r['deliverable']}{sec('Premissas', r.get('assumptions'))}"
            f"{sec('Pendências', r.get('open_points'))}{sec('Fontes', r.get('sources'))}\n")


def _latest_docs(db: Session, t: Task) -> list[str]:
    own = [t.result["document_id"]] if t.result and t.result.get("document_id") else []
    if not t.workflow_execution_id:
        return own
    w = registry().workflows[db.get(WorkflowExecution, t.workflow_execution_id).workflow_id]
    later_gate = any(s.get("executor") == "human" and approvals.KINDS[s["approval"]][1] == "technical" for s in w["steps"])
    if t.executor != "human" and later_gate:
        return own  # o conjunto só é aprovado pelo profissional habilitado
    ids = db.scalars(select(Task.result["document_id"].astext).where(Task.workflow_execution_id == t.workflow_execution_id,
                                                                     Task.result.isnot(None), Task.id != t.id))
    return own + [i for i in ids if i]


def _ask_approval(db: Session, t: Task) -> None:
    payload = {"document_ids": _latest_docs(db, t) if t.approval_kind not in ("financial_commitment",) else []}
    if t.approval_kind == "publication":
        e = db.scalar(select(Experience.id).where(Experience.project_id == t.project_id).order_by(Experience.version.desc()).limit(1))
        payload = {"experience_id": str(e) if e else None}
    transition(db, t, "waiting_for_approval", t.agent_id or "nexus", approvals.KINDS[t.approval_kind][0])
    a = approvals.request(db, project_id=t.project_id, kind=t.approval_kind, title=t.title, reason=(t.result or {}).get("summary") or t.objective,
                          payload=payload, task_id=t.id, agent=t.agent_id)
    t.context = {**t.context, "approval_id": str(a.id)}


def rework(db: Session, t: Task, actor: str, note: str) -> None:
    t.context = {**t.context, "revisions": [*t.context.get("revisions", []), {"from": "revisão humana", "note": note}][-5:]}
    t.attempts, t.run_after = 0, now()
    transition(db, t, "queued", actor, f"Revisão solicitada: {note}")


def on_decision(db: Session, a: Approval, approve: bool, user: User) -> None:
    t = lock(db, a.task_id)
    if t.status != "waiting_for_approval" or a.kind != t.approval_kind or t.context.get("approval_id", str(a.id)) != str(a.id):
        # Pedido feito pelo agente no meio da tarefa: a decisão vira contexto da próxima execução e não conclui a etapa.
        t.context = {**t.context, "answers": [*t.context.get("answers", []),
                     {"question": f"Aprovação: {a.title}", "answer": ("Aprovado. " if approve else "Rejeitado. ") + (a.justification or "")}]}
        return
    actor, note = str(user.id), a.justification or ""
    if approve:
        transition(db, t, "approved", actor, note)
        transition(db, t, "completed", actor, note)
        _refresh_execution(db, t)
        promote_human_steps(db)
        return
    transition(db, t, "rejected", actor, note)
    # Volta para revisão todo trabalho cujo documento foi rejeitado: nenhum pode ser aprovado depois sem uma nova versão.
    ids = a.payload.get("document_ids") or []
    judged = [Task.workflow_execution_id == t.workflow_execution_id, Task.result["document_id"].astext.in_(ids)] if ids and t.workflow_execution_id else [
        Task.id.in_(select(TaskDependency.depends_on).where(TaskDependency.task_id == t.id))] if t.executor == "human" else None
    if judged:
        for d in db.scalars(select(Task).where(*judged, Task.id != t.id, Task.status == "completed").order_by(Task.sequence).with_for_update()).all():
            rework(db, d, actor, note)
    if t.executor == "human":
        transition(db, t, "queued", "nexus", "Aguardando revisão da etapa anterior")
    else:
        rework(db, t, actor, note)


# --- Ações humanas sobre tarefas ---------------------------------------------
def answer(db: Session, t: Task, user: User, text: str) -> None:
    if t.status != "waiting_for_input":
        raise HTTPException(409, "Esta tarefa não está aguardando informação.")
    q = " ".join(t.context.get("questions", []))
    t.context = {**{k: v for k, v in t.context.items() if k != "questions"},
                 "answers": [*t.context.get("answers", []), {"question": q, "answer": text}]}
    t.attempts, t.run_after = 0, now()
    transition(db, t, "queued", str(user.id), "Informação recebida")
    audit.record(db, "task.answered", user=user, project_id=t.project_id, target=t.id)


def retry(db: Session, t: Task, user: User) -> None:
    if t.status not in ("failed", "blocked"):
        raise HTTPException(409, "Só tarefas com falha ou bloqueadas podem ser repetidas.")
    t.attempts, t.run_after = 0, now()
    transition(db, t, "queued", str(user.id), "Repetição solicitada")


def cancel(db: Session, t: Task, user: User, reason: str) -> None:
    transition(db, t, "cancelled", str(user.id), reason)
    db.execute(update(Approval).where(Approval.task_id == t.id, Approval.status == "pending").values(status="cancelled"))
    # Quem depende desta tarefa nunca ficaria pronto: cancela em cadeia.
    for d in db.scalars(select(Task).join(TaskDependency, TaskDependency.task_id == Task.id)
                        .where(TaskDependency.depends_on == t.id, Task.status.notin_(("cancelled", "completed", "running", "approved"))).with_for_update(of=Task)).all():
        if d.status != "cancelled":
            cancel(db, d, user, f"Depende de '{t.title}', que foi cancelada")
    audit.record(db, "task.cancelled", user=user, project_id=t.project_id, target=t.id, reason=reason)
    _refresh_execution(db, t)


def manual_submit(db: Session, t: Task, user: User, result: dict) -> None:
    if t.executor == "human":
        raise HTTPException(409, "Esta etapa é uma decisão. Use a Central de aprovações.")
    pending = db.scalar(select(func.count()).select_from(TaskDependency).join(Task, Task.id == TaskDependency.depends_on)
                        .where(TaskDependency.task_id == t.id, Task.status != "completed"))
    if pending:
        raise HTTPException(409, "As etapas anteriores ainda não foram concluídas.")
    transition(db, t, "running", str(user.id), "Entrega manual")
    submit(db, t, result, user=user)
