"""Lê agentes, skills e workflows dos arquivos (fonte da verdade), valida e sincroniza com o banco."""
import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

import yaml
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .config import get_settings
from .db.models import Agent, AgentSkill, Skill, Workflow

ROSTER_SIZE = 47
DEPARTMENTS = {
    "executive": "Direção executiva", "client-services": "Atendimento e relacionamento", "architecture": "Arquitetura",
    "engineering": "Engenharia", "interiors": "Design de interiores", "bim": "BIM e modelagem",
    "visualization": "Visualização e experiência", "cost-construction": "Custos e construção",
    "quality-compliance": "Qualidade e conformidade", "infrastructure-data": "Infraestrutura e dados",
}
AGENT_FILES = ("agent.yaml", "system-prompt.md", "responsibilities.md", "skills.yaml", "tools.yaml",
               "permissions.yaml", "inputs.md", "outputs.md", "quality-criteria.md")


class RegistryError(RuntimeError):
    pass


@dataclass
class SkillDef:
    id: str
    title: str
    description: str
    department: str
    status: str
    tools: list[str]
    body: str
    raw: str
    extras: dict[str, str] = field(default_factory=dict)


@dataclass
class AgentDef:
    id: str
    name: str
    title: str
    department: str
    mission: str
    tier: str
    folder: str
    collaborators: list[str]
    skills: list[str]
    shared_skills: list[str]
    tools: list[str]
    permissions: dict
    prompt: str
    config: dict


@dataclass
class Registry:
    agents: dict[str, AgentDef]
    skills: dict[str, SkillDef]
    workflows: dict[str, dict]


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def _load_skill(path: Path) -> SkillDef:
    raw = _read(path)
    m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
    if not m:
        raise RegistryError(f"{path}: cabeçalho ausente")
    fm = yaml.safe_load(m[1])
    if fm["name"] != path.parent.name or fm["department"] != path.parent.parent.name:
        raise RegistryError(f"{path}: nome ou departamento não corresponde à pasta")
    extras = {p.stem: _read(p) for p in sorted(path.parent.glob("*.md")) if p.name != "SKILL.md"}
    return SkillDef(fm["name"], fm["title"], fm["description"], fm["department"], fm["status"], fm["tools"], m[2].strip(), raw, extras)


def _load_agent(d: Path) -> AgentDef:
    missing = [f for f in AGENT_FILES if not (d / f).is_file()]
    if missing:
        raise RegistryError(f"{d.name}: faltam {', '.join(missing)}")
    a, sk, tl, pm = (yaml.safe_load(_read(d / f)) for f in ("agent.yaml", "skills.yaml", "tools.yaml", "permissions.yaml"))
    if a["id"] != d.name or a["department"] != d.parent.name:
        raise RegistryError(f"{d}: id ou departamento não corresponde à pasta")
    docs = {k: _read(d / f"{k}.md") for k in ("responsibilities", "inputs", "outputs", "quality-criteria", "system-prompt")}
    return AgentDef(a["id"], a["name"], a["title"], a["department"], a["mission"], a["model_tier"], a["output_folder"],
                    a["collaborators"], sk["skills"], sk["shared_skills"], tl["tools"], pm["permissions"],
                    docs["system-prompt"], {**a, **sk, **tl, **pm, "docs": docs})


def load(agents_dir: Path, skills_dir: Path, workflows_dir: Path) -> Registry:
    from .nexus.tools import TOOLS  # importação tardia: tools depende do registro
    from .nexus.approvals import KINDS
    from .storage import FOLDERS

    skills: dict[str, SkillDef] = {}
    for p in sorted(skills_dir.glob("*/*/SKILL.md")):
        s = _load_skill(p)
        if s.id in skills:
            raise RegistryError(f"Skill duplicada: {s.id}")
        skills[s.id] = s
    agents: dict[str, AgentDef] = {}
    for d in sorted(x.parent for x in agents_dir.glob("*/*/agent.yaml")):
        a = _load_agent(d)
        if a.id in agents:
            raise RegistryError(f"Agente duplicado: {a.id}")
        agents[a.id] = a
    if len(agents) != ROSTER_SIZE:
        raise RegistryError(f"O quadro tem {len(agents)} agentes; são exatamente {ROSTER_SIZE}.")
    for a in agents.values():
        for s in a.skills + a.shared_skills:
            if s not in skills:
                raise RegistryError(f"{a.id}: skill inexistente {s}")
        for t in a.tools:
            if t not in TOOLS:
                raise RegistryError(f"{a.id}: ferramenta inexistente {t}")
        for c in a.collaborators:
            if c not in agents:
                raise RegistryError(f"{a.id}: colaborador inexistente {c}")
        if any(f not in FOLDERS for f in a.permissions["write_folders"]) or a.folder not in FOLDERS:
            raise RegistryError(f"{a.id}: pasta de saída desconhecida")
        if a.permissions.get("approve") or a.permissions.get("publish_experience") or a.permissions.get("external_sharing"):
            raise RegistryError(f"{a.id}: agentes não podem aprovar, publicar ou compartilhar")
    for s in skills.values():
        if any(t not in TOOLS for t in s.tools):
            raise RegistryError(f"{s.id}: ferramenta inexistente")

    workflows = {}
    for p in sorted(workflows_dir.glob("*.yaml")):
        w = yaml.safe_load(_read(p))
        keys: list[str] = []
        for s in w["steps"]:
            if s["key"] in keys or any(d not in keys for d in s["depends_on"]):
                raise RegistryError(f"{p.name}: etapa {s['key']} repetida ou com dependência fora de ordem")
            keys.append(s["key"])
            if s.get("executor") != "human" and s["agent"] not in agents:
                raise RegistryError(f"{p.name}: agente inexistente {s['agent']}")
            if s.get("tool") and s["tool"] not in agents[s["agent"]].tools:
                raise RegistryError(f"{p.name}: {s['agent']} não tem a ferramenta {s['tool']}")
            if s.get("approval") and s["approval"] not in KINDS:
                raise RegistryError(f"{p.name}: aprovação desconhecida {s['approval']}")
        workflows[w["id"]] = w
    for w in workflows.values():
        if any(n not in workflows for n in w["next"]):
            raise RegistryError(f"{w['id']}: próximo workflow inexistente")
    return Registry(agents, skills, workflows)


@lru_cache
def registry() -> Registry:
    s = get_settings()
    return load(s.agents_dir, s.skills_dir, s.workflows_dir)


def _hash(x) -> str:
    return hashlib.sha256((x if isinstance(x, str) else json.dumps(x, sort_keys=True, ensure_ascii=False)).encode()).hexdigest()


def sync(db: Session) -> None:
    reg = registry()
    known = {s.id: s for s in db.scalars(select(Skill))}
    for s in reg.skills.values():
        content = s.raw + "".join(f"\n\n<!-- {k}.md -->\n\n{v}" for k, v in s.extras.items())
        h, row = _hash(content), known.get(s.id)
        if not row:
            db.add(Skill(id=s.id, title=s.title, description=s.description, department=s.department, status=s.status,
                         content=content, content_hash=h, history=[]))
        elif row.content_hash != h:
            row.history = [*row.history, {"version": row.version, "hash": row.content_hash,
                                          "replaced_at": datetime.now(timezone.utc).isoformat()}]
            row.version += 1
            row.title, row.description, row.department, row.status = s.title, s.description, s.department, s.status
            row.content, row.content_hash, row.updated_at = content, h, datetime.now(timezone.utc)
    for sid in known.keys() - reg.skills.keys():
        known[sid].status = "retired"
    rows = {a.id: a for a in db.scalars(select(Agent))}
    for a in reg.agents.values():
        h = _hash(a.config)
        text = " ".join([a.title, a.config["keywords"], a.mission, a.config["docs"]["responsibilities"].split("## Limites")[0],
                         *(f"{reg.skills[s].title} {reg.skills[s].description} {reg.skills[s].body.split('## Ferramentas')[0]}" for s in a.skills)])
        row = rows.get(a.id)
        if not row:
            db.add(Agent(id=a.id, name=a.name, title=a.title, department=a.department, mission=a.mission,
                         config=a.config, config_hash=h, search_text=text))
        elif row.config_hash != h or row.search_text != text:
            row.name, row.title, row.department, row.mission = a.name, a.title, a.department, a.mission
            row.config, row.config_hash, row.search_text = a.config, h, text
            row.updated_at = datetime.now(timezone.utc)
    db.flush()
    db.execute(delete(AgentSkill))
    db.add_all([AgentSkill(agent_id=a.id, skill_id=s, shared=shared) for a in reg.agents.values()
                for group, shared in ((a.skills, False), (a.shared_skills, True)) for s in group])
    for w in reg.workflows.values():
        db.merge(Workflow(id=w["id"], number=w["number"], name=w["name"], description=w["description"], definition=w))
    db.flush()
