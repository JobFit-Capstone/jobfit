"""Correlated timings for recommendations, without logging request contents."""

import logging
from contextlib import contextmanager
from contextvars import ContextVar
from time import perf_counter
from uuid import uuid4

from starlette.types import ASGIApp, Receive, Scope, Send

log = logging.getLogger("uvicorn.error.recommendation_timing")
request_id: ContextVar[str | None] = ContextVar(
    "recommendation_request_id", default=None
)


@contextmanager
def timed_stage(stage: str):
    correlation_id = request_id.get()
    if correlation_id is None:
        yield
        return
    started = perf_counter()
    outcome = "error"
    try:
        yield
        outcome = "ok"
    finally:
        log.info(
            "recommendation_timing request_id=%s stage=%s duration_ms=%.2f outcome=%s",
            correlation_id,
            stage,
            (perf_counter() - started) * 1000,
            outcome,
        )


class RecommendationTimingMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        parts = scope.get("path", "").strip("/").split("/")
        if not (
            scope["type"] == "http"
            and scope["method"] in {"GET", "POST"}
            and len(parts) == 4
            and parts[:2] == ["api", "resumes"]
            and parts[3] == "recommendations"
        ):
            return await self.app(scope, receive, send)

        correlation_id = uuid4().hex
        token = request_id.set(correlation_id)
        started = perf_counter()
        status = 500

        async def timed_send(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                message = dict(message)
                message["headers"] = [
                    *message.get("headers", []),
                    (b"x-request-id", correlation_id.encode("ascii")),
                ]
            await send(message)

        try:
            await self.app(scope, receive, timed_send)
        finally:
            log.info(
                "recommendation_timing request_id=%s stage=request_total duration_ms=%.2f method=%s status=%s",
                correlation_id,
                (perf_counter() - started) * 1000,
                scope["method"],
                status,
            )
            request_id.reset(token)
