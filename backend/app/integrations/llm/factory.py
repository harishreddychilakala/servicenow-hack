from app.core.config import get_settings
from app.integrations.llm.base import BaseLLMProvider
from app.integrations.llm.http_provider import HTTPExternalLLMProvider
from app.integrations.llm.mock_provider import MockLLMProvider


def get_llm_provider() -> BaseLLMProvider:
    """Resolve the configured LLM provider implementation."""
    settings = get_settings()
    provider_key = settings.LLM_PROVIDER.strip().lower()
    if provider_key == "http":
        return HTTPExternalLLMProvider()
    return MockLLMProvider()
