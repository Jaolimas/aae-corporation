"""Três camadas: tarefa (contexto da tarefa), projeto (isolada) e operacional (revisada por pessoas)."""
import logging

import httpx
from sqlalchemy import Text, func, or_, select
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db.models import EMBED_DIM, AgentMemory, ProjectMemory

log = logging.getLogger("aae.memory")


def embed(text: str) -> list[float] | None:
    s = get_settings()
    if not (s.embedding_model and s.ollama_base_url):
        return None
    try:
        r = httpx.post(f"{s.ollama_base_url.rstrip('/')}/api/embed", json={"model": s.embedding_model, "input": text}, timeout=30)
        r.raise_for_status()
        v = r.json()["embeddings"][0]
    except (httpx.HTTPError, KeyError, IndexError):
        log.warning("embeddings indisponíveis; usando busca textual")
        return None
    if len(v) != EMBED_DIM:
        log.error("o modelo de embeddings devolveu %s dimensões; o banco espera %s", len(v), EMBED_DIM)
        return None
    return v


def _query(text: str):
    # OR entre termos: a ordenação por relevância faz o resto
    return func.replace(func.plainto_tsquery("portuguese", text).cast(Text), "&", "|").cast(
        TSQUERY)


def _search(db: Session, model, where, text: str, limit: int):
    if vec := embed(text):
        rows = db.scalars(select(model).where(*where, model.embedding.isnot(None))
                          .order_by(model.embedding.cosine_distance(vec)).limit(limit)).all()
        if rows:
            return rows
    q = _query(text)
    return db.scalars(select(model).where(*where, model.search.op("@@")(q)).order_by(func.ts_rank(model.search, q).desc()).limit(limit)).all()


def remember(db: Session, project_id, content: str, *, kind="fact", source: str, confidence=1.0) -> ProjectMemory:
    m = ProjectMemory(project_id=project_id, kind=kind, content=content.strip(), source=source[:160],
                      confidence=max(0.0, min(1.0, confidence)), embedding=embed(content))
    db.add(m)
    db.flush()
    return m


def search_project(db: Session, project_id, text: str, limit=8) -> list[ProjectMemory]:
    return _search(db, ProjectMemory, [ProjectMemory.project_id == project_id, ProjectMemory.active], text, limit)


def search_operational(db: Session, agent_id: str, text: str, limit=4) -> list[AgentMemory]:
    return _search(db, AgentMemory, [AgentMemory.status == "active", or_(AgentMemory.agent_id == agent_id, AgentMemory.agent_id.is_(None))], text, limit)


def relevant(db: Session, project_id, agent_id: str, text: str) -> dict:
    """Decisões recentes sempre entram; o restante, por relevância."""
    recent = db.scalars(select(ProjectMemory).where(ProjectMemory.project_id == project_id, ProjectMemory.active,
                        ProjectMemory.kind.in_(("decision", "approval"))).order_by(ProjectMemory.created_at.desc()).limit(6)).all()
    found = {m.id: m for m in [*recent, *search_project(db, project_id, text)]}
    return {"project": list(found.values()), "operational": search_operational(db, agent_id, text)}


def correct(db: Session, m: ProjectMemory, content: str, source: str) -> ProjectMemory:
    """A memória errada é mantida, desativada e ligada à correção."""
    new = remember(db, m.project_id, content, kind=m.kind, source=source)
    m.active, m.corrected_by = False, new.id
    return new
