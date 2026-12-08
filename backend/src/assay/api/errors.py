from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from assay.services.roles import InvalidRoleState, RoleNotFound


async def role_not_found(request: Request, exc: RoleNotFound) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": "Role not found"})


async def invalid_role_state(request: Request, exc: InvalidRoleState) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)})


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RoleNotFound, role_not_found)
    app.add_exception_handler(InvalidRoleState, invalid_role_state)
