"""Shared OpenAI-compatible client factory (OpenAI.com or GitHub Models)."""

from __future__ import annotations

import logging
import os
from functools import lru_cache

from openai import OpenAI

from app.config import get_settings

logger = logging.getLogger("banking_ai")

GITHUB_MODELS_BASE_URL = "https://models.github.ai/inference"


def _looks_like_github_token(key: str) -> bool:
    return key.startswith(
        ("github_pat_", "ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_")
    )


def resolve_provider() -> str:
    """Return 'github' or 'openai' based on settings / token shape."""
    settings = get_settings()
    provider = (settings.llm_provider or "auto").strip().lower()
    if provider in {"github", "openai"}:
        return provider

    # auto-detect
    token = (settings.github_token or settings.openai_api_key or "").strip()
    if settings.openai_base_url and "models.github.ai" in settings.openai_base_url:
        return "github"
    if settings.openai_base_url and "models.inference.ai.azure.com" in settings.openai_base_url:
        return "github"
    if _looks_like_github_token(token):
        return "github"
    if token.startswith("sk-") and not token.startswith("sk-your-"):
        return "openai"
    return "github" if settings.github_token else "openai"


def resolve_api_key() -> str:
    settings = get_settings()
    provider = resolve_provider()
    if provider == "github":
        key = (settings.github_token or settings.openai_api_key or "").strip()
    else:
        key = (settings.openai_api_key or settings.github_token or "").strip()
    return key


def resolve_base_url() -> str | None:
    settings = get_settings()
    if settings.openai_base_url:
        return settings.openai_base_url.rstrip("/")
    if resolve_provider() == "github":
        return GITHUB_MODELS_BASE_URL
    return None  # OpenAI SDK default


def normalize_model_name(model: str, *, kind: str = "chat") -> str:
    """Ensure GitHub Models get publisher/model IDs."""
    model = (model or "").strip()
    if not model:
        model = "gpt-4o-mini" if kind == "chat" else "text-embedding-3-small"
    if resolve_provider() != "github":
        # Strip publisher prefix if calling OpenAI.com
        if "/" in model:
            return model.split("/", 1)[1]
        return model
    if "/" in model:
        return model
    return f"openai/{model}"


def is_llm_configured() -> bool:
    key = resolve_api_key()
    if not key:
        return False
    lowered = key.lower()
    if any(
        marker in lowered
        for marker in ("sk-your-", "sk-placeholder", "github_pat_your_", "your_fine_grained")
    ):
        return False
    if key.endswith("_here"):
        return False
    if key.startswith(("github_pat_", "ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_")):
        return True
    if key.startswith("sk-"):
        return True
    return len(key) > 20


@lru_cache
def get_openai_client() -> OpenAI:
    settings = get_settings()
    if settings.langsmith_tracing and settings.langsmith_api_key:
        os.environ["LANGSMITH_TRACING"] = "true"
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key
        os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project

    api_key = resolve_api_key() or "sk-placeholder"
    base_url = resolve_base_url()
    provider = resolve_provider()
    logger.info(
        "LLM client provider=%s base_url=%s configured=%s",
        provider,
        base_url or "https://api.openai.com/v1",
        is_llm_configured(),
    )
    kwargs: dict = {"api_key": api_key}
    if base_url:
        kwargs["base_url"] = base_url
    return OpenAI(**kwargs)


def reset_openai_client() -> None:
    get_openai_client.cache_clear()
