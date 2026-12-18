
from backend.app.schemas.job import (
    JobErrorSchema,
)

from backend.app.services.inference_exceptions import (
    ExecutionLimitError,
    ExecutionTimeoutError,
    ExecutionCapacityError,
    ModelUnavailableError,
    ModelExecutionError,
    DataProviderError,
    PredictionOutputError,
)


def map_execution_error(
    error: Exception,
) -> JobErrorSchema:
    """
    Map internal exceptions to controlled job errors.

    Never expose raw exception messages, stack traces,
    checkpoint paths or provider internals.
    """

    if isinstance(
        error,
        ExecutionTimeoutError,
    ):
        return JobErrorSchema(
            code="EXECUTION_TIMEOUT",
            message="Execution deadline exceeded.",
        )

    if isinstance(
        error,
        ExecutionCapacityError,
    ):
        return JobErrorSchema(
            code="EXECUTION_CAPACITY_UNAVAILABLE",
            message="Execution capacity is unavailable.",
        )

    if isinstance(
        error,
        ExecutionLimitError,
    ):
        return JobErrorSchema(
            code="EXECUTION_LIMIT_EXCEEDED",
            message="Execution resource limit exceeded.",
        )

    if isinstance(
        error,
        ModelUnavailableError,
    ):
        return JobErrorSchema(
            code="MODEL_UNAVAILABLE",
            message="Model inference is unavailable.",
        )

    if isinstance(
        error,
        ModelExecutionError,
    ):
        return JobErrorSchema(
            code="MODEL_EXECUTION_FAILED",
            message="Model execution failed.",
        )

    if isinstance(
        error,
        DataProviderError,
    ):
        return JobErrorSchema(
            code="DATA_PROVIDER_FAILED",
            message="Data preparation failed.",
        )

    if isinstance(
        error,
        PredictionOutputError,
    ):
        return JobErrorSchema(
            code="INVALID_PREDICTION_OUTPUT",
            message="Prediction output validation failed.",
        )

    return JobErrorSchema(
        code="INTERNAL_SERVER_ERROR",
        message="An unexpected execution error occurred.",
    )
