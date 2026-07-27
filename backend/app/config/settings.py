"""Application configuration via environment secrets."""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Banking AI Assistant Platform"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    database_url: str = "sqlite:///./banking_ai.db"

    # LLM provider: auto | openai | github
    llm_provider: str = "auto"
    openai_api_key: str = ""
    github_token: str = ""
    # Leave empty for OpenAI.com; GitHub Models default is applied when provider=github
    openai_base_url: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"

    langsmith_tracing: bool = True
    langsmith_api_key: str = ""
    langsmith_project: str = "banking-ai-assistant"

    rag_top_k: int = 5
    rag_similarity_threshold: float = 0.75
    chunk_size: int = 1000
    chunk_overlap: int = 200

    cors_origins: str = "http://localhost:4200"

    redis_url: str = ""
    redis_enabled: bool = False

    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60

    chroma_persist_dir: str = "./chroma_db"
    upload_dir: str = "./uploads"

    embedding_cost_per_1k: float = 0.00002
    input_token_cost_per_1k: float = 0.00015
    output_token_cost_per_1k: float = 0.0006

    admin_email: str = "admin@bank.ai"
    admin_password: str = "Admin@12345"
    admin_full_name: str = "System Administrator"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
