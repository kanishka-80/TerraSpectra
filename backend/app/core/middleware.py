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
        known_paths = {
            "/",
            "/health",
            "/docs",
            "/docs/oauth2-redirect",
            "/redoc",
            "/openapi.json",
        }

        path = scope.get("path")

        if path in known_paths:
            return path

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


class RequestBodyLimitMiddleware:
    """Bound analysis request bodies before JSON parsing."""

    def __init__(self, app, max_body_bytes, paths):
        self.app = app
        self.max_body_bytes = max_body_bytes
        self.paths = frozenset(paths)

    async def reject(self, scope, receive, send):
        from starlette.requests import Request
        from starlette.exceptions import HTTPException
        from backend.app.core.exceptions import http_exception_handler

        response = await http_exception_handler(
            Request(scope),
            HTTPException(status_code=413),
        )

        await response(scope, receive, send)

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] != "http"
            or scope.get("method") != "POST"
            or scope.get("path", "").rstrip("/") not in self.paths
        ):
            await self.app(scope, receive, send)
            return

        from starlette.datastructures import Headers

        declared_length = Headers(scope=scope).get(
            "content-length"
        )

        if declared_length is not None:
            try:
                length = int(declared_length)
            except ValueError:
                length = None

            if length is not None and length > self.max_body_bytes:
                await self.reject(scope, receive, send)
                return

        body = bytearray()

        while True:
            message = await receive()

            if message["type"] == "http.disconnect":
                return

            chunk = message.get("body", b"")

            if len(chunk) > self.max_body_bytes - len(body):
                await self.reject(scope, receive, send)
                return

            body.extend(chunk)

            if not message.get("more_body", False):
                break

        replayed = False

        async def replay_receive():
            nonlocal replayed

            if not replayed:
                replayed = True

                return {
                    "type": "http.request",
                    "body": bytes(body),
                    "more_body": False,
                }

            return await receive()

        await self.app(scope, replay_receive, send)
