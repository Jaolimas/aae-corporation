"""Monta o instalador do Windows em dist/. Uso: python scripts/empacotar.py

Precisa do ambiente de desenvolvimento do README (Python 3.12 com as dependências, Node 24 e `npm ci`). O compilador vem no Windows.
"""
import importlib.metadata as md
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

from packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from aae.desktop import API  # noqa: E402

DIST, WORK = ROOT / "dist", Path(os.environ.get("AAE_BUILD_DIR") or Path.home() / ".aae" / "montagem")
CSC = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]
VERSION = PROJECT["version"]
SERVER_ONLY = {"anthropic", "boto3", "redis"}  # chave de API, nuvem e fila: importados só quando configurados no servidor
NO_CACHE = shutil.ignore_patterns("__pycache__", "*.pyc", "*.egg-info")
LONGEST = 150  # o Windows limita o caminho a 260 e a pasta do usuário usa parte dele


def packages() -> dict[str, md.Distribution]:
    """Fecho das dependências de uso, sem as de desenvolvimento. O pgserver traz o PostgreSQL."""
    seen, todo = {}, [r for r in map(Requirement, PROJECT["dependencies"] + ["pgserver"]) if r.name not in SERVER_ONLY]
    while todo:
        r = todo.pop()
        k = re.sub(r"[-_.]+", "-", r.name).lower()
        if (k, *sorted(r.extras)) in seen:
            continue
        d = seen[(k, *sorted(r.extras))] = md.distribution(r.name)
        todo += [q for q in map(Requirement, d.requires or []) if not q.marker or any(q.marker.evaluate({"extra": e}) for e in (*r.extras, ""))]
    return {k[0]: d for k, d in seen.items()}


def python(app: Path) -> None:
    base, out = Path(sys.base_prefix), app / "python"
    out.mkdir()
    for f in ("python.exe", "python3.dll", "python312.dll", "vcruntime140.dll", "vcruntime140_1.dll", "LICENSE.txt"):
        shutil.copy2(base / f, out)
    shutil.copytree(base / "DLLs", out / "DLLs", ignore=shutil.ignore_patterns("_test*", "_ctypes_test*", "tcl*", "tk*", "_tkinter*"))
    shutil.copytree(base / "Lib", out / "Lib", ignore=lambda d, n: {"__pycache__"} | ({"test", "idlelib", "tkinter", "turtledemo", "ensurepip", "site-packages", "lib2to3"} if Path(d) == base / "Lib" else set()))
    site = out / "Lib" / "site-packages"
    site.mkdir()
    rows = [f"Python {sys.version.split()[0]}: PSF License", "Node.js: MIT License (node/LICENSE)", "PostgreSQL e pgvector, dentro do pgserver: PostgreSQL License"]
    for name, d in sorted(packages().items()):
        for f in d.files or []:
            src = Path(d.locate_file(f))
            if ".." in f.parts or f.suffix == ".pyc" or not src.is_file():
                continue
            to = site / f
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, to)
        m = d.metadata
        kind = m.get("License-Expression") or next((c.split("::")[-1].strip() for c in m.get_all("Classifier", []) if c.startswith("License ::")), "") or (m.get("License") or "").split("\n")[0][:80]
        rows.append(f"{m['Name']} {d.version}: {kind or 'ver a pasta .dist-info'}")
    (site / "aae.pth").write_text("..\\..\\..\\backend\n", "utf-8")
    # Bibliotecas do Visual C++ que o Windows pode não ter
    for folder in (out, site / "pgserver" / "pginstall" / "bin"):
        for f in ("msvcp140.dll", "msvcp140_1.dll", "vcruntime140.dll", "vcruntime140_1.dll"):
            if not (folder / f).exists():
                shutil.copy2(Path(os.environ["WINDIR"]) / "System32" / f, folder)
    (app / "LICENCAS-DE-TERCEIROS.txt").write_text("Componentes de terceiros incluídos. O texto de cada licença acompanha o componente.\n\n" + "\n".join(rows) + "\n", "utf-8")
    subprocess.run([out / "python.exe", "-I", "-B", "-m", "compileall", "-q", "-j", "4", "--invalidation-mode", "unchecked-hash", "-s", app, out / "Lib", app / "backend"], check=False)


def site(app: Path) -> None:
    front, node = ROOT / "frontend", Path(shutil.which("node") or "")
    env = os.environ | {"API_URL": f"http://127.0.0.1:{API}", "NEXT_DIST_DIR": ".next-pacote", "NEXT_TELEMETRY_DISABLED": "1"}
    kept = {f: f.read_bytes() for f in (front / "tsconfig.json", front / "next-env.d.ts") if f.exists()}  # o Next reescreve os dois ao trocar a pasta de saída
    try:
        subprocess.run([node, "node_modules/next/dist/bin/next", "build"], cwd=front, env=env, check=True, stdout=subprocess.DEVNULL)
    finally:
        for f, b in kept.items():
            f.write_bytes(b)
    built = front / ".next-pacote"
    shutil.copytree(built / "standalone", app / "site", ignore=shutil.ignore_patterns(".env*"))
    shutil.copytree(built / "static", app / "site" / ".next-pacote" / "static")
    shutil.copytree(front / "public", app / "site" / "public", dirs_exist_ok=True)
    for f in (app / "site" / "server.js", app / "site" / ".next-pacote" / "required-server-files.json"):  # o Next grava a pasta de quem montou
        t = f.read_text("utf-8")
        for path in (front, ROOT):
            t = t.replace(json.dumps(str(path))[1:-1], "C:\\\\AAE")
        f.write_text(t, "utf-8")
    (app / "node").mkdir()
    shutil.copy2(node, app / "node" / "node.exe")
    lic = node.parent / "LICENSE"
    (app / "node" / "LICENSE").write_text(lic.read_text("utf-8") if lic.exists() else "Node.js: licença MIT. Texto completo em https://github.com/nodejs/node/blob/main/LICENSE\n", "utf-8")


def csc(out: Path, source: str, *args: str) -> None:
    info = WORK / "versao.cs"
    info.write_text(f'[assembly: System.Reflection.AssemblyVersion("{VERSION}.0")]\n[assembly: System.Reflection.AssemblyTitle("AAE Corporation")]\n[assembly: System.Reflection.AssemblyProduct("AAE Corporation")]\n', "utf-8")
    here = ROOT / "installer"
    subprocess.run([str(CSC), "/nologo", "/optimize", "/target:winexe", "/platform:x64", "/codepage:65001", f"/out:{out}", f"/win32icon:{here / 'aae.ico'}", f"/win32manifest:{here / 'app.manifest'}", "/r:System.Windows.Forms.dll",
                    "/r:System.Drawing.dll", "/r:System.IO.Compression.dll", "/r:System.IO.Compression.FileSystem.dll", "/r:Microsoft.CSharp.dll", *args, str(here / source), str(info)], check=True)


def main() -> None:
    if WORK.exists():
        shutil.rmtree(WORK)
    app = WORK / "app"
    app.mkdir(parents=True)
    for d in ("agents", "skills", "orchestration", "backend"):
        shutil.copytree(ROOT / d, app / d, ignore=NO_CACHE)
    shutil.copy2(ROOT / "LICENSE", app / "LICENCA.txt")
    python(app)
    site(app)
    csc(app / "AAE Corporation.exe", "Programa.cs")
    csc(app / "Desinstalar.exe", "Instalador.cs")
    size = lambda f: len(str(f.relative_to(app)))
    for f in app.rglob("*.pyc"):  # é só cache: o Python lê o .py
        if size(f) > LONGEST:
            f.unlink()
    files = [f for f in app.rglob("*") if f.is_file()]
    if bad := [f for f in files if f.name.startswith(".env") or f.suffix in (".pem", ".key") and b"PRIVATE" in f.read_bytes()]:
        sys.exit(f"Arquivo sensível no pacote: {bad}")
    if long := [f for f in files if size(f) > LONGEST]:
        sys.exit(f"Caminhos longos demais: {long[:5]}")
    me = Path.home().name.lower().encode()
    if mine := [f for f in files if re.search(rb"users[\\/]+" + re.escape(me), f.read_bytes().lower())]:
        sys.exit(f"O pacote traz a pasta de quem o montou: {mine[:5]}")
    pkg = WORK / "pacote.zip"
    with zipfile.ZipFile(pkg, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in files:
            z.write(f, f.relative_to(app).as_posix())
    DIST.mkdir(exist_ok=True)
    setup = WORK / "Instalar AAE Corporation.exe"
    csc(setup, "Instalador.cs", f"/resource:{pkg},pacote.zip")
    out = DIST / f"AAE-Corporation-{VERSION}-Windows.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
        z.write(setup, setup.name)
        z.write(ROOT / "installer" / "LEIA-ME.txt", "LEIA-ME.txt")
    import hashlib
    h = hashlib.sha256(out.read_bytes()).hexdigest()
    (DIST / f"{out.name}.sha256").write_text(f"{h}  {out.name}\n", "utf-8", newline="\n")
    print(f"{out.name}: {out.stat().st_size / 1e6:.0f} MB, {len(files)} arquivos, {sum(f.stat().st_size for f in files) / 1e6:.0f} MB instalados\nSHA-256 {h}")


if __name__ == "__main__":
    main()
