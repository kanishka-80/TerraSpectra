
from dataclasses import dataclass

from backend.app.services.inference_exceptions import (
    InferenceError,
    ExecutionLimitError,
    ExecutionTimeoutError,
    ExecutionCapacityError,
)


@dataclass(frozen=True)
class HTTPFailure:
    """
    Sanitized HTTP representation of a controlled
    inference failure.
    """

    status_code: int
    code: str
    message: str


def translate_inference_error(
    error: InferenceError,
) -> HTTPFailure:
    """
    Translate controlled inference exceptions into
    stable HTTP failure responses.

    Never expose raw exception messages, checkpoint
    paths, provider internals or stack traces.

    Unexpected exceptions must remain outside this
    translation layer.
    """

    if not isinstance(error, InferenceError):
        raise TypeError(
            "A controlled inference exception is required."
        )

    # Specific subclasses must be checked before
    # their shared ExecutionLimitError parent.

    if isinstance(error, ExecutionTimeoutError):
        return HTTPFailure(
            status_code=504,
            code="EXECUTION_TIMEOUT",
            message="Execution deadline exceeded.",
        )

    if isinstance(error, ExecutionCapacityError):
        return HTTPFailure(
            status_code=503,
            code="EXECUTION_CAPACITY_UNAVAILABLE",
            message="Execution capacity is unavailable.",
        )

    if isinstance(error, ExecutionLimitError):
        return HTTPFailure(
            status_code=422,
            code="EXECUTION_LIMIT_EXCEEDED",
            message="Execution resource limit exceeded.",
        )

    # Preserve the existing public error contract
    # for other controlled inference failures.

    return HTTPFailure(
        status_code=503,
        code="HTTP_503",
        message="Inference service is temporarily unavailable.",
    )
