from collections.abc import Callable
from typing import Any

from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from assay.agents.models import get_structured_model, raw_output_args

MessageBuilder = Callable[[dict[str, Any] | None, str | None], list[BaseMessage]]
Validator = Callable[[Any], list[str]]


async def generate_validated(
    schema: type[BaseModel],
    build_messages: MessageBuilder,
    validate: Validator | None = None,
    max_attempts: int = 3,
) -> tuple[BaseModel | None, str | None]:
    """Ask for `schema`; if parsing or `validate` fails, send the problems back and retry.

    Returns (result, None) on success, or (None, last_error) after max_attempts.
    """
    model = get_structured_model(schema).with_retry(stop_after_attempt=3)
    last_output: dict[str, Any] | None = None
    last_error: str | None = None

    for _ in range(max_attempts):
        result = await model.ainvoke(build_messages(last_output, last_error))
        last_output = raw_output_args(result["raw"])
        if result["parsing_error"] is not None:
            last_error = str(result["parsing_error"])
            continue
        problems = validate(result["parsed"]) if validate else []
        if problems:
            last_error = "\n".join(problems)
            continue
        return result["parsed"], None

    return None, last_error
