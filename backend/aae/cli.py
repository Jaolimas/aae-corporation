"""Linha de comando: aae <comando>."""
import argparse
import getpass
import json
import os
import signal
import sys
import threading
from pathlib import Path


def serve(a):
    import uvicorn
    uvicorn.run("aae.api.app:create_app", factory=True, host=a.host, port=a.port, log_level="warning", proxy_headers=bool(a.trusted_proxy), forwarded_allow_ips=a.trusted_proxy or None)


def desktop(a):
    from .desktop import main as run
    sys.exit(run())


def desktop_restore(a):
    from .desktop import restore as run
    sys.exit(run(Path(a.file)))


def worker(a):
    from .bootstrap import prepare
    from .logs import setup
    from .worker import loop
    setup()
    prepare()
    stop = threading.Event()
    for s in (signal.SIGINT, signal.SIGTERM):
        signal.signal(s, lambda *_: stop.set())
    loop(stop)


def migrate(a):
    from .bootstrap import prepare
    prepare()
    print("Banco pronto: esquema, perfis, 47 agentes, skills, workflows e modelos.")


def create_admin(a):
    from sqlalchemy import select
    from .bootstrap import prepare
    from .db.models import User
    from .db.session import session_scope
    from .security.auth import hash_password
    prepare()
    pw = os.environ.get("AAE_ADMIN_PASSWORD") or getpass.getpass("Senha (12 caracteres ou mais): ")
    if len(pw) < 12:
        sys.exit("A senha precisa ter ao menos 12 caracteres.")
    with session_scope() as db:
        if db.scalar(select(User.id).where(User.email == a.email.lower())):
            sys.exit("Já existe um usuário com este e-mail.")
        db.add(User(email=a.email.lower(), name=a.name, role_id="admin", password_hash=hash_password(pw)))
    print("Administrador criado.")


def seed_demo(a):
    from .bootstrap import prepare
    from .demo import seed
    prepare()
    print(seed())


def backup(a):
    from .ops import run_backup
    print(json.dumps(run_backup()))


def restore(a):
    from .ops import restore as go
    go(Path(a.file), a.target)
    print("Restaurado. Aponte DATABASE_URL para este banco.")


def validate(a):
    from .registry import registry
    r = registry()
    print(f"{len(r.agents)} agentes, {len(r.skills)} skills, {len(r.workflows)} workflows. Tudo consistente.")


def main():
    p = argparse.ArgumentParser(prog="aae")
    sub = p.add_subparsers(required=True)
    def cmd(name, fn, help_, *args):
        c = sub.add_parser(name, help=help_)
        for flags, kw in args:
            c.add_argument(*flags, **kw)
        c.set_defaults(fn=fn)
    cmd("serve", serve, "Inicia a API", (["--host"], {"default": "127.0.0.1"}), (["--port"], {"type": int, "default": 8000}), (["--trusted-proxy"], {"default": "", "help": "IP do proxy que define o cliente real"}))
    cmd("desktop", desktop, "Usado pelo programa instalado no Windows")
    cmd("desktop-restore", desktop_restore, "Volta a um backup no programa instalado, com ele fechado", (["file"], {}))
    cmd("worker", worker, "Inicia o worker de tarefas")
    cmd("migrate", migrate, "Cria ou atualiza o banco")
    cmd("create-admin", create_admin, "Cria um administrador", (["--email"], {"required": True}), (["--name"], {"required": True}))
    cmd("seed-demo", seed_demo, "Cria um projeto de demonstração identificado como tal")
    cmd("backup", backup, "Gera um backup agora")
    cmd("restore", restore, "Restaura em um banco vazio", (["file"], {}), (["--target"], {"required": True, "help": "postgresql://… de um banco vazio"}))
    cmd("validate", validate, "Confere agentes, skills e workflows")
    a = p.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a.fn(a)


if __name__ == "__main__":
    main()
