from alembic import context

from aae.db.models import Base
from aae.db.session import engine

if context.is_offline_mode():
    raise SystemExit("Use as migrações com conexão ao banco.")

with engine().connect() as conn:
    context.configure(connection=conn, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
