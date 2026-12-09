from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from langgraph.graph.state import CompiledStateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from assay.core.config import get_settings
from assay.db.models import Interview
from assay.db.session import SessionLocal, get_session
from assay.services import interviews as interviews_service
from assay.services.exceptions import Forbidden, InvalidInvite, Unauthorized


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

TOKEN_ISSUER = "assay-web"
TOKEN_AUDIENCE = "assay-api"


@dataclass(frozen=True)
class Reviewer:
    email: str


async def get_reviewer(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Reviewer:
    settings = get_settings()
    if credentials is None:
        raise Unauthorized("Sign in required.")
    if settings.reviewer_token_secret is None:
        raise Unauthorized("Reviewer sign-in is not configured on this server.")
    try:
        claims = jwt.decode(
            credentials.credentials,
            settings.reviewer_token_secret.get_secret_value(),
            algorithms=["HS256"],
            audience=TOKEN_AUDIENCE,
            issuer=TOKEN_ISSUER,
            options={"require": ["exp", "iat", "email"]},
        )
    except jwt.PyJWTError:
        raise Unauthorized("Invalid or expired reviewer token.") from None

    email = str(claims["email"]).lower()
    if email not in {e.lower() for e in settings.reviewer_emails}:
        raise Forbidden("This account is not a reviewer.")
    return Reviewer(email=email)


ReviewerDep = Annotated[Reviewer, Depends(get_reviewer)]
