import json
from collections.abc import AsyncIterator
from typing import Any


async def sse(events: AsyncIterator[dict[str, Any]]) -> AsyncIterator[str]:
    """Turn {"event", "data"} dicts into the Server-Sent Events wire format."""
    async for event in events:
        yield f"event: {event['event']}\ndata: {json.dumps(event['data'])}\n\n"
