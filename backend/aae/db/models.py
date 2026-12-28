import uuid
from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (BigInteger, Boolean, CheckConstraint, Computed, Date, DateTime, Float, ForeignKey, Index,
                        Integer, MetaData, Numeric, String, Text, UniqueConstraint, func)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, TSVECTOR, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

EMBED_DIM = 768
TASK_STATES = ("queued", "assigned", "running", "waiting_for_input", "waiting_for_approval", "approved",
               "rejected", "blocked", "failed", "completed", "cancelled")


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention={
        "ix": "ix_%(table_name)s_%(column_0_N_name)s", "uq": "uq_%(table_name)s_%(column_0_N_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s", "fk": "fk_%(table_name)s_%(column_0_name)s",
        "pk": "pk_%(table_name)s"})


def _in(col, values):
    return f"{col} IN ({', '.join(repr(v) for v in values)})"


def pk():
    return mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)


def now():
    return mapped_column(DateTime(timezone=True), server_default=func.clock_timestamp(), nullable=False)


def fk(target, null=False, ondelete="CASCADE", index=True):
    return mapped_column(ForeignKey(target, ondelete=ondelete), nullable=null, index=index)


Uid = Mapped[uuid.UUID]
OptUid = Mapped[uuid.UUID | None]
OptStr = Mapped[str | None]
OptDt = Mapped[datetime | None]


# --- Identidade e acesso ---------------------------------------------------
class Role(Base):
    __tablename__ = "roles"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(Text, default="")
    all_projects: Mapped[bool] = mapped_column(Boolean, default=False)


class Permission(Base):
    __tablename__ = "permissions"
    id: Mapped[str] = mapped_column(String(60), primary_key=True)
    description: Mapped[str] = mapped_column(Text, default="")


class RolePermission(Base):
    __tablename__ = "role_permissions"
    role_id: Mapped[str] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True)
    permission_id: Mapped[str] = mapped_column(ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True)


class User(Base):
    __tablename__ = "users"
    id: Uid = pk()
    email: Mapped[str] = mapped_column(String(254), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(Text)
    role_id: Mapped[str] = fk("roles.id", ondelete="RESTRICT")
    professional_registration: OptStr = mapped_column(String(60))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = now()
    role: Mapped[Role] = relationship(lazy="joined")


class UserSession(Base):
    __tablename__ = "user_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Uid = fk("users.id")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = now()


# --- Clientes e projetos ---------------------------------------------------
class Client(Base):
    __tablename__ = "clients"
    id: Uid = pk()
    name: Mapped[str] = mapped_column(String(160))
    email: OptStr = mapped_column(String(254))
    phone: OptStr = mapped_column(String(40))
    notes: Mapped[str] = mapped_column(Text, default="")
    created_by: OptUid = fk("users.id", True, "SET NULL")
    created_at: Mapped[datetime] = now()


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (CheckConstraint(_in("status", ("active", "on_hold", "completed", "cancelled")), name="status"),)
    id: Uid = pk()
    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(160))
    client_id: Uid = fk("clients.id", ondelete="RESTRICT")
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)
    phase: Mapped[str] = mapped_column(String(40), default="briefing")
    address: OptStr = mapped_column(Text)  # acesso restrito: projects.address
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    briefing: Mapped[dict] = mapped_column(JSONB, default=dict)
    ai_budget_usd: Mapped[float | None] = mapped_column(Numeric(12, 2))
    version: Mapped[int] = mapped_column(Integer, default=1)
    start_date: Mapped[date | None] = mapped_column(Date)
    created_by: OptUid = fk("users.id", True, "SET NULL")
    created_at: Mapped[datetime] = now()
    client: Mapped[Client] = relationship(lazy="joined")


class ProjectMember(Base):
    __tablename__ = "project_members"
    project_id: Uid = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True)
    user_id: Uid = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True)
    created_at: Mapped[datetime] = now()


class ProjectVersion(Base):
    __tablename__ = "project_versions"
    __table_args__ = (UniqueConstraint("project_id", "version"),)
    id: Uid = pk()
    project_id: Uid = fk("projects.id")
    version: Mapped[int] = mapped_column(Integer)
    change: Mapped[str] = mapped_column(Text)
    snapshot: Mapped[dict] = mapped_column(JSONB)
    user_id: OptUid = fk("users.id", True, "SET NULL")
    created_at: Mapped[datetime] = now()


class ProjectAsset(Base):
    __tablename__ = "project_assets"
    __table_args__ = (UniqueConstraint("project_id", "folder", "name", "version"),)
    id: Uid = pk()
    project_id: Uid = fk("projects.id")
    folder: Mapped[str] = mapped_column(String(120))
    name: Mapped[str] = mapped_column(String(200))
    version: Mapped[int] = mapped_column(Integer, default=1)
    storage_key: Mapped[str] = mapped_column(Text)
    media_type: Mapped[str] = mapped_column(String(120))
    size: Mapped[int] = mapped_column(BigInteger)
    sha256: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft | approved
    uploaded_by: OptUid = fk("users.id", True, "SET NULL")
    created_at: Mapped[datetime] = now()


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (UniqueConstraint("project_id", "slug", "version"),
                      CheckConstraint(_in("status", ("draft", "in_review", "approved", "rejected", "superseded")), name="status"))
    id: Uid = pk()
    project_id: Uid = fk("projects.id")
    task_id: OptUid = fk("tasks.id", True, "SET NULL")
    slug: Mapped[str] = mapped_column(String(160))
    title: Mapped[str] = mapped_column(String(240))
    folder: Mapped[str] = mapped_column(String(120))
    version: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(20), default="draft")
    content: Mapped[str] = mapped_column(Text)
    author_agent: OptStr = fk("agents.id", True, "SET NULL")
    author_user: OptUid = fk("users.id", True, "SET NULL")
    created_at: Mapped[datetime] = now()


# --- Agentes e skills ------------------------------------------------------
class Agent(Base):
    __tablename__ = "agents"
    id: Mapped[str] = mapped_column(String(12), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    title: Mapped[str] = mapped_column(String(160))
    department: Mapped[str] = mapped_column(String(40), index=True)
    mission: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="active")  # active | paused
    config: Mapped[dict] = mapped_column(JSONB)
    config_hash: Mapped[str] = mapped_column(String(64))
    search_text: Mapped[str] = mapped_column(Text, default="")
    search: Mapped[str] = mapped_column(TSVECTOR, Computed("to_tsvector('portuguese', search_text)", persisted=True))
    updated_at: Mapped[datetime] = now()
    __table_args__ = (Index("ix_agents_search", "search", postgresql_using="gin"),)


class Skill(Base):
    __tablename__ = "skills"
    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)
    department: Mapped[str] = mapped_column(String(40), index=True)
    status: Mapped[str] = mapped_column(String(20), default="active")
    version: Mapped[int] = mapped_column(Integer, default=1)
    content: Mapped[str] = mapped_column(Text)
    content_hash: Mapped[str] = mapped_column(String(64))
    history: Mapped[list] = mapped_column(JSONB, default=list)
    updated_at: Mapped[datetime] = now()


class AgentSkill(Base):
    __tablename__ = "agent_skills"
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[str] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True, index=True)
    shared: Mapped[bool] = mapped_column(Boolean, default=False)


# --- Orquestração ----------------------------------------------------------
class Workflow(Base):
    __tablename__ = "workflows"
    id: Mapped[str] = mapped_column(String(60), primary_key=True)
    number: Mapped[int] = mapped_column(Integer, unique=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)
    definition: Mapped[dict] = mapped_column(JSONB)


class WorkflowExecution(Base):
    __tablename__ = "workflow_executions"
    id: Uid = pk()
    workflow_id: Mapped[str] = fk("workflows.id", ondelete="RESTRICT")
    project_id: Uid = fk("projects.id")
    status: Mapped[str] = mapped_column(String(20), default="running", index=True)  # running|completed|cancelled
    started_by: OptUid = fk("users.id", True, "SET NULL")
    created_at: Mapped[datetime] = now()
    finished_at: OptDt = mapped_column(DateTime(timezone=True))


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (CheckConstraint(_in("status", TASK_STATES), name="status"),
                      Index("ix_tasks_queue", "status", "run_after"),)
    id: Uid = pk()
    project_id: Uid = fk("projects.id")
    workflow_execution_id: OptUid = fk("workflow_executions.id", True)
    parent_id: OptUid = fk("tasks.id", True, "SET NULL")
    step_key: OptStr = mapped_column(String(60))
    sequence: Mapped[int] = mapped_column(Integer, default=0)
    title: Mapped[str] = mapped_column(String(240))
    agent_id: OptStr = fk("agents.id", True, "RESTRICT")  # nulo = etapa humana
    collaborators: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    objective: Mapped[str] = mapped_column(Text)
    context: Mapped[dict] = mapped_column(JSONB, default=dict)
    inputs: Mapped[dict] = mapped_column(JSONB, default=dict)
    deliverable: Mapped[str] = mapped_column(Text)
    acceptance_criteria: Mapped[list] = mapped_column(JSONB, default=list)
    executor: Mapped[str] = mapped_column(String(20), default="agent")  # agent | tool | human
    tool: OptStr = mapped_column(String(60))
    folder: Mapped[str] = mapped_column(String(120), default="documents")
    tier: Mapped[str] = mapped_column(String(20), default="standard")
    approval_kind: OptStr = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(24), default="queued")
    status_reason: OptStr = mapped_column(Text)
    result: Mapped[dict | None] = mapped_column(JSONB)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    run_after: Mapped[datetime] = now()
    lease_until: OptDt = mapped_column(DateTime(timezone=True))
    created_by: OptUid = fk("users.id", True, "SET NULL")
    created_at: Mapped[datetime] = now()
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    finished_at: OptDt = mapped_column(DateTime(timezone=True))


class TaskDependency(Base):
    __tablename__ = "task_dependencies"
    __table_args__ = (CheckConstraint("task_id <> depends_on", name="self"),)
    task_id: Uid = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True)
    depends_on: Uid = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True, index=True)


class TaskEvent(Base):
    __tablename__ = "task_events"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    task_id: Uid = fk("tasks.id")
    from_status: OptStr = mapped_column(String(24))
    to_status: Mapped[str] = mapped_column(String(24))
    actor: Mapped[str] = mapped_column(String(80))
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = now()


class AgentExecution(Base):
    __tablename__ = "agent_executions"
    id: Uid = pk()
    task_id: Uid = fk("tasks.id")
    agent_id: Mapped[str] = fk("agents.id")
    attempt: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), default="running")  # running|succeeded|failed
    model: OptStr = mapped_column(String(120))
    skills_used: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    steps: Mapped[list] = mapped_column(JSONB, default=list)
    error: OptStr = mapped_column(Text)
    started_at: Mapped[datetime] = now()
    finished_at: OptDt = mapped_column(DateTime(timezone=True))


class Approval(Base):
    __tablename__ = "approvals"
    __table_args__ = (CheckConstraint(_in("status", ("pending", "approved", "rejected", "cancelled")), name="status"),)
    id: Uid = pk()
    project_id: Uid = fk("projects.id")
    task_id: OptUid = fk("tasks.id", True)
    kind: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(240))
    reason: Mapped[str] = mapped_column(Text, default="")
    payload: Mapped[dict] = mapped_column(JSONB, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    requested_by_agent: OptStr = fk("agents.id", True, "SET NULL")
    requested_by_user: OptUid = fk("users.id", True, "SET NULL")
    decided_by: OptUid = fk("users.id", True, "RESTRICT")
    justification: OptStr = mapped_column(Text)
    created_at: Mapped[datetime] = now()
    decided_at: OptDt = mapped_column(DateTime(timezone=True))


# --- Memória ---------------------------------------------------------------
class ProjectMemory(Base):
    __tablename__ = "project_memory"
    id: Uid = pk()
    project_id: Uid = fk("projects.id")
    kind: Mapped[str] = mapped_column(String(30))  # briefing|decision|preference|fact|approval
    content: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(160))
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    corrected_by: OptUid = fk("project_memory.id", True, "SET NULL")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    embedding = mapped_column(Vector(EMBED_DIM), nullable=True)
    search: Mapped[str] = mapped_column(TSVECTOR, Computed("to_tsvector('portuguese', content)", persisted=True))
    created_at: Mapped[datetime] = now()
    __table_args__ = (Index("ix_project_memory_search", "search", postgresql_using="gin"),
                      CheckConstraint("confidence BETWEEN 0 AND 1", name="confidence"),)


class AgentMemory(Base):
    """Memória operacional. Vale para todos os projetos, por isso só entra em uso após revisão humana."""
    __tablename__ = "agent_memory"
    id: Uid = pk()
    agent_id: OptStr = fk("agents.id", True)
    content: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(160))
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    status: Mapped[str] = mapped_column(String(20), default="proposed")  # proposed|active|archived
    embedding = mapped_column(Vector(EMBED_DIM), nullable=True)
    search: Mapped[str] = mapped_column(TSVECTOR, Computed("to_tsvector('portuguese', content)", persisted=True))
    created_at: Mapped[datetime] = now()
    __table_args__ = (Index("ix_agent_memory_search", "search", postgresql_using="gin"),)


# --- IA, custos e operação -------------------------------------------------
class AiProvider(Base):
    __tablename__ = "ai_providers"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    kind: Mapped[str] = mapped_column(String(30))  # anthropic|openai_compat|ollama
    local: Mapped[bool] = mapped_column(Boolean, default=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    credential_env: Mapped[str] = mapped_column(String(60))


class AiModel(Base):
    __tablename__ = "ai_models"
    __table_args__ = (UniqueConstraint("provider_id", "model"),)
    id: Uid = pk()
    provider_id: Mapped[str] = fk("ai_providers.id")
    model: Mapped[str] = mapped_column(String(120))
    tier: Mapped[str] = mapped_column(String(20))  # light|standard|advanced
    priority: Mapped[int] = mapped_column(Integer, default=100)
    input_usd_mtok: Mapped[float] = mapped_column(Numeric(10, 4), default=0)
    output_usd_mtok: Mapped[float] = mapped_column(Numeric(10, 4), default=0)
    max_output_tokens: Mapped[int] = mapped_column(Integer, default=16000)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)


class ModelUsage(Base):
    __tablename__ = "model_usage"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    project_id: OptUid = fk("projects.id", True, "SET NULL")
    task_id: OptUid = fk("tasks.id", True, "SET NULL")
    agent_id: OptStr = fk("agents.id", True, "SET NULL")
    provider_id: Mapped[str] = mapped_column(String(40))
    model: Mapped[str] = mapped_column(String(120))
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[float] = mapped_column(Numeric(12, 6), default=0)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    ok: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)


class Integration(Base):
    __tablename__ = "integrations"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(30))  # available|needs_credentials|not_implemented
    detail: Mapped[str] = mapped_column(Text)


class AuditLog(Base):
    """Somente inserção: um gatilho no banco recusa UPDATE e DELETE."""
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    actor_type: Mapped[str] = mapped_column(String(10))  # user|agent|system
    actor: Mapped[str] = mapped_column(String(80))
    action: Mapped[str] = mapped_column(String(80), index=True)
    project_id: OptUid = mapped_column(UUID(as_uuid=True), index=True)
    target: Mapped[str] = mapped_column(String(160), default="")
    detail: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)


class Notification(Base):
    __tablename__ = "notifications"
    id: Uid = pk()
    project_id: OptUid = fk("projects.id", True)
    level: Mapped[str] = mapped_column(String(10), default="info")  # info|warning|error
    title: Mapped[str] = mapped_column(String(240))
    link: OptStr = mapped_column(String(240))
    resolved: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = now()


class Setting(Base):
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(String(60), primary_key=True)
    value: Mapped[dict] = mapped_column(JSONB)


# --- Planejamento, custos e visualização -----------------------------------
class ScheduleItem(Base):
    __tablename__ = "schedule_items"
    __table_args__ = (UniqueConstraint("project_id", "key"), CheckConstraint("duration_days >= 0", name="duration"),
                      CheckConstraint("progress BETWEEN 0 AND 100", name="progress"))
    id: Uid = pk()
    project_id: Uid = fk("projects.id")
    key: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(200))
    duration_days: Mapped[int] = mapped_column(Integer)
    depends_on: Mapped[list[str]] = mapped_column(ARRAY(String), default=list)
    progress: Mapped[int] = mapped_column(Integer, default=0)
    position: Mapped[int] = mapped_column(Integer, default=0)


class BudgetItem(Base):
    __tablename__ = "budget_items"
    id: Uid = pk()
    project_id: Uid = fk("projects.id")
    category: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(String(240))
    quantity: Mapped[float] = mapped_column(Numeric(14, 3))
    unit: Mapped[str] = mapped_column(String(20))
    unit_cost: Mapped[float | None] = mapped_column(Numeric(14, 2))  # nulo = sem cotação
    source: Mapped[str] = mapped_column(String(200), default="")
    position: Mapped[int] = mapped_column(Integer, default=0)


class Experience(Base):
    __tablename__ = "experiences"
    __table_args__ = (UniqueConstraint("project_id", "version"),)
    id: Uid = pk()
    project_id: Uid = fk("projects.id")
    version: Mapped[int] = mapped_column(Integer)
    source_asset_id: Uid = fk("project_assets.id", ondelete="RESTRICT")
    status: Mapped[str] = mapped_column(String(20), default="ready")  # ready|failed|published|retired
    fidelity: Mapped[str] = mapped_column(String(20))  # source_faithful|approximate
    report: Mapped[dict] = mapped_column(JSONB)
    files: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = now()
    published_at: OptDt = mapped_column(DateTime(timezone=True))
