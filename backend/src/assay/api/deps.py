from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from langgraph.graph.state import CompiledStateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from assay.db.models import Interview
from assay.db.session import SessionLocal, get_session
from assay.services import interviews as interviews_service
from assay.services.exceptions import InvalidInvite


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


def get_interview_graph(request: Request) -> CompiledStateGraph:
    graph = getattr(request.app.state, "interview_graph", None)
    if graph is None:
        raise RuntimeError(
            "Interview graph is not initialised. The app's lifespan did not run, "
            "or tests forgot to override get_interview_graph."
        )
    return graph


bearer = HTTPBearer(auto_error=False)


async def get_invited_interview(
    session: SessionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Interview:
    if credentials is None:
        raise InvalidInvite("Missing invite token.")
    return await interviews_service.interview_for_token(session, credentials.credentials)


InterviewGraphDep = Annotated[CompiledStateGraph, Depends(get_interview_graph)]
InvitedInterviewDep = Annotated[Interview, Depends(get_invited_interview)]

SessionFactory = Callable[[], AbstractAsyncContextManager[AsyncSession]]


def get_session_factory() -> SessionFactory:
    return SessionLocal


SessionFactoryDep = Annotated[SessionFactory, Depends(get_session_factory)]
