"""API para os testes de interface: banco e arquivos descartáveis, nunca os dados reais."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pgserver

ROOT = Path(__file__).resolve().parents[1]
base = Path.home() / ".aae" / "e2e"
base.mkdir(parents=True, exist_ok=True)
pg_ctl = next((Path(pgserver.__file__).parent / "pginstall" / "bin").glob("pg_ctl*"))
for old in base.iterdir():
    # O Playwright encerra a API à força, então o banco da rodada é desligado aqui, no fim (--stop) ou na rodada seguinte
    if (old / "pgdata" / "postmaster.pid").exists():
        subprocess.run([str(pg_ctl), "-D", str(old / "pgdata"), "-m", "immediate", "-w", "-t", "15", "stop"], capture_output=True)
    shutil.rmtree(old, ignore_errors=True)
if "--stop" in sys.argv:
    sys.exit()
home = Path(tempfile.mkdtemp(dir=base))
env = dict(line.split("=", 1) for line in (ROOT / "tests" / "e2e.env").read_text(encoding="utf-8").splitlines() if "=" in line and not line.startswith("#"))
# Tudo que poderia apontar para fora da máquina ou para dados reais é anulado aqui
os.environ |= {"AAE_ENV": "development", "AAE_HOME": str(home), "STORAGE_BACKEND": "local", "STORAGE_ROOT": str(home / "storage"), "BACKUP_DIR": str(home / "backups"), "AAE_EMBEDDED_WORKER": "true",
               "AAE_ALLOWED_ORIGINS": "http://localhost:3000", "PYTHONIOENCODING": "utf-8", **{k: "" for k in ("DATABASE_URL", "REDIS_URL", "ANTHROPIC_API_KEY", "OPENAI_COMPAT_BASE_URL", "OPENAI_COMPAT_API_KEY", "OLLAMA_BASE_URL", "EMBEDDING_MODEL")}}

from aae.bootstrap import prepare  # noqa: E402
from aae.db.models import User  # noqa: E402
from aae.db.session import session_scope  # noqa: E402
from aae.demo import seed  # noqa: E402
from aae.security.auth import hash_password  # noqa: E402

prepare()
with session_scope() as db:
    db.add(User(email=env["E2E_EMAIL"].strip(), name="Teste Admin", role_id="admin", password_hash=hash_password(env["E2E_PASSWORD"].strip())))
print(seed(), flush=True)

import uvicorn  # noqa: E402

uvicorn.run("aae.api.app:create_app", factory=True, host="127.0.0.1", port=8000, log_level="warning")
