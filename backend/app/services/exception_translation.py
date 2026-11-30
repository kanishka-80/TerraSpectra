
from typing import Any, Callable

from backend.app.core.execution_context import (
    ExecutionContext,
)

from backend.app.schemas.analysis import (
    AnalysisRequestSchema,
)

from backend.app.services.inference_exceptions import (
    InferenceError,
    ModelExecutionError,
)


def execute_model_prediction(
    executor: Callable[
        [Any, AnalysisRequestSchema],
        dict[str, Any],
    ],
    model: Any,
    request: AnalysisRequestSchema,
    *,
    expected_errors: tuple[type[Exception], ...] = (),
) -> dict[str, Any]:
    """
    Execute the existing model predictor and translate
    explicitly registered ML exceptions.

    No automatic mock fallback is performed.
    """

    try:
        return executor(
            model,
            request,
        )

    except InferenceError:
        raise

    except expected_errors as exc:
        raise ModelExecutionError(
            "Model prediction execution failed."
        ) from exc


def execute_bounded_model_prediction(
    executor: Callable[
        [Any, AnalysisRequestSchema, ExecutionContext],
        dict[str, Any],
    ],
    model: Any,
    request: AnalysisRequestSchema,
    context: ExecutionContext,
    *,
    expected_errors: tuple[type[Exception], ...] = (),
) -> dict[str, Any]:
    """
    Execute a context-aware model predictor.

    Preserve controlled inference exceptions and
    translate explicitly registered ML exceptions.

    Unexpected exceptions remain unexpected failures.
    """

    context.check_active()

    try:
        result = executor(
            model,
            request,
            context,
        )

    except InferenceError:
        raise

    except expected_errors as exc:
        raise ModelExecutionError(
            "Bounded model prediction execution failed."
        ) from exc

    context.check_active()

    return result
