"""Lê modelos em um processo separado, com limite de tempo, processador e memória.

O arquivo vem de fora e a leitura de IFC é feita por código nativo: um arquivo malicioso ou danificado pode
travar, esgotar a memória ou derrubar o processo. Aqui isso derruba só o processo de leitura. Ele não recebe
senhas nem chaves, e devolve apenas JSON e o GLB (nunca objetos Python serializados).
"""
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from .model import ModelError

log = logging.getLogger("aae.vis")
SLOTS = threading.BoundedSemaphore(2)  # leituras simultâneas por processo do servidor
WAIT = 10
MAX_RESULT = 1024 ** 3
ENV = ("PATH", "SYSTEMROOT", "WINDIR", "LANG", "LC_ALL", "LD_LIBRARY_PATH")
STOPPED = "A leitura do modelo parou antes do fim. O arquivo pode estar danificado ou ser grande demais. Exporte de novo só a arquitetura, em IFC4."


def read(op: str, data: bytes, name: str, **args) -> dict:
    """`op`: inspect | quantities | clashes | experience. Falha do arquivo, do tempo ou da memória vira ModelError."""
    from ..config import get_settings
    s = get_settings()
    if not SLOTS.acquire(timeout=WAIT):
        raise ModelError("Há outros modelos em leitura agora. Tente de novo em alguns minutos.")
    d = Path(tempfile.mkdtemp(prefix="aae-modelo-"))
    try:
        (d / "model").write_bytes(data)
        (d / "request.json").write_text(json.dumps({"op": op, "name": name, "args": args, "seconds": s.model_timeout_s, "memory_mb": s.model_memory_mb}), "utf-8")
        env = {k: os.environ[k] for k in ENV if k in os.environ} | {"TEMP": str(d), "TMP": str(d), "TMPDIR": str(d), "HOME": str(d), "USERPROFILE": str(d),
                                                                   "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}
        with open(d / "stderr", "wb") as err:
            p = subprocess.Popen([sys.executable, "-I", "-X", "utf8", "-m", "aae.vis.isolated", str(d)], cwd=d, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=err,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            try:
                code = p.wait(s.model_timeout_s)
            except subprocess.TimeoutExpired:
                log.warning("leitura de modelo interrompida por tempo", extra={"op": op, "seconds": s.model_timeout_s})
                raise ModelError(f"A leitura do modelo passou do limite de {s.model_timeout_s} segundos e foi interrompida. Exporte só a arquitetura, sem mobiliário detalhado, e tente de novo.") from None
            finally:
                p.kill()
                p.wait()
        result = d / "result.json"
        if code or not result.is_file() or sum(f.stat().st_size for f in d.glob("result.*")) > MAX_RESULT:
            tail = (d / "stderr").read_bytes()[-2000:].decode("utf-8", "replace")
            log.error("leitura de modelo falhou", extra={"op": op, "code": code, "detail": tail})
            raise ModelError(STOPPED)
        out = json.loads(result.read_bytes())
        if "error" in out:
            raise ModelError(out["error"])
        if op == "experience":
            out["glb"] = (d / "result.glb").read_bytes()
        return out
    finally:
        _remove(d)
        SLOTS.release()


def _remove(d: Path) -> None:
    """No Windows os arquivos seguem presos por instantes depois que o processo é encerrado."""
    for _ in range(20):
        shutil.rmtree(d, ignore_errors=True)
        if not d.exists():
            return
        time.sleep(0.1)
    log.error("pasta temporária de leitura não removida: %s", d)


# --- Processo de leitura -----------------------------------------------------
def _limit(seconds: int, memory_mb: int) -> None:
    """Limites impostos pelo sistema operacional. Valem mesmo se o servidor cair e ninguém encerrar este processo."""
    size = memory_mb * 1024 * 1024
    if sys.platform != "win32":
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (size, size))
        resource.setrlimit(resource.RLIMIT_CPU, (seconds, seconds + 5))
        resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_RESULT, MAX_RESULT))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        return
    import ctypes
    from ctypes import wintypes as w

    class Basic(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64), ("LimitFlags", w.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", w.DWORD), ("Affinity", ctypes.c_size_t), ("PriorityClass", w.DWORD), ("SchedulingClass", w.DWORD)]

    class Extended(ctypes.Structure):
        _fields_ = [("Basic", Basic), ("IoInfo", ctypes.c_uint64 * 6), ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = k.GetCurrentProcess.restype = w.HANDLE
    k.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]
    k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    x = Extended()
    x.Basic.LimitFlags = 0x2 | 0x8 | 0x100 | 0x400  # tempo de processador, um só processo, memória, sem janela de erro
    x.Basic.PerProcessUserTimeLimit, x.Basic.ActiveProcessLimit, x.ProcessMemoryLimit = seconds * 10_000_000, 1, size
    job = k.CreateJobObjectW(None, None)
    if not job or not k.SetInformationJobObject(job, 9, ctypes.byref(x), ctypes.sizeof(x)) or not k.AssignProcessToJobObject(job, k.GetCurrentProcess()):
        raise ctypes.WinError(ctypes.get_last_error())


def _run(op: str, data: bytes, name: str, a: dict) -> dict:
    from . import build
    if op == "clashes":
        return build.clashes(data, name, a["tolerance_m"])
    b = build.load(data, name)
    if op == "inspect":
        return build.summary(b)
    if op == "quantities":
        return build.quantities(b)
    if b.latitude is None and a["latitude"] is not None:
        b.latitude, b.longitude = a["latitude"], a["longitude"]
        b.missing = [m for m in b.missing if not (m["item"].startswith("Latitude") and b.north_deg is not None)]
    return build.build(b, a["briefing"], approved=a["approved"])


def main(folder: str) -> None:
    d = Path(folder)
    q = json.loads((d / "request.json").read_text("utf-8"))
    _limit(q["seconds"], q["memory_mb"])
    try:
        out = _run(q["op"], (d / "model").read_bytes(), q["name"], q["args"])
    except ModelError as e:
        out = {"error": str(e)}
    if glb := out.pop("glb", None):
        (d / "result.glb").write_bytes(glb)
    (d / "result.json").write_bytes(json.dumps(out, ensure_ascii=False).encode())


if __name__ == "__main__":
    main(sys.argv[1])
