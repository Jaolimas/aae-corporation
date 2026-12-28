"""Worker: recupera execuções perdidas, abre etapas humanas e executa tarefas prontas."""
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from .config import get_settings
from .db.models import Notification, Setting
from .db.session import session_scope
from .nexus import engine, runner
from .ops import beat, run_backup

log = logging.getLogger("aae.worker")


def tick() -> list:
    """Uma passada da fila. Devolve os ids reservados para execução."""
    with session_scope() as db:
        engine.recover_expired(db)
        engine.promote_human_steps(db)
    with session_scope() as db:
        t = engine.claim(db)
        return [t.id] if t else []


def drain(limit=200) -> int:
    """Executa tudo o que estiver pronto, em sequência. Usado em testes e na linha de comando."""
    n = 0
    while n < limit and (ids := tick()):
        for i in ids:
            runner.execute(i)
            n += 1
    return n


def _daily_backup() -> None:
    today = date.today().isoformat()
    with session_scope() as db:
        s = db.get(Setting, "last_auto_backup", with_for_update=True)
        if s and s.value["date"] == today:
            return
        db.merge(Setting(key="last_auto_backup", value={"date": today}))
    try:
        log.info("backup diário: %s", run_backup()["name"])
    except Exception as e:
        log.exception("backup diário falhou")
        with session_scope() as db:
            db.add(Notification(level="error", title=f"Backup diário falhou: {e}"[:240], link="/settings"))


def loop(stop: threading.Event) -> None:
    n = max(1, get_settings().aae_worker_concurrency)
    slots, last = threading.Semaphore(n), 0.0

    def work(i):
        try:
            runner.execute(i)
        except Exception:
            log.exception("execução da tarefa %s terminou com erro; o prazo da reserva a devolve à fila", i)
        finally:
            slots.release()
    with ThreadPoolExecutor(n, thread_name_prefix="agente") as pool:
        while not stop.is_set():
            try:
                if time.monotonic() - last > 30:
                    last = time.monotonic()
                    with session_scope() as db:
                        beat(db)
                    if get_settings().backup_dir:
                        _daily_backup()
                if not slots.acquire(timeout=1):
                    continue
                ids = tick()
                if ids:
                    pool.submit(work, ids[0])
                else:
                    slots.release()
                    stop.wait(1.5)
            except Exception:
                log.exception("falha no ciclo do worker")
                stop.wait(5)
