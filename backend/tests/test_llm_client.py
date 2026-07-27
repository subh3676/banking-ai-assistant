from app.llm.client import (
    is_llm_configured,
    normalize_model_name,
    resolve_api_key,
    resolve_base_url,
    resolve_provider,
)
from app.config import get_settings


def test_github_provider_defaults(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("LLM_PROVIDER", "github")
    monkeypatch.setenv("GITHUB_TOKEN", "github_pat_testtoken1234567890")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("OPENAI_BASE_URL", "")
    get_settings.cache_clear()

    from app.llm import client as llm_client

    llm_client.get_openai_client.cache_clear()
    # Re-import settings inside helpers by clearing cache
    assert resolve_provider() == "github"
    assert resolve_base_url() == "https://models.github.ai/inference"
    assert normalize_model_name("gpt-4o-mini", kind="chat") == "openai/gpt-4o-mini"
    assert (
        normalize_model_name("text-embedding-3-small", kind="embedding")
        == "openai/text-embedding-3-small"
    )
    assert is_llm_configured() is True
    assert resolve_api_key().startswith("github_pat_")
    get_settings.cache_clear()
    llm_client.get_openai_client.cache_clear()


def test_openai_provider_strips_prefix(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-proj-testkey123")
    monkeypatch.setenv("GITHUB_TOKEN", "")
    monkeypatch.setenv("OPENAI_BASE_URL", "")
    get_settings.cache_clear()

    from app.llm import client as llm_client

    llm_client.get_openai_client.cache_clear()
    assert resolve_provider() == "openai"
    assert resolve_base_url() is None
    assert normalize_model_name("openai/gpt-4o-mini", kind="chat") == "gpt-4o-mini"
    get_settings.cache_clear()
    llm_client.get_openai_client.cache_clear()
