"""Run the rubric graph in the terminal, with you as the reviewer.

Run from backend/:  uv run python -m assay.agents.rubric.demo
"""

import asyncio
import uuid
from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from assay.agents.rubric.graph import build_rubric_graph

ROLE_SPEC = """
Senior Backend Engineer, fintech payments team.
You'll own Python services that move money: FastAPI APIs, Postgres, event-driven
workers. You've run services in production, handled incidents, and care about
correctness. Nice to have: experience with payment providers or ledgers.
"""


def print_rubric(rubric: dict[str, Any]) -> None:
    print(f"\n{rubric['role_title']} ({rubric['seniority']})")
    print(rubric["summary"])
    for c in rubric["criteria"]:
        print(f"\n  {c['weight']:.2f}  {c['name']}  [{c['id']}]")
        print(f"        {c['description']}")
        for line in c["strong_evidence"]:
            print(f"        + {line}")
        for line in c["weak_signals"]:
            print(f"        - {line}")


async def main() -> None:
    graph = build_rubric_graph(checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    result = await graph.ainvoke({"role_spec": ROLE_SPEC}, config)

    while "__interrupt__" in result:
        print_rubric(result["__interrupt__"][0].value["rubric"])
        answer = (
            await asyncio.to_thread(input, "\nApprove? Type 'y', or type feedback to revise: ")
        ).strip()
        if answer.lower() in {"y", "yes"}:
            decision = {"action": "approve"}
        else:
            decision = {"action": "revise", "feedback": answer}
        result = await graph.ainvoke(Command(resume=decision), config)

    print(f"\nStatus: {result.get('status')}")
    if result.get("status") == "failed":
        print(f"Last error: {result.get('last_error')}")


if __name__ == "__main__":
    asyncio.run(main())
