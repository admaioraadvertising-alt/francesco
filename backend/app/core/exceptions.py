"""Domain exceptions + FastAPI exception handlers.

Keeping these separate from raw HTTPException means services (which don't
import FastAPI) can raise meaningful errors that the API layer translates
into proper HTTP responses.
"""
from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.logging_config import get_logger

logger = get_logger(__name__)


class AMAError(Exception):
    """Base class for all domain errors."""

    status_code: int = status.HTTP_400_BAD_REQUEST

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class NotFoundError(AMAError):
    status_code = status.HTTP_404_NOT_FOUND


class ValidationFailedError(AMAError):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY


class UnauthorizedError(AMAError):
    status_code = status.HTTP_401_UNAUTHORIZED


class ForbiddenError(AMAError):
    status_code = status.HTTP_403_FORBIDDEN


class FileValidationError(AMAError):
    status_code = status.HTTP_400_BAD_REQUEST


class ExternalAPIError(AMAError):
    """OpenAI / search-provider failures."""

    status_code = status.HTTP_502_BAD_GATEWAY


class ConfigurationError(AMAError):
    """Missing required credentials/config (e.g. no OPENAI_API_KEY)."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AMAError)
    async def handle_ama_error(request: Request, exc: AMAError) -> JSONResponse:
        logger.warning("request_error", path=str(request.url), error=exc.message, type=type(exc).__name__)
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.error("unhandled_error", path=str(request.url), error=str(exc), exc_info=True)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})
