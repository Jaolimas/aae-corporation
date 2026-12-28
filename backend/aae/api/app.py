"""Aplicação FastAPI: ciclo de vida, proteção das escritas, registro de requisições e canal em tempo real."""
import asyncio
import logging
import threading
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text

from ..config import get_settings
from ..db.session import session_scope
from ..errors import said
from ..logs import setup as setup_logs
from ..nexus import events
from ..security.access import is_client, visible_projects
from ..security.auth import COOKIE, user_from_token, write_limiter
from . import auth, company, projects

log = logging.getLogger("aae.api")


class Hub:
    """Repassa eventos do NEXUS a cada navegador, só dos projetos que a pessoa pode ver."""

    def __init__(self):
        self.clients: dict[WebSocket, dict] = {}
        self.loop: asyncio.AbstractEventLoop | None = None

    def push(self, event: dict) -> None:
        if self.loop and not self.loop.is_closed():
            asyncio.run_coroutine_threadsafe(self._send(event), self.loop)

    async def _send(self, e: dict) -> None:
        for ws, c in list(self.clients.items()):
            if time.monotonic() - c["at"] > 20 or (e["project_id"] and e["project_id"] not in c["projects"]):
                if time.monotonic() - c["at"] > 1 and not await self.refresh(ws):
                    continue
            if e["project_id"] not in c["projects"] and not (e["project_id"] is None and not c["client"]):
                continue
            if c["client"] and not e["type"].startswith(("approval.", "experience.")):
                continue
            try:
                await ws.send_json({"type": e["type"], "project_id": e["project_id"]} if c["client"] else e)
            except Exception:
                self.clients.pop(ws, None)

    async def refresh(self, ws: WebSocket) -> bool:
        """Relê sessão e projetos: acesso revogado vale para a conexão já aberta."""
        def load():
            with session_scope() as db:
                u = user_from_token(db, ws.cookies.get(COOKIE))
                return u and {"client": is_client(u), "projects": {str(p.id) for p in db.scalars(visible_projects(u))}}
        d = await asyncio.to_thread(load)
        if not d:
            self.clients.pop(ws, None)
            try:
                await ws.close(4401)
            except RuntimeError:
                pass
            return False
        self.clients.setdefault(ws, {}).update(d, at=time.monotonic())
        return True


hub = Hub()


@asynccontextmanager
async def lifespan(app: FastAPI):
    from ..bootstrap import prepare
    await asyncio.to_thread(prepare)
    hub.loop, stop = asyncio.get_running_loop(), threading.Event()
    threads = [threading.Thread(target=events.listen, args=(hub.push, stop), daemon=True, name="eventos")]
    if get_settings().aae_embedded_worker:
        from ..worker import loop
        threads.append(threading.Thread(target=loop, args=(stop,), daemon=True, name="worker"))
    for t in threads:
        t.start()
    yield
    stop.set()
    for t in threads:
        await asyncio.to_thread(t.join, 5)


def create_app() -> FastAPI:
    setup_logs()
    s = get_settings()
    app = FastAPI(title="AAE NEXUS", version="1.0.0", lifespan=lifespan, docs_url=None if s.production else "/api/docs", openapi_url=None if s.production else "/api/openapi.json", redoc_url=None)

    @app.middleware("http")
    async def guard(request: Request, call_next):
        t0, rid = time.perf_counter(), uuid.uuid4().hex[:12]
        resp = _refuse(request) or await _refuse_body(request)
        if resp is None:
            try:
                resp = await call_next(request)
            except Exception:
                log.exception("erro não tratado", extra={"request_id": rid, "path": request.url.path})
                resp = JSONResponse({"detail": f"Erro interno. Informe o código {rid} ao suporte."}, 500)
        resp.headers.setdefault("Cache-Control", "no-store")
        resp.headers.update({"X-Request-Id": rid, "X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin", "X-Frame-Options": "DENY"})
        log.info("requisição", extra={"request_id": rid, "method": request.method, "path": request.url.path, "status": resp.status_code, "ms": round((time.perf_counter() - t0) * 1000)})
        return resp

    def _refuse(request: Request):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return None
        # Formulário de outro site não consegue enviar este cabeçalho sem CORS, que não é liberado
        origin = request.headers.get("origin")
        if request.headers.get("x-aae") != "1" or (origin and origin not in s.origins):
            return JSONResponse({"detail": "Origem não autorizada."}, 403)
        if not write_limiter.check(request.cookies.get(COOKIE) or request.client.host):
            return JSONResponse({"detail": "Muitas ações em pouco tempo. Aguarde um minuto."}, 429)
        return None

    async def _refuse_body(request: Request):
        """O formulário é lido antes da rota: sem isto, qualquer um encheria o disco sem entrar no sistema."""
        h = request.headers
        form = h.get("content-type", "").startswith("multipart/")
        if "transfer-encoding" in h:
            return JSONResponse({"detail": "Informe o tamanho do envio."}, 411)
        if int(h.get("content-length") or 0) > (s.max_upload_mb + 1 if form else 10) * 1024 * 1024:
            return JSONResponse({"detail": "O envio passa do limite de tamanho."}, 413)
        if form:
            def known():
                with session_scope() as db:
                    return user_from_token(db, request.cookies.get(COOKIE)) is not None
            if not await asyncio.to_thread(known):
                return JSONResponse({"detail": "Entre para continuar."}, 401)
        return None

    @app.exception_handler(RequestValidationError)
    async def invalid(request, e: RequestValidationError):
        msgs = [f"{x['loc'][-1]}: {said(x)}" for x in e.errors()]
        return JSONResponse({"detail": "Verifique os campos. " + "; ".join(msgs[:5]), "fields": [str(x["loc"][-1]) for x in e.errors()]}, 422)

    for m in (auth, company, projects):
        app.include_router(m.r, prefix="/api")

    @app.get("/api/health")
    def health():
        with session_scope() as db:
            db.execute(text("SELECT 1"))
        return {"ok": True}

    @app.websocket("/api/ws")
    async def ws(sock: WebSocket):
        if sock.headers.get("origin") not in s.origins:
            await sock.close(4403)
            return
        await sock.accept()
        if not await hub.refresh(sock):
            return
        try:
            while True:
                await sock.receive_text()
        except (WebSocketDisconnect, RuntimeError):
            pass
        finally:
            hub.clients.pop(sock, None)

    return app
