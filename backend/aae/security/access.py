"""Papéis, permissões e a única porta de entrada para dados de projeto."""
import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.models import Permission, Project, ProjectMember, Role, RolePermission, User

PERMISSIONS = {
    "projects.view": "Ver projetos de que participa",
    "projects.manage": "Criar e editar projetos, equipe e briefing",
    "projects.address": "Ver o endereço do terreno",
    "clients.manage": "Cadastrar e editar clientes",
    "files.upload": "Enviar arquivos",
    "tasks.operate": "Iniciar workflows e operar tarefas",
    "approvals.client": "Registrar decisões de apresentação ao cliente",
    "approvals.technical": "Aprovar documentos técnicos (exige registro profissional)",
    "approvals.financial": "Aprovar compromissos financeiros e contratos",
    "approvals.publication": "Aprovar publicação e compartilhamento",
    "approvals.admin": "Aprovar ações destrutivas",
    "agents.manage": "Pausar agentes e revisar memória operacional",
    "memory.manage": "Corrigir a memória do projeto",
    "operations.view": "Ver operações e métricas",
    "audit.view": "Ver auditoria",
    "settings.manage": "Alterar modelos, limites e backups",
    "users.manage": "Gerenciar usuários",
}
_team = {"projects.view", "files.upload", "tasks.operate"}
ROLES = {
    "admin": ("Administrador", "Configura o sistema e os acessos", True, set(PERMISSIONS)),
    "director": ("Direção", "Decide sobre projetos, finanças e publicação", True,
                 set(PERMISSIONS) - {"users.manage", "settings.manage", "approvals.admin"}),
    "project_manager": ("Gestão de projetos", "Conduz os projetos de que participa", False,
                        _team | {"projects.manage", "projects.address", "clients.manage", "approvals.client",
                                 "approvals.publication", "memory.manage", "operations.view"}),
    "licensed_professional": ("Profissional habilitado", "Valida documentos técnicos com registro CREA ou CAU", False,
                              _team | {"projects.address", "approvals.technical", "memory.manage"}),
    "collaborator": ("Equipe", "Trabalha nos projetos de que participa", False, _team),
    "client": ("Cliente", "Vê entregas aprovadas do próprio projeto", False, {"projects.view", "approvals.client"}),
}


def seed_roles(db: Session) -> None:
    for pid, desc in PERMISSIONS.items():
        db.merge(Permission(id=pid, description=desc))
    for rid, (name, desc, everything, _) in ROLES.items():
        db.merge(Role(id=rid, name=name, description=desc, all_projects=everything))
    db.flush()
    current = {(r.role_id, r.permission_id): r for r in db.scalars(select(RolePermission))}
    wanted = {(rid, p) for rid, spec in ROLES.items() for p in spec[3]}
    for key in current.keys() - wanted:
        db.delete(current[key])
    for rid, p in wanted - current.keys():
        db.add(RolePermission(role_id=rid, permission_id=p))
    db.flush()


def permissions_of(user: User) -> set[str]:
    return ROLES[user.role_id][3]


def can(user: User, permission: str) -> bool:
    return permission in permissions_of(user)


def is_client(user: User) -> bool:
    return user.role_id == "client"


def visible_projects(user: User):
    """Seleção de projetos que o usuário pode ver. Toda listagem parte daqui."""
    q = select(Project)
    if not user.role.all_projects:
        q = q.join(ProjectMember, ProjectMember.project_id == Project.id).where(ProjectMember.user_id == user.id)
    return q


def project_or_404(db: Session, user: User, project_id: uuid.UUID) -> Project:
    """Responde 404, e não 403, para não revelar que o projeto existe."""
    p = db.scalar(visible_projects(user).where(Project.id == project_id))
    if not p:
        raise HTTPException(404, "Projeto não encontrado.")
    return p
