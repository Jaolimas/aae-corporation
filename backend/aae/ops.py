"""Saúde, uso de IA e backups."""
import os
import shutil
import subprocess
import time
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from .config import get_settings
from .db.models import ModelUsage, Setting, Task
from .db.session import raw_dsn


def beat(db: Session) -> None:
    db.merge(Setting(key="worker_heartbeat", value={"at": datetime.now(timezone.utc).isoformat()}))


def worker_alive(db: Session) -> bool:
    s = db.get(Setting, "worker_heartbeat", populate_existing=True)
    return bool(s) and datetime.now(timezone.utc) - datetime.fromisoformat(s.value["at"]) < timedelta(seconds=90)


def health(db: Session) -> dict:
    t0 = time.perf_counter()
    db.execute(text("SELECT 1"))
    ms = round((time.perf_counter() - t0) * 1000, 1)
    oldest = db.scalar(select(func.min(Task.run_after)).where(Task.status == "queued", Task.run_after < func.now()))
    s = get_settings()
    out = {"database": {"ok": True, "latency_ms": ms, "size_mb": round(db.scalar(text("SELECT pg_database_size(current_database())")) / 1e6, 1),
                        "connections": db.scalar(text("SELECT count(*) FROM pg_stat_activity"))},
           "worker": {"ok": worker_alive(db)}, "queue": {"queued": db.scalar(select(func.count()).where(Task.status == "queued")),
                                                          "oldest_minutes": round((datetime.now(timezone.utc) - oldest).total_seconds() / 60) if oldest else 0},
           "storage": {"backend": s.storage_backend}, "events": {"backend": "redis" if s.redis_url else "postgresql"}}
    if s.storage_backend == "local":
        s.storage_path.mkdir(parents=True, exist_ok=True)  # instalação nova: a pasta nasce no primeiro arquivo
        d = shutil.disk_usage(s.storage_path)
        out["storage"]["disk_used_percent"] = round(100 * d.used / d.total)
    b = list_backups()
    out["backup"] = {"last": b[0]["created_at"] if b else None, "configured": bool(s.backup_dir)}
    return out


def usage(db: Session, days=30, project_id=None) -> dict:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    where = [ModelUsage.created_at >= since] + ([ModelUsage.project_id == project_id] if project_id else [])
    def group(col):
        q = select(col, func.count(), func.sum(ModelUsage.input_tokens), func.sum(ModelUsage.output_tokens), func.sum(ModelUsage.cost_usd),
                   func.avg(ModelUsage.latency_ms), func.count().filter(~ModelUsage.ok)).where(*where).group_by(col).order_by(func.sum(ModelUsage.cost_usd).desc())
        return [{"key": str(r[0]) if r[0] else None, "calls": r[1], "input_tokens": r[2] or 0, "output_tokens": r[3] or 0, "cost_usd": float(r[4] or 0),
                 "avg_latency_ms": round(float(r[5] or 0)), "failures": r[6]} for r in db.execute(q)]
    m = group(ModelUsage.model)
    return {"days": days, "total_cost_usd": round(sum(x["cost_usd"] for x in m), 4), "by_model": m, "by_agent": group(ModelUsage.agent_id), "by_project": group(ModelUsage.project_id)}


# --- Backup ------------------------------------------------------------------
class BackupError(RuntimeError):
    pass


def _bin(name: str) -> str:
    exe = name + (".exe" if os.name == "nt" else "")
    if d := get_settings().pg_bin:
        return str(Path(d) / exe)
    try:
        import pgserver
        p = Path(pgserver.__file__).parent / "pginstall" / "bin" / exe
        if p.is_file():
            return str(p)
    except ImportError:
        pass
    if p := shutil.which(name):
        return p
    raise BackupError(f"{name} não encontrado. Informe a pasta em PG_BIN.")


def backup_dir() -> Path:
    s = get_settings()
    return Path(s.backup_dir) if s.backup_dir else s.aae_home / "backups"


def list_backups() -> list[dict]:
    d = backup_dir()
    return [{"name": p.name, "size": p.stat().st_size, "created_at": datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).isoformat()}
            for p in sorted(d.glob("aae-*.zip"), reverse=True)] if d.is_dir() else []


def _pg(name: str, *args) -> None:
    """Executa pg_dump ou psql. O erro nunca repete o comando, que traz a senha do banco."""
    try:
        r = subprocess.run([_bin(name), *args], capture_output=True, text=True, timeout=1800)
    except subprocess.TimeoutExpired:
        raise BackupError(f"{name} passou de 30 minutos e foi interrompido.") from None
    if r.returncode:
        raise BackupError(f"{name} falhou: {r.stderr.strip()[-400:]}")


def run_backup() -> dict:
    """Um ZIP com o dump do banco e todos os arquivos dos projetos."""
    from .storage import store
    d = backup_dir()
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"aae-{datetime.now():%Y%m%d-%H%M%S}.zip"
    dump = out.with_suffix(".sql")
    try:
        _pg("pg_dump", "--no-owner", "--format=plain", "--file", str(dump), raw_dsn())
        tmp = out.with_suffix(".part")
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(dump, "database.sql")
            for k in store().keys():
                z.writestr(f"storage/{k}", store().get(k))
        tmp.replace(out)
    finally:
        dump.unlink(missing_ok=True)
    for old in sorted(d.glob("aae-*.zip"), reverse=True)[max(1, get_settings().backup_keep):]:
        old.unlink()
    return {"name": out.name, "size": out.stat().st_size}


def restore(path: Path, target_dsn: str) -> None:
    """Restaura em um banco vazio. Recusa banco com tabelas para nunca sobrescrever dados."""
    import tempfile
    import psycopg
    from .storage import store
    with psycopg.connect(target_dsn) as c:
        if c.execute("SELECT count(*) FROM information_schema.tables WHERE table_schema='public'").fetchone()[0]:
            raise BackupError("O banco de destino não está vazio. Crie um banco novo para restaurar.")
    with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory() as d:
        z.extract("database.sql", d)
        _pg("psql", "-v", "ON_ERROR_STOP=1", "-q", "-d", target_dsn, "-f", str(Path(d) / "database.sql"))
        for n in z.namelist():
            if n.startswith("storage/") and not store().exists(n[8:]):
                store().put(n[8:], z.read(n))
