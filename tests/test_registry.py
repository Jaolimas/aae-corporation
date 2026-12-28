import re

from sqlalchemy import func, select

from aae.config import ROOT
from aae.db.models import Agent, AgentSkill, Skill, Workflow
from aae.db.session import session_scope
from aae.nexus.tools import TOOLS
from aae.registry import DEPARTMENTS, RegistryError, load, registry
from aae.storage import FOLDERS


def test_exactly_47_agents_in_10_departments():
    r = registry()
    assert len(r.agents) == 47 and {a.department for a in r.agents.values()} == set(DEPARTMENTS) and len(DEPARTMENTS) == 10


def test_every_agent_has_prompt_skills_tools_and_limits():
    for a in registry().agents.values():
        assert len(a.prompt) > 400 and a.skills and a.tools and a.collaborators, a.id
        assert not any(a.permissions[k] for k in ("approve", "publish_experience", "external_sharing", "financial_commitment", "destructive_actions", "modify_architectural_source")), a.id
        assert all(f in FOLDERS for f in a.permissions["write_folders"])
    assert [a.id for a in registry().agents.values() if a.permissions["build_experience"]] == ["VIS-04"]


def test_every_skill_is_owned_and_documented():
    r = registry()
    used = {s for a in r.agents.values() for s in a.skills + a.shared_skills}
    for s in r.skills.values():
        assert s.id in used, s.id
        for h in ("Objetivo", "Entradas", "Instruções operacionais", "Ferramentas permitidas", "Limitações", "Exemplo"):
            assert re.search(rf"^## .*{h}", s.body, re.M), (s.id, h)


def test_vis04_skill_has_its_eleven_documents():
    assert len(registry().skills["luxury-architectural-experience"].extras) == 11


def test_all_tools_used():
    assert {t for a in registry().agents.values() for t in a.tools} == set(TOOLS)


def test_48th_agent_is_refused(tmp_path):
    import shutil
    shutil.copytree(ROOT / "agents", tmp_path / "agents")
    shutil.copytree(tmp_path / "agents/architecture/ARC-01", tmp_path / "agents/architecture/ARC-99")
    f = tmp_path / "agents/architecture/ARC-99/agent.yaml"
    f.write_text(f.read_text(encoding="utf-8").replace("ARC-01", "ARC-99"), encoding="utf-8")
    try:
        load(tmp_path / "agents", ROOT / "skills", ROOT / "orchestration/workflows")
    except RegistryError as e:
        assert "exatamente 47" in str(e)
    else:
        raise AssertionError("aceitou um 48º agente")


def test_database_mirrors_files(app):
    with session_scope() as db:
        n = lambda m: db.scalar(select(func.count()).select_from(m))
        assert (n(Agent), n(Skill), n(Workflow)) == (47, len(registry().skills), 8) and n(AgentSkill) >= 176
