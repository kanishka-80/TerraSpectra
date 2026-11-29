from typing import Any, Callable

from backend.app.schemas.analysis import AnalysisRequestSchema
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
    Execute a model predictor and translate explicitly
    registered ML exceptions into backend exceptions.

    Unexpected exceptions are not silently converted
    into service availability errors.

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