from sqlalchemy.orm import Session

from .db.models import AuditLog, User


def record(db: Session, action: str, *, user: User | None = None, agent: str | None = None, project_id=None,
           target="", **detail) -> None:
    kind, actor = ("user", str(user.id)) if user else ("agent", agent) if agent else ("system", "nexus")
    if user:
        detail.setdefault("user_name", user.name)
    db.add(AuditLog(actor_type=kind, actor=actor, action=action, project_id=project_id, target=str(target)[:160], detail=detail))
