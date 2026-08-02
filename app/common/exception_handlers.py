from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.common.exceptions import (
    NotFoundError,
    ConflictError,
    PermissionDeniedError,
    ValidationError,
    AuthenticationError,
)

_STATUS_MAP = {
    NotFoundError: status.HTTP_404_NOT_FOUND,
    ConflictError: status.HTTP_409_CONFLICT,
    PermissionDeniedError: status.HTTP_403_FORBIDDEN,
    ValidationError: status.HTTP_400_BAD_REQUEST,
    AuthenticationError: status.HTTP_401_UNAUTHORIZED,
}


def register_exception_handlers(app: FastAPI) -> None:
    for exc_class, http_status in _STATUS_MAP.items():

        def make_handler(status_code: int):
            async def handler(request: Request, exc: Exception):
                return JSONResponse(status_code=status_code, content={"detail": str(exc)})

            return handler

        app.add_exception_handler(exc_class, make_handler(http_status))
