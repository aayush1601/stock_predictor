"""Domain exception hierarchy + FastAPI exception handlers.

Business code raises these; the API layer maps them to clean HTTP responses so we
never leak stack traces to clients.
"""
from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse


class EquityResearchError(Exception):
    """Base class for all domain errors."""

    status_code: int = 500
    code: str = "internal_error"

    def __init__(self, message: str, *, detail: object | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.detail = detail


class TickerNotFoundError(EquityResearchError):
    status_code = 404
    code = "ticker_not_found"


class InvalidHorizonError(EquityResearchError):
    status_code = 422
    code = "invalid_horizon"


class DataUnavailableError(EquityResearchError):
    """A data provider failed or returned nothing usable."""

    status_code = 502
    code = "data_unavailable"


class AgentExecutionError(EquityResearchError):
    """A specialist agent raised while producing its result."""

    status_code = 500
    code = "agent_failed"


class RateLimitExceededError(EquityResearchError):
    status_code = 429
    code = "rate_limited"


async def equity_research_exception_handler(
    _request: Request, exc: EquityResearchError
) -> JSONResponse:
    """Render a domain error as a structured JSON envelope."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {"code": exc.code, "message": exc.message, "detail": exc.detail}
        },
    )
