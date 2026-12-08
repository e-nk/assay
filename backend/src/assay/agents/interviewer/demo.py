"""Be interviewed in the terminal.

Run from backend/:  uv run python -m assay.agents.interviewer.demo
"""

import asyncio
import uuid

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from assay.agents.interviewer.graph import build_interview_graph
from assay.agents.interviewer.tools import pick_question
from assay.agents.screener.demo import RUBRIC
from assay.db.session import engine

# What the screener found: strong on APIs and databases, nothing on production.
SCREENING_SCORES = {"python_apis": 4, "databases": 4, "production": 2}


async def main() -> None:
    graph = build_interview_graph(pick_question, checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    result = await graph.ainvoke({"rubric": RUBRIC, "screening_scores": SCREENING_SCORES}, config)
    print(f"Plan: {result['plan']}")

    while "__interrupt__" in result:
        payload = result["__interrupt__"][0].value
        print(f"\n--- Question {payload['number']} of up to {payload['planned']} ---")
        print(payload["question"])
        answer = await asyncio.to_thread(input, "\nYour answer: ")
        result = await graph.ainvoke(Command(resume=answer), config)

        last = result["turns"][-1]  # demo only: a real candidate never sees this
        print(f"  [reviewer view] score {last['score']}, difficulty {last['difficulty']}")
        print(f"  signals: {last['signals_hit']}  red flags: {last['red_flags_hit']}")
        print(f"  note: {last['note'] or last.get('assessment_error')}")

    print(f"\nSummary: {result['summary']}")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
