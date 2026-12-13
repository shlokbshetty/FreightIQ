"""Domain exceptions and consistent HTTP error responses."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.logging_config import request_id_var
from data.adapters.base import format_safe_error

log = logging.getLogger("freightiq.errors")


class AppError(Exception):
    """Base application error carrying HTTP status and stable machine code."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        *,
        details: Any | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details


class ValidationDomainError(AppError):
    """Invalid input or domain constraint violation (HTTP 400)."""

    def __init__(self, message: str, *, details: Any | None = None) -> None:
        super().__init__(400, "BAD_REQUEST", message, details=details)


class NotFoundError(AppError):
    """Requested resource or metric was not found (HTTP 404)."""

    def __init__(self, message: str, *, details: Any | None = None) -> None:
        super().__init__(404, "NOT_FOUND", message, details=details)


class ServiceUnavailableError(AppError):
    """Required cached observations or model state unavailable (HTTP 503)."""

    def __init__(self, message: str, *, details: Any | None = None) -> None:
        super().__init__(503, "SERVICE_UNAVAILABLE", message, details=details)


def error_payload(
    code: str,
    message: str,
    *,
    details: Any | None = None,
    request_id: str | None = None,
) -> dict[str, Any]:
    """Build a uniform error body preserving top-level ``detail`` for compatibility."""
    error_obj: dict[str, Any] = {
        "code": code,
        "message": message,
        "request_id": request_id if request_id is not None else request_id_var.get(),
    }
    if details is not None:
        error_obj["details"] = details
    return {"detail": message, "error": error_obj}


def _resolve_request_id(request: Request) -> str | None:
    return (
        request_id_var.get()
        or getattr(request.state, "request_id", None)
        or request.headers.get("X-Request-ID")
    )


def _http_code(status_code: int) -> str:
    return {
        400: "BAD_REQUEST",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
        422: "VALIDATION_ERROR",
        503: "SERVICE_UNAVAILABLE",
    }.get(status_code, f"HTTP_{status_code}")


def register_exception_handlers(app: FastAPI) -> None:
    """Attach uniform JSON error handlers to the FastAPI application."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload(
                exc.code,
                exc.message,
                details=exc.details,
                request_id=_resolve_request_id(request),
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        message = exc.detail if isinstance(exc.detail, str) and exc.detail else "Request failed"
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload(
                _http_code(exc.status_code),
                message,
                request_id=_resolve_request_id(request),
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        details = [
            {
                "loc": [str(part) for part in err.get("loc", ())],
                "msg": str(err.get("msg", "Invalid value")),
                "type": str(err.get("type", "value_error")),
            }
            for err in exc.errors()
        ]
        summary = details[0]["msg"] if details else "Request validation failed"
        return JSONResponse(
            status_code=422,
            content=error_payload(
                "VALIDATION_ERROR",
                summary,
                details=details,
                request_id=_resolve_request_id(request),
            ),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        req_id = _resolve_request_id(request)
        log.error(
            "unhandled request error on %s %s: %s",
            request.method,
            request.url.path,
            format_safe_error(exc),
            extra={"method": request.method, "path": request.url.path, "error_code": "INTERNAL_ERROR"},
        )
        headers = {"X-Request-ID": req_id} if req_id else None
        return JSONResponse(
            status_code=500,
            content=error_payload(
                "INTERNAL_ERROR",
                "An internal server error occurred.",
                request_id=req_id,
            ),
            headers=headers,
        )
