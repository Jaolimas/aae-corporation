"""Execução de uma tarefa por um agente, conduzida por LangGraph: preparar → pensar ⇄ agir → validar."""
import json
import logging
import threading
import time
from datetime import datetime, timezone
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph
from sqlalchemy import select

from ..ai import providers, routing
from ..db.models import AgentExecution, Project, Task, TaskDependency
from ..db.session import session_scope
from ..registry import registry
from . import engine, memory
from .tools import TOOLS, NeedInput, ToolContext, ToolError, project_brief
from .tools import run as run_tool

log = logging.getLogger("aae.runner")
_L = {"type": "array", "items": {"type": "string"}}
RESULT_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["summary", "deliverable", "assumptions", "open_points", "blocking_questions", "confidence", "sources", "criteria_check"],
    "properties": {
        "summary": {"type": "string", "description": "conclusão em até três frases"},
        "deliverable": {"type": "string", "description": "entregável completo em Markdown, sem repetir o título"},
        "assumptions": _L, "open_points": _L,
        "blocking_questions": {**_L, "description": "só o que impede concluir a tarefa; vazio se foi concluída"},
        "confidence": {"type": "string", "enum": ["baixa", "média", "alta"]},
        "sources": {**_L, "description": "documentos, arquivos, memórias e ferramentas usados"},
        "criteria_check": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["criterion", "met", "evidence"],
                           "properties": {"criterion": {"type": "string", "description": "texto exato do critério"}, "met": {"type": "boolean"}, "evidence": {"type": "string"}}}},
    },
}


class State(TypedDict, total=False):
    task_id: Any
    execution_id: Any
    system: str
    user: str
    tools: list
    route: list
    effort: str
    conv: Any
    model: Any
    results: list | None
    calls: list
    text: str
    steps: int
    max_steps: int
    outcome: tuple


def system_prompt(agent_id: str) -> str:
    """Estável entre tarefas do mesmo agente, para aproveitar o cache de prompt."""
    reg = registry()
    a = reg.agents[agent_id]
    parts = [a.prompt, "# Critérios de qualidade\n" + a.config["docs"]["quality-criteria"].split("\n", 1)[1],
             f"# Escrita\nPastas autorizadas: {', '.join(a.permissions['write_folders'])}.", "# Suas skills"]
    for s in a.skills + a.shared_skills:
        sk = reg.skills[s]
        parts.append(sk.body.split("## Ferramentas permitidas")[0].strip() + "\n\n## Limitações" + sk.body.split("## Limitações", 1)[1].split("## Exemplo")[0].rstrip())
    return "\n\n".join(parts)


def user_prompt(db, t: Task) -> str:
    p = db.get(Project, t.project_id)
    mem = memory.relevant(db, t.project_id, t.agent_id, f"{t.title}. {t.objective}")
    deps = db.scalars(select(Task).join(TaskDependency, TaskDependency.depends_on == Task.id).where(TaskDependency.task_id == t.id)).all()
    data = {
        "projeto": project_brief(p),
        "tarefa": {"titulo": t.title, "objetivo": t.objective, "entregavel": t.deliverable, "criterios_de_aceitacao": t.acceptance_criteria, "entradas": t.inputs},
        "etapas_anteriores": [{"titulo": d.title, "agente": d.agent_id, "resultado": {k: v for k, v in (d.result or {}).items() if k != "criteria_check"}} for d in deps],
        "memoria_do_projeto": [{"tipo": m.kind, "conteudo": m.content, "origem": m.source, "confianca": m.confidence} for m in mem["project"]],
        "memoria_operacional": [m.content for m in mem["operational"]],
        "respostas_recebidas": t.context.get("answers", []), "revisoes_solicitadas": t.context.get("revisions", []),
    }
    return ("Execute a tarefa abaixo. Consulte arquivos e ferramentas quando precisar e entregue o resultado no formato exigido, verificando cada critério de aceitação "
            "com o texto exato.\n\n" + json.dumps(data, ensure_ascii=False, indent=1, default=str))


def _prepare(s: State) -> State:
    with session_scope() as db:
        t = db.get(Task, s["task_id"])
        a = registry().agents[t.agent_id]
        routing.check_budget(db, t.project_id)
        r = [(m, p.kind) for m, p in routing.route(db, t.tier)]
        ex = AgentExecution(task_id=t.id, agent_id=a.id, attempt=t.attempts, skills_used=a.skills)
        db.add(ex)
        db.flush()
        return {"execution_id": ex.id, "system": system_prompt(a.id), "user": user_prompt(db, t), "route": r, "effort": {"light": "low", "standard": "medium"}.get(t.tier, "high"),
                "tools": [{"name": n, "description": TOOLS[n].description, "schema": TOOLS[n].schema()} for n in a.tools], "steps": 0,
                "max_steps": routing.limits(db)["max_steps"], "results": None}


def _log(execution_id, entry: dict, **fields) -> None:
    with session_scope() as db:
        ex = db.get(AgentExecution, execution_id, with_for_update=True)
        ex.steps = [*ex.steps, {"at": datetime.now(timezone.utc).isoformat(), **entry}]
        for k, v in fields.items():
            setattr(ex, k, v)


def _think(s: State) -> State:
    if s["steps"] >= s["max_steps"]:
        return {"outcome": ("fail", f"O agente passou de {s['max_steps']} passos sem concluir.")}
    conv, rt, errors = s.get("conv"), s["route"], []
    with session_scope() as db:
        t = db.get(Task, s["task_id"])
        ids = {"project_id": t.project_id, "task_id": t.id, "agent_id": t.agent_id}
        try:
            routing.check_budget(db, t.project_id)
        except routing.BudgetExceeded as e:
            return {"outcome": ("block", str(e))}
    while True:
        m, kind = s["model"] if conv else rt[0]
        t0 = time.perf_counter()
        try:
            conv = conv or providers.start(kind, m.model, system=s["system"], user=s["user"], tools=s["tools"], schema=RESULT_SCHEMA, max_tokens=m.max_output_tokens, effort=s["effort"])
            st = conv.step(s["results"])
        except providers.ProviderError as e:
            with session_scope() as db:
                routing.record(db, m, e.step, t0, ok=False, **ids)
            _log(s["execution_id"], {"type": "provider_error", "model": m.model, "message": str(e)})
            errors.append(f"{m.model}: {e}")
            rt = [x for x in rt if x[0].id != m.id]
            if not rt:
                return {"outcome": ("fail", " | ".join(errors)), "route": rt}
            conv, s = None, {**s, "results": None}  # alternativa recomeça a tarefa do zero
            continue
        with session_scope() as db:
            routing.record(db, m, st, t0, **ids)
        _log(s["execution_id"], {"type": "model", "model": st.model, "tools": [c.name for c in st.calls], "input_tokens": st.input_tokens, "output_tokens": st.output_tokens}, model=st.model)
        return {"conv": conv, "model": (m, kind), "route": rt, "calls": st.calls, "text": st.text, "steps": s["steps"] + 1}


def _act(s: State) -> State:
    out = []
    for c in s["calls"]:
        err = False
        try:
            with session_scope() as db:
                t = db.get(Task, s["task_id"])
                if t.status != "running":
                    return {"outcome": ("stop", "A tarefa mudou de estado durante a execução.")}
                res = json.dumps(run_tool(ToolContext(db, t.project_id, t.agent_id, t.id), c.name, c.args), ensure_ascii=False, default=str)
        except NeedInput as e:
            _log(s["execution_id"], {"type": "input_request", "questions": e.questions})
            return {"outcome": ("input", e.questions)}
        except ToolError as e:
            res, err = str(e), True
        except Exception:
            log.exception("erro na ferramenta %s", c.name)
            res, err = "Erro interno da ferramenta. Registre como pendência se não houver alternativa.", True
        _log(s["execution_id"], {"type": "tool", "name": c.name, "args": c.args, "ok": not err, "result": res[:1500]})
        out.append((c.id, res, err))
    return {"results": out}


def _validate(s: State) -> State:
    try:
        r = json.loads(s["text"])
        missing = [k for k in RESULT_SCHEMA["required"] if k not in r]
        if missing:
            raise ValueError(", ".join(missing))
    except (ValueError, TypeError) as e:
        return {"outcome": ("fail", f"Resultado fora do formato: {e}")}
    return {"outcome": ("submit", r)}


def _after_think(s: State) -> str:
    return END if s.get("outcome") else "act" if s["calls"] else "validate"


def _graph():
    g = StateGraph(State)
    for n, f in (("prepare", _prepare), ("think", _think), ("act", _act), ("validate", _validate)):
        g.add_node(n, f)
    g.set_entry_point("prepare")
    g.add_edge("prepare", "think")
    g.add_conditional_edges("think", _after_think, ["act", "validate", END])
    g.add_conditional_edges("act", lambda s: END if s.get("outcome") else "think", ["think", END])
    g.add_edge("validate", END)
    return g.compile()


GRAPH = _graph()


def _tool_task(task_id) -> tuple:
    """Etapa determinística: executa a ferramenta com as permissões do agente, sem modelo."""
    try:
        with session_scope() as db:
            t = db.get(Task, task_id)
            ex = AgentExecution(task_id=t.id, agent_id=t.agent_id, attempt=t.attempts, model="ferramenta determinística", skills_used=[])
            db.add(ex)
            out = run_tool(ToolContext(db, t.project_id, t.agent_id, t.id), t.tool, t.inputs)
            ex.status, ex.finished_at = "succeeded", datetime.now(timezone.utc)
            ex.steps = [{"type": "tool", "name": t.tool, "ok": True, "result": json.dumps(out, ensure_ascii=False, default=str)[:1500]}]
    except ToolError as e:
        return "block", str(e)
    if t.tool == "experience_build" and out["status"] == "failed":
        bad = "; ".join(f"{c['name']} ({c['detail']})" for c in out["checks"] if c["critical"] and not c["ok"])
        return "block", f"A experiência v{out['version']} foi reprovada em teste crítico: {bad}"
    return "submit", {"summary": _describe(t.tool, out), "deliverable": to_markdown(out), "assumptions": [], "open_points": [m["item"] + ": " + m["why"] for m in out.get("missing", []) if isinstance(m, dict)],
                      "blocking_questions": [], "confidence": "alta", "sources": [f"Ferramenta {t.tool}"], "criteria_check": [], "data": json.loads(json.dumps(out, default=str))}


def _describe(tool: str, o: dict) -> str:
    match tool:
        case "model_inspect":
            c = o["counts"]
            return f"Modelo lido: {c['levels']} pavimentos, {c['rooms']} ambientes, {c['doors']} portas, {c['windows']} janelas. {len(o['missing'])} dados ausentes."
        case "experience_build":
            return f"Experiência v{o['version']} gerada: {'fiel à origem' if o['fidelity'] == 'source_faithful' else 'prévia aproximada'}, {sum(c['ok'] for c in o['checks'])} de {len(o['checks'])} testes aprovados."
        case "model_clash":
            return f"{o['count']} interferências encontradas em {o['scope']}."
        case "delivery_package":
            return f"Pacote gerado com {o['files']} arquivos. {len(o['not_approved'])} documentos ficaram fora por falta de aprovação."
        case "model_quantities":
            return f"Quantitativos extraídos de {o['source']['file']} v{o['source']['version']}."
    return "Ferramenta executada."


LABELS = {"source": "Origem", "file": "Arquivo", "version": "Versão", "status": "Estado", "counts": "Contagem", "levels": "Pavimentos", "rooms": "Ambientes", "doors": "Portas", "windows": "Janelas",
          "stairs": "Escadas", "missing": "Dados ausentes", "notes": "Observações", "checks": "Testes", "clashes": "Interferências", "name": "Nome", "area_m2": "Área (m²)", "type": "Tipo", "level": "Pavimento",
          "room_area_m2": "Área dos ambientes (m²)", "floor_slab_area_m2": "Área de laje (m²)", "wall_volume_m3": "Volume de paredes (m³)", "wall_net_area_m2": "Área líquida de paredes (m²)",
          "wall_gross_area_m2": "Área bruta de paredes (m²)", "window_area_m2": "Área de janelas (m²)", "criteria": "Critérios de medição", "scope": "Escopo", "tolerance_m": "Tolerância (m)", "count": "Quantidade",
          "severity": "Gravidade", "elevation_m": "Elevação (m)", "height_m": "Altura (m)", "width_m": "Largura (m)", "devices": "Dispositivos", "kind": "Tipo", "item": "Item", "why": "Motivo", "essential": "Essencial",
          "ok": "Aprovado", "critical": "Crítico", "detail": "Detalhe", "fidelity": "Fidelidade", "format": "Formato", "files": "Arquivos", "documents": "Documentos", "not_approved": "Sem aprovação", "demo": "Demonstração",
          "approved_source": "Origem aprovada", "passed": "Aprovada nos testes", "sun_computed": "Sol calculado", "a": "Elemento A", "b": "Elemento B", "volume_m3": "Volume sobreposto (m³)", "overlap_m2": "Sobreposição (m²)", "point": "Ponto"}


def to_markdown(o: dict) -> str:
    fmt = lambda v: "sim" if v is True else "não" if v is False else "" if v is None else ", ".join(map(str, v)) if isinstance(v, list) else str(v).replace("|", "/").replace("\n", " ")
    out = []
    for k, v in o.items():
        t = LABELS.get(k, k)
        if k.endswith("_id"):
            continue
        if isinstance(v, dict):
            out.append(f"### {t}\n\n| Item | Valor |\n|---|---|\n" + "\n".join(f"| {LABELS.get(a, a)} | {fmt(b)} |" for a, b in v.items()))
        elif isinstance(v, list) and v and isinstance(v[0], dict):
            cols = [c for c in v[0] if not isinstance(v[0][c], list) or c == "point"]
            out.append(f"### {t}\n\n|" + "|".join(LABELS.get(c, c) for c in cols) + "|\n|" + "---|" * len(cols) + "\n" + "\n".join("|" + "|".join(fmt(r.get(c)) for c in cols) + "|" for r in v))
            for r in v:
                for c, sub in r.items():
                    if isinstance(sub, list) and sub and isinstance(sub[0], dict):
                        out.append(to_markdown({f"{LABELS.get(c, c)}: {r.get('name', '')}": sub}))
        elif isinstance(v, list):
            out.append(f"### {t}\n\n" + ("\n".join(f"- {x}" for x in v) or "Nenhum."))
        else:
            out.append(f"**{t}:** {fmt(v)}")
    return "\n\n".join(out)


def execute(task_id) -> None:
    """Executa uma tarefa já atribuída e entrega o desfecho ao NEXUS."""
    with session_scope() as db:
        t = engine.lock(db, task_id)
        if t.status != "assigned":
            return
        engine.begin(db, t)
        attempt, executor = t.attempts, t.executor
    stop = threading.Event()

    def heartbeat():
        while not stop.wait(60):
            try:
                with session_scope() as db:
                    if not engine.renew(db, task_id):
                        return
            except Exception:  # queda passageira do banco: tenta de novo antes de a reserva vencer
                log.exception("reserva da tarefa %s não renovada", task_id)
    threading.Thread(target=heartbeat, daemon=True).start()
    eid = None
    try:
        if executor == "tool":
            kind, val = _tool_task(task_id)
        else:
            s = GRAPH.invoke({"task_id": task_id}, {"recursion_limit": 100})
            eid, (kind, val) = s.get("execution_id"), s["outcome"]
            if s.get("conv"):
                s["conv"].close()
    except (routing.NoModel, routing.BudgetExceeded) as e:
        kind, val = "block", str(e)
    except Exception as e:
        log.exception("falha na tarefa %s", task_id)
        kind, val = "fail", f"Erro interno: {type(e).__name__}"
    finally:
        stop.set()
    with session_scope() as db:
        t = engine.lock(db, task_id)
        ex = db.get(AgentExecution, eid) if eid else db.scalar(select(AgentExecution).where(AgentExecution.task_id == task_id, AgentExecution.attempt == attempt, AgentExecution.status == "running").limit(1))
        stale = t.status != "running" or t.attempts != attempt
        if ex:
            ex.finished_at = datetime.now(timezone.utc)
            ex.status = "succeeded" if kind in ("submit", "input") and not stale else "failed"
            ex.error = None if kind in ("submit", "input") else str(val)
        if stale:  # cancelada ou recuperada por outro worker: o resultado atrasado é descartado
            return
        if kind == "submit":
            engine.submit(db, t, val)
        elif kind == "input":
            engine.ask_input(db, t, val)
        elif kind == "block":
            engine.block(db, t, val)
        else:
            engine.fail(db, t, str(val))
