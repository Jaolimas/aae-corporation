"""Eventos em tempo real. Redis quando configurado; senão, LISTEN/NOTIFY do PostgreSQL."""
import json
import logging
import threading
import time

from sqlalchemy import text
from sqlalchemy import event as sa_event
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db.session import raw_dsn

CHANNEL = "aae_events"
log = logging.getLogger("aae.events")
_redis = None


def _redis_client():
    global _redis
    if _redis is None:
        import redis
        _redis = redis.Redis.from_url(get_settings().redis_url)
    return _redis


def emit(db: Session, kind: str, project_id=None, **data) -> None:
    """O evento só sai se a transação for confirmada."""
    payload = json.dumps({"type": kind, "project_id": str(project_id) if project_id else None, **data}, default=str)
    if not get_settings().redis_url:
        db.execute(text("SELECT pg_notify(:c, :p)"), {"c": CHANNEL, "p": payload})
        return

    def publish(_session):
        try:
            _redis_client().publish(CHANNEL, payload)
        except Exception:
            log.exception("falha ao publicar evento no Redis")
    sa_event.listen(db, "after_commit", publish, once=True)


def listen(callback, stop: threading.Event) -> None:
    """Bloqueia, chamando callback(dict) a cada evento. Reconecta sozinho."""
    while not stop.is_set():
        try:
            if get_settings().redis_url:
                ps = _redis_client().pubsub(ignore_subscribe_messages=True)
                ps.subscribe(CHANNEL)
                while not stop.is_set():
                    m = ps.get_message(timeout=1)
                    if m:
                        callback(json.loads(m["data"]))
            else:
                import psycopg
                with psycopg.connect(raw_dsn(), autocommit=True) as c:
                    c.execute(f"LISTEN {CHANNEL}")
                    while not stop.is_set():
                        for n in c.notifies(timeout=1):
                            callback(json.loads(n.payload))
        except Exception:
            if stop.is_set():
                return
            log.exception("canal de eventos caiu; reconectando")
            time.sleep(2)
