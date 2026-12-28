"""Motor de aprovações. Só pessoas decidem; não existe caminho de decisão para agentes."""
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .. import audit
from ..db.models import Approval, Document, Experience, Notification, Project, ProjectAsset, ProjectMemory, User
from ..security.access import can, is_client
from .events import emit

# tipo: (nome, grupo de permissão)
KINDS = {
    "client_presentation": ("Decisão do cliente", "client"),
    "architectural_final": ("Projeto arquitetônico definitivo", "technical"),
    "engineering_final": ("Projetos estruturais e complementares", "technical"),
    "technical_document": ("Documento técnico definitivo", "technical"),
    "regulated_action": ("Ação legal ou regulamentada", "technical"),
    "financial_commitment": ("Compromisso financeiro", "financial"),
    "supplier_contract": ("Contratação de fornecedor", "financial"),
    "purchase": ("Compra", "financial"),
    "contract_signature": ("Assinatura de contrato", "financial"),
    "publication": ("Publicação de projeto", "publication"),
    "external_sharing": ("Compartilhamento externo", "publication"),
    "destructive_action": ("Ação destrutiva", "admin"),
}


def may_decide(user: User, kind: str) -> str | None:
    """Motivo pelo qual o usuário não pode decidir, ou None."""
    group = KINDS[kind][1]
    if not can(user, f"approvals.{group}"):
        return "Seu perfil não decide este tipo de aprovação."
    if group == "technical" and not user.professional_registration:
        return "Aprovação técnica exige registro profissional (CREA ou CAU) no seu cadastro."
    return None


def request(db: Session, *, project_id, kind: str, title: str, reason="", payload=None, task_id=None, agent=None, user=None) -> Approval:
    if kind not in KINDS:
        raise ValueError(f"Tipo de aprovação desconhecido: {kind}. Use um de: {', '.join(KINDS)}")
    a = Approval(project_id=project_id, kind=kind, title=title[:240], reason=reason, payload=payload or {}, task_id=task_id,
                 requested_by_agent=agent, requested_by_user=user.id if user else None)
    db.add(a)
    db.flush()
    ids = a.payload.get("document_ids") or []
    if ids:
        db.execute(update(Document).where(Document.id.in_(ids), Document.project_id == project_id, Document.status == "draft").values(status="in_review"))
    db.add(Notification(project_id=project_id, title=f"Aprovação pendente: {title}"[:240], link=f"/approvals?id={a.id}"))
    audit.record(db, "approval.requested", user=user, agent=agent, project_id=project_id, target=a.id, kind=kind, title=title)
    emit(db, "approval.requested", project_id, id=a.id)
    return a


def decide(db: Session, user: User, approval_id, approve: bool, justification: str) -> Approval:
    from . import engine

    a = db.scalar(select(Approval).where(Approval.id == approval_id).with_for_update())
    if not a:
        raise HTTPException(404, "Aprovação não encontrada.")
    if a.status != "pending":
        raise HTTPException(409, "Esta solicitação já foi decidida.")
    if is_client(user) and a.kind != "client_presentation":
        raise HTTPException(404, "Aprovação não encontrada.")
    if why := may_decide(user, a.kind):
        raise HTTPException(403, why)
    justification = justification.strip()
    if not approve and len(justification) < 5:
        raise HTTPException(422, "Explique o motivo da rejeição para orientar a revisão.")
    if approve and a.kind == "publication":
        _publish(db, a)
    a.status = "approved" if approve else "rejected"
    a.decided_by, a.decided_at, a.justification = user.id, datetime.now(timezone.utc), justification or None

    ids = a.payload.get("document_ids") or []
    docs = db.scalars(select(Document).where(Document.id.in_(ids), Document.project_id == a.project_id)).all() if ids else []
    for d in docs:
        if approve:
            db.execute(update(Document).where(Document.project_id == d.project_id, Document.slug == d.slug, Document.id != d.id,
                                              Document.status == "approved").values(status="superseded"))
        d.status = "approved" if approve else "rejected"
    if approve and (assets := a.payload.get("asset_ids")):
        db.execute(update(ProjectAsset).where(ProjectAsset.id.in_(assets), ProjectAsset.project_id == a.project_id).values(status="approved"))
    registration = f" (registro {user.professional_registration})" if KINDS[a.kind][1] == "technical" else ""
    db.add(ProjectMemory(project_id=a.project_id, kind="approval", source=f"aprovação {a.id}",
                         content=f"{KINDS[a.kind][0]} {'aprovada' if approve else 'rejeitada'}: {a.title}. "
                                 f"Decisão de {user.name}{registration}. {justification}".strip()))
    if approve and KINDS[a.kind][1] == "technical":
        engine.snapshot(db, db.get(Project, a.project_id), f"Aprovado: {a.title}", user)
    audit.record(db, "approval.approved" if approve else "approval.rejected", user=user, project_id=a.project_id, target=a.id,
                 kind=a.kind, title=a.title, justification=justification, registration=user.professional_registration)
    db.execute(update(Notification).where(Notification.link == f"/approvals?id={a.id}").values(resolved=True))
    if a.task_id:
        engine.on_decision(db, a, approve, user)
    emit(db, "approval.decided", a.project_id, id=a.id, status=a.status)
    return a


def _publish(db: Session, a: Approval) -> None:
    # Publica só a versão que foi pedida: uma gerada depois precisa de novo pedido
    eid = a.payload.get("experience_id")
    exp = db.scalar(select(Experience).where(Experience.project_id == a.project_id, Experience.id == eid)) if eid else None
    if not exp:
        raise HTTPException(409, "Este pedido não indica uma experiência deste projeto. Gere a experiência e peça a publicação da versão.")
    if exp.status == "failed":
        raise HTTPException(409, "A experiência falhou em teste crítico e não pode ser publicada.")
    db.execute(update(Experience).where(Experience.project_id == a.project_id, Experience.status == "published",
                                        Experience.id != exp.id).values(status="retired"))
    exp.status, exp.published_at = "published", datetime.now(timezone.utc)
