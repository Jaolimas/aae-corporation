"""Regera docs/AGENTES.md, docs/SKILLS.md e docs/WORKFLOWS.md a partir das definições. Uso: python scripts/gerar_docs.py"""
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from aae.registry import registry  # noqa: E402

AREAS = {"DIR": "Direção executiva", "CLI": "Atendimento e relacionamento", "ARC": "Arquitetura", "ENG": "Engenharia", "INT": "Design de interiores", "BIM": "BIM e modelagem",
         "VIS": "Visualização e experiência", "COST": "Custos e construção", "QA": "Qualidade e conformidade", "SYS": "Infraestrutura e dados"}
r = registry()
agents = sorted(r.agents.values(), key=lambda a: a.id)
areas = defaultdict(list)
for a in agents:
    areas[a.id.split("-")[0]].append(a)
assert set(areas) == set(AREAS) and len(agents) == 47


def write(name, lines):
    (ROOT / "docs" / name).write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


o = ["# Os 47 agentes", "", "Gerado por `scripts/gerar_docs.py`. A equipe é fixa: o sistema recusa iniciar com número diferente de 47. Todos recebem também as skills comuns de segurança e comunicação.", ""]
for k, name in AREAS.items():
    o += [f"## {name} ({len(areas[k])})", "", "| Código | Agente | Cargo | Nível de modelo | Skills próprias |", "|---|---|---|---|---|"]
    for a in areas[k]:
        path = next((ROOT / "agents").glob(f"*/{a.id}/agent.yaml")).relative_to(ROOT).as_posix()
        o.append(f"| [{a.id}](../{path}) | {a.name} | {a.title} | {a.tier} | {', '.join(f'`{s}`' for s in a.skills)} |")
    o.append("")
write("AGENTES.md", o)

owner, by = defaultdict(list), defaultdict(list)
for a in agents:
    for s in a.skills:
        owner[s].append(a.id)
for s in sorted(r.skills.values(), key=lambda s: (s.department, s.id)):
    by[s.department].append(s)
o = ["# Skills", "", f"Gerado por `scripts/gerar_docs.py`. São {len(r.skills)} skills. Cada `SKILL.md` traz objetivo, instruções, entradas, saídas, ferramentas, limites, critérios de qualidade e versão.", ""]
for d, items in by.items():
    o += [f"## {d} ({len(items)})", "", "| Skill | Para que serve | Agentes |", "|---|---|---|"] + [f"| `{s.id}` | {s.description} | {', '.join(owner[s.id]) or 'todos'} |" for s in items] + [""]
write("SKILLS.md", o)

flows = sorted(r.workflows.values(), key=lambda w: w["number"])
o = ["# Workflows", "", "Gerado por `scripts/gerar_docs.py` a partir de `orchestration/workflows/`. O NEXUS cria todas as etapas ao iniciar e libera cada uma quando as dependências terminam.", ""]
for w in flows:
    title = {s["key"]: s["title"] for s in w["steps"]}
    o += [f"## {w['number']}. {w['name']}", "", w["description"], "", "| Etapa | Responsável | Depende de |", "|---|---|---|"]
    o += [f"| {s['title']} | {s.get('agent') or 'Pessoa'} | {', '.join(title[d] for d in s.get('depends_on', [])) or 'início'} |" for s in w["steps"]] + [""]
write("WORKFLOWS.md", o)
if __name__ == "__main__":
    print(f"{len(agents)} agentes, {len(r.skills)} skills, {len(flows)} workflows")
    if "--resumo" in sys.argv:
        for k, n in AREAS.items():
            print(f"- **{n} ({len(areas[k])}):** " + "; ".join(f"{a.id} {a.title}" for a in areas[k]) + ".")
        for w in flows:
            print(f"| {w['number']} | {w['name']} | {len(w['steps'])} |", [s["title"] for s in w["steps"] if not s.get("agent")])
        for d, i in by.items():
            print(d, len(i), end="; ")
