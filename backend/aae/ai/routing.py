"""Escolha de modelo por nível, com alternativa, limite de gasto e registro de consumo."""
import time
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db.models import AiModel, AiProvider, Integration, ModelUsage, Project, Setting
from .providers import configured

TIERS = ("light", "standard", "advanced")
DEFAULT_LIMITS = {"monthly_usd": 100.0, "project_monthly_usd": 40.0, "max_steps": 14, "allow_external_for_private": True}
PROVIDERS = [("claude_code", "Claude Code, com a sua conta", "claude_code", False, ""), ("anthropic", "Anthropic", "anthropic", False, "ANTHROPIC_API_KEY"), ("openai_compat", "API compatível com OpenAI", "openai_compat", False, "OPENAI_COMPAT_BASE_URL"),
             ("ollama", "Ollama (local)", "ollama", True, "OLLAMA_BASE_URL")]
# Preços por milhão de tokens conferidos na documentação da Anthropic em dezembro de 2026
MODELS = [("anthropic", "claude-haiku-5-5", "light", 50, 0.10, 0.50, 16000), ("anthropic", "claude-sonnet-5-6", "standard", 50, 2, 10, 32000),
          ("anthropic", "claude-opus-5-6", "advanced", 50, 4, 20, 64000)]


# Nomes curtos: o Claude Code usa a versão mais recente de cada um. Preço zero porque o uso sai do plano da pessoa
CLAUDE_CODE_MODELS = [("claude_code", "haiku", "light", 50, 0, 0, 16000), ("claude_code", "sonnet", "standard", 50, 0, 0, 32000), ("claude_code", "opus", "advanced", 50, 0, 0, 64000)]


class NoModel(Exception):
    pass


class BudgetExceeded(Exception):
    pass


def seed(db: Session) -> None:
    for i, n, k, local, env in PROVIDERS:
        if not db.get(AiProvider, i):
            db.add(AiProvider(id=i, name=n, kind=k, local=local, credential_env=env))
    db.flush()
    s = get_settings()
    new = [] if db.scalar(select(func.count()).select_from(AiModel).where(AiModel.provider_id != "claude_code")) else MODELS
    if s.aae_desktop and not db.scalar(select(func.count()).select_from(AiModel).where(AiModel.provider_id == "claude_code")):
        new = new + CLAUDE_CODE_MODELS
    if new:
        for p, m, t, pr, a, b, mx in new:
            db.add(AiModel(provider_id=p, model=m, tier=t, priority=pr, input_usd_mtok=a, output_usd_mtok=b, max_output_tokens=mx))
    if not db.get(Setting, "ai_limits"):
        db.add(Setting(key="ai_limits", value=DEFAULT_LIMITS))
    for i, n, st, d in [
        ("ifc", "IFC (openBIM)", "available", "Leitura de IFC2X3 e IFC4 com ifcopenshell."),
        ("gltf", "glTF / GLB", "available", "Exportação da experiência em GLB."),
        ("threejs", "Three.js e React Three Fiber", "available", "Modelo 3D e passeio virtual no navegador."),
        ("s3", "Armazenamento S3", "available" if s.storage_backend == "s3" else "needs_credentials", "Ative com STORAGE_BACKEND=s3 e S3_BUCKET."),
        ("redis", "Redis", "available" if s.redis_url else "needs_credentials", "Eventos em tempo real. Sem Redis, usa o PostgreSQL."),
        ("aps", "Autodesk Platform Services", "not_implemented", "Exige conta e credenciais APS. Exporte IFC do Revit enquanto isso."),
        ("revit", "Autodesk Revit", "not_implemented", "Exige licença. RVT não é lido diretamente: exporte IFC."),
        ("autocad", "AutoCAD", "not_implemented", "DWG e DXF são guardados como arquivo, sem leitura do conteúdo."),
        ("blender", "Blender", "not_implemented", "Sem ligação direta. Modele no Blender e exporte em IFC para gerar a experiência."),
        ("unreal", "Unreal Engine", "not_implemented", "Exige instalação e projeto próprios."),
    ]:
        db.merge(Integration(id=i, name=n, status=st, detail=d))
    db.flush()


def limits(db: Session) -> dict:
    s = db.get(Setting, "ai_limits")
    return {**DEFAULT_LIMITS, **(s.value if s else {})}


def _spent(db: Session, *where) -> float:
    start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return float(db.scalar(select(func.coalesce(func.sum(ModelUsage.cost_usd), 0)).where(ModelUsage.created_at >= start, *where)))


def check_budget(db: Session, project_id) -> None:
    lim, p = limits(db), db.get(Project, project_id)
    if _spent(db) >= lim["monthly_usd"]:
        raise BudgetExceeded(f"O limite mensal de IA da empresa (US$ {lim['monthly_usd']:.2f}) foi atingido.")
    cap = float(p.ai_budget_usd) if p.ai_budget_usd is not None else lim["project_monthly_usd"]
    if _spent(db, ModelUsage.project_id == project_id) >= cap:
        raise BudgetExceeded(f"O limite mensal de IA deste projeto (US$ {cap:.2f}) foi atingido.")


def route(db: Session, tier: str) -> list[tuple[AiModel, AiProvider]]:
    """Modelos utilizáveis em ordem: nível pedido, depois níveis acima, depois abaixo. Locais primeiro no nível leve."""
    lim = limits(db)
    rows = [(m, p) for m, p in db.execute(select(AiModel, AiProvider).join(AiProvider, AiProvider.id == AiModel.provider_id).where(AiModel.enabled, AiProvider.enabled))
            if configured(p.kind) and (p.local or lim["allow_external_for_private"])]
    want = TIERS.index(tier) if tier in TIERS else 1
    def key(x):
        d = TIERS.index(x[0].tier) - want
        return (0 if d == 0 else 1 if d > 0 else 2, abs(d), not (x[1].local and want == 0), x[0].priority)
    rows.sort(key=key)
    if not rows:
        raise NoModel("O Claude Code não está conectado. Entre com a sua conta ou entregue a tarefa manualmente." if get_settings().aae_desktop else "Nenhum provedor de IA configurado. Informe uma chave no .env ou entregue a tarefa manualmente.")
    return rows


def record(db: Session, m: AiModel, step, t0: float, *, project_id, task_id, agent_id, ok=True) -> float:
    i, o = (step.input_tokens, step.output_tokens) if step else (0, 0)
    cost = step.cost_usd if step and step.cost_usd is not None else (i * float(m.input_usd_mtok) + o * float(m.output_usd_mtok)) / 1e6
    db.add(ModelUsage(project_id=project_id, task_id=task_id, agent_id=agent_id, provider_id=m.provider_id, model=m.model, input_tokens=i, output_tokens=o,
                      cost_usd=cost, latency_ms=int((time.perf_counter() - t0) * 1000), ok=ok))
    return cost
