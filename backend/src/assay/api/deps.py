from typing import Annotated

from fastapi import Depends, Request
from langgraph.graph.state import CompiledStateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from assay.db.session import get_session


def get_rubric_graph(request: Request) -> CompiledStateGraph:
    graph = getattr(request.app.state, "rubric_graph", None)
    if graph is None:
        raise RuntimeError(
            "Rubric graph is not initialised. The app's lifespan did not run, "
            "or tests forgot to override get_rubric_graph."
        )
    return graph


SessionDep = Annotated[AsyncSession, Depends(get_session)]
RubricGraphDep = Annotated[CompiledStateGraph, Depends(get_rubric_graph)]


def get_screening_graph(request: Request) -> CompiledStateGraph:
    graph = getattr(request.app.state, "screening_graph", None)
    if graph is None:
        raise RuntimeError(
            "Screening graph is not initialised. The app's lifespan did not run, "
            "or tests forgot to override get_screening_graph."
        )
    return graph


ScreeningGraphDep = Annotated[CompiledStateGraph, Depends(get_screening_graph)]
