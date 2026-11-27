from contextvars import ContextVar, Token
from uuid import uuid4


_request_id: ContextVar[str | None] = ContextVar(
    "request_id",
    default=None,
)


def generate_request_id() -> str:
    """Generate a unique identifier for an API request."""
    return str(uuid4())


def get_request_id() -> str | None:
    """Return the request ID associated with the current context."""
    return _request_id.get()


def set_request_id(request_id: str) -> Token:
    """Associate a request ID with the current execution context."""
    return _request_id.set(request_id)


def reset_request_id(token: Token) -> None:
    """Restore the previous request context."""
    _request_id.reset(token)