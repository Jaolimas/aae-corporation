"""Programa instalado: liga o banco, a API e o site neste computador e desliga tudo quando o programa fecha.

Quem abre este processo é `AAE Corporation.exe`. A primeira linha da entrada padrão traz a chave de abertura; quando a
entrada fecha, por qualquer motivo, tudo é encerrado em ordem.
"""
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

WEB, API = 47600, 47601  # o endereço da API fica gravado no site quando o pacote é montado
MAX_LOG = 5 * 1024 * 1024


def say(line: str) -> None:
    print(line, flush=True)


def _data_dir() -> Path:
    if d := os.environ.get("AAE_HOME"):
        return Path(d)
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "AAE Corporation"


def _open_log(home: Path):
    """Registros em arquivo, com o anterior guardado quando passa do tamanho."""
    folder = home / "registros"
    folder.mkdir(parents=True, exist_ok=True)
    f = folder / "aae.log"
    if f.exists() and f.stat().st_size > MAX_LOG:
        f.replace(folder / "aae.anterior.log")
    return open(f, "ab", buffering=0)


def _configure(home: Path, key: str = "") -> None:
    os.environ |= {"AAE_ENV": "development", "AAE_DESKTOP": "true", "AAE_LAUNCH_KEY": key, "AAE_HOME": str(home), "STORAGE_BACKEND": "local", "STORAGE_ROOT": str(home / "projetos"),
                   "BACKUP_DIR": str(home / "backups"), "AAE_EMBEDDED_WORKER": "true", "AAE_ALLOWED_ORIGINS": f"http://127.0.0.1:{WEB}", "DATABASE_URL": "", "REDIS_URL": ""}


def restore(file: Path) -> int:
    """Volta a um backup com o programa fechado. Os dados atuais vão para uma pasta ao lado; nada é apagado."""
    import zipfile
    home = _data_dir()
    if _busy(WEB) or _busy(API):
        say("ERRO Feche o AAE Corporation antes de restaurar.")
        return 3
    try:
        with zipfile.ZipFile(file) as z:
            if "database.sql" not in z.namelist() or z.testzip():
                raise zipfile.BadZipFile
    except (OSError, zipfile.BadZipFile):
        say("ERRO Este arquivo não é um backup do AAE Corporation ou está danificado. Nada foi alterado.")
        return 2
    _configure(home)
    old = home / f"anterior-{time.strftime('%Y%m%d-%H%M%S')}"
    parts = ("pgdata", "banco.chave", "projetos")

    def move(a: Path, b: Path) -> None:
        b.mkdir(parents=True, exist_ok=True)
        for n in parts:
            if (a / n).exists():
                (a / n).rename(b / n)
    from .db import session
    from .ops import raw_dsn, restore as load
    move(home, old)
    try:
        load(file, raw_dsn())
    except Exception as e:  # qualquer falha devolve os dados como estavam
        if session._embedded:
            session._embedded.cleanup()
        partial = home / "restauracao-incompleta"  # só o que esta tentativa criou
        move(home, partial)
        move(old, home)
        shutil.rmtree(partial, ignore_errors=True)
        old.rmdir()
        say(f"ERRO O backup não pôde ser restaurado e seus dados continuam como estavam. {str(e)[:300]}")
        return 1
    session._embedded.cleanup()
    say(f"PRONTO {old}")
    return 0


def _busy(port: int) -> bool:
    with socket.socket() as s:
        try:
            s.bind(("127.0.0.1", port))
            return False
        except OSError:
            return True


def _answers(url: str) -> bool:
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url, timeout=5) as r:
            return r.status == 200
    except OSError:
        return False


def main() -> int:
    # A entrada fica só com este processo. Se o banco a herdasse, ficaria preso atrás da leitura que espera o fechamento
    control = os.fdopen(os.dup(0), encoding="utf-8")
    null = os.open(os.devnull, os.O_RDONLY)
    os.dup2(null, 0)
    key = control.readline().strip()
    if len(key) < 32:
        say("ERRO Abra o AAE Corporation pelo ícone do programa.")
        return 2
    home = _data_dir()
    log = _open_log(home)
    os.dup2(log.fileno(), 2)
    if _busy(WEB) or _busy(API):
        say(f"ERRO As portas {WEB} e {API} deste computador estão em uso. Feche o outro programa ou reinicie o computador.")
        return 3
    root = Path(__file__).resolve().parents[2]
    _configure(home, key)
    import uvicorn
    server = uvicorn.Server(uvicorn.Config("aae.api.app:create_app", factory=True, host="127.0.0.1", port=API, log_level="warning"))
    # O site termina junto: quando este processo some, a entrada padrão dele fecha
    node = subprocess.Popen([str(root / "node" / "node.exe"), "-e", "process.stdin.on('end',()=>process.exit());process.stdin.resume();require('./server.js')"], cwd=root / "site", stdin=subprocess.PIPE,
                            stdout=log, stderr=log, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                            env={k: v for k, v in os.environ.items() if not k.startswith(("AAE_", "NODE_"))} | {"NODE_ENV": "production", "HOSTNAME": "127.0.0.1", "PORT": str(WEB), "NEXT_TELEMETRY_DISABLED": "1"})

    def wait_close():
        while control.readline():
            pass
        server.should_exit = True

    def announce():
        while not server.should_exit:
            if node.poll() is not None:
                say("ERRO O site do programa não abriu. Veja a pasta de registros.")
                server.should_exit = True
            elif server.started and _answers(f"http://127.0.0.1:{WEB}/login"):
                say(f"PRONTO http://127.0.0.1:{WEB}")
                return
            time.sleep(0.3)
    for f in (wait_close, announce):
        threading.Thread(target=f, daemon=True).start()
    try:
        server.run()
    finally:
        try:
            node.stdin.close()
            node.wait(5)
        except (OSError, subprocess.TimeoutExpired):
            node.kill()
    if not server.started:
        say("ERRO O programa não conseguiu iniciar. Veja a pasta de registros.")
        return 1
    return 0
