import json
from typing import Any

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.runnables import Runnable
from pydantic import BaseModel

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


def get_structured_model(schema: type[BaseModel]) -> Runnable:
    """The agent model, returning `schema` plus the raw reply, using the configured method."""
    return get_agent_model().with_structured_output(
        schema, include_raw=True, method=get_settings().structured_output_method
    )


def raw_output_args(raw: AIMessage) -> dict[str, Any] | None:
    """What the model actually sent, whichever structured-output method was used."""
    if raw.tool_calls:
        return raw.tool_calls[0]["args"]
    if isinstance(raw.content, str):
        text = raw.content
    else:
        text = "".join(b.get("text", "") for b in raw.content if isinstance(b, dict))
    try:
        return json.loads(text)
    except ValueError:
        return None
