from time import perf_counter

from starlette.datastructures import MutableHeaders
from starlette.types import (
    ASGIApp,
    Receive,
    Scope,
    Send,
    Message,
)

from backend.app.core.config import settings
from backend.app.core.logging_config import get_logger
from backend.app.core.request_id import (
    generate_request_id,
    set_request_id,
    reset_request_id,
)


logger = get_logger("middleware")


def get_route_path(scope: Scope) -> str:
    """Return a known route template instead of arbitrary URL input."""

    route = scope.get("route")
    route_path = getattr(route, "path", None)

    if not route_path:
        return "unmatched"

    api_routes = {
        "/predictions",
        "/status",
        "/analyze",
        "/system/status",
        "/jobs/{job_id}",
    }

    if route_path in api_routes:
        return (
            settings.API_PREFIX.rstrip("/")
            + route_path
        )

    return route_path


class RequestLoggingMiddleware:
    """
    Track HTTP requests using structured logs and
    server-generated correlation identifiers.
    """

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = generate_request_id()
        token = set_request_id(request_id)

        scope.setdefault("state", {})
        scope["state"]["request_id"] = request_id

        start_time = perf_counter()
        method = scope.get("method", "UNKNOWN")
        status_code = None

        async def send_with_request_id(
            message: Message,
        ) -> None:

            nonlocal status_code

            if message["type"] == "http.response.start":
                status_code = message["status"]

                headers = MutableHeaders(scope=message)
                headers["X-Request-ID"] = request_id

            await send(message)

        try:
            logger.info(
                "HTTP request started",
                extra={
                    "event": "request_started",
                    "method": method,
                },
            )

            await self.app(
                scope,
                receive,
                send_with_request_id,
            )

        except Exception as exc:

            logger.error(
                "HTTP request failed",
                extra={
                    "event": "request_failed",
                    "method": method,
                    "path": get_route_path(scope),
                    "status_code": (
                        status_code
                        if status_code is not None
                        else 500
                    ),
                    "error_type": type(exc).__name__,
                    "duration_ms": round(
                        (perf_counter() - start_time) * 1000,
                        2,
                    ),
                },
            )

            raise

        else:
            logger.info(
                "HTTP request completed",
                extra={
                    "event": "request_completed",
                    "method": method,
                    "path": get_route_path(scope),
                    "status_code": status_code,
                    "duration_ms": round(
                        (perf_counter() - start_time) * 1000,
                        2,
                    ),
                },
            )

        finally:
            reset_request_id(token)
