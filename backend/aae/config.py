from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    aae_env: str = "development"
    aae_desktop: bool = False  # programa instalado: uma pessoa, este computador, entrada pela conta do Claude Code
    aae_launch_key: str = ""
    aae_claude_path: str = ""
    aae_home: Path = Path.home() / ".aae"
    database_url: str = ""
    redis_url: str = ""
    aae_setup_token: str = ""
    aae_allowed_origins: str = "http://localhost:3000"
    aae_embedded_worker: bool = True
    aae_worker_concurrency: int = 2
    session_hours: int = 12

    storage_backend: str = "local"
    storage_root: Path = ROOT / "storage" / "projects"
    s3_bucket: str = ""
    s3_endpoint_url: str = ""
    max_upload_mb: int = 200
    model_timeout_s: int = 180
    model_memory_mb: int = 4096

    anthropic_api_key: str = ""
    openai_compat_base_url: str = ""
    openai_compat_api_key: str = ""
    ollama_base_url: str = ""
    embedding_model: str = ""

    backup_dir: str = ""
    backup_keep: int = 14
    pg_bin: str = ""

    agents_dir: Path = ROOT / "agents"
    skills_dir: Path = ROOT / "skills"
    workflows_dir: Path = ROOT / "orchestration" / "workflows"

    @property
    def production(self) -> bool:
        return self.aae_env == "production"

    @property
    def origins(self) -> list[str]:
        return [o.strip() for o in self.aae_allowed_origins.split(",") if o.strip()]

    @property
    def storage_path(self) -> Path:
        p = self.storage_root
        return p if p.is_absolute() else ROOT / p


@lru_cache
def get_settings() -> Settings:
    return Settings()
