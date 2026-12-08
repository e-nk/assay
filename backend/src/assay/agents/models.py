from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from assay.core.config import get_settings


def get_agent_model() -> BaseChatModel:
    """Build the chat model the agents use, from settings."""
    settings = get_settings()
    if settings.anthropic_api_key is None:
        raise RuntimeError("ANTHROPIC_API_KEY is not set in backend/.env")
    return init_chat_model(
        settings.agent_model,
        model_provider=settings.agent_provider,
        api_key=settings.anthropic_api_key.get_secret_value(),
        max_tokens=4096,
    )
