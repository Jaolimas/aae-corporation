"""Prepara o banco: migrações, perfis, agentes, skills, workflows e modelos. Pode rodar várias vezes."""
from sqlalchemy import func, select

from .ai import routing
from .config import ROOT
from .db.session import session_scope
from .registry import registry, sync
from .security.access import seed_roles


def migrate() -> None:
    from alembic import command
    from alembic.config import Config
    c = Config(str(ROOT / "backend" / "alembic.ini"))
    c.set_main_option("script_location", str(ROOT / "backend" / "migrations"))
    command.upgrade(c, "head")


def prepare() -> None:
    registry()
    migrate()
    with session_scope() as db:
        db.execute(select(func.pg_advisory_xact_lock(4700)))
        seed_roles(db)
        sync(db)
        routing.seed(db)
