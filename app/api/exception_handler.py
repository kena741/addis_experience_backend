import logging
from typing import cast

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.core.domain.commons.exceptions import BaseExceptionError

_log = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> FastAPI:
    app.add_exception_handler(BaseExceptionError, base_exception_handler)
    app.add_exception_handler(IntegrityError, integrity_error_handler)
    return app


def base_exception_handler(request: Request, exc: Exception) -> Response:
    exc = cast(BaseExceptionError, exc)
    if exc.status_code >= 500:
        _log.error("Unhandled domain error", exc_info=(type(exc), exc, exc.__traceback__))
    headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message}, headers=headers)


def integrity_error_handler(request: Request, exc: Exception) -> Response:
    _log.warning("Integrity error on %s: %s", request.url.path, exc)
    return JSONResponse(status_code=409, content={"detail": "This conflicts with existing data"})
