
from typing import Any

from backend.app.schemas.analysis import (
    AnalysisRequestSchema,
)

from backend.app.schemas.job import (
    JobErrorSchema,
)

from backend.app.services.bounded_execution import (
    BoundedExecutionService,
)

from backend.app.services.model_adapter import (
    ModelAdapter,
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


class BoundedPredictor:
    """
    Bridge the bounded execution workflow with
    the existing inference service interface.

    Reuse application-owned execution resources.

    Return validated prediction dictionaries for
    completed jobs and raise sanitized exceptions
    for failed jobs.

    No legacy executor or mock fallback is allowed.
    """

    def __init__(
        self,
        adapter: ModelAdapter,
        execution_service: BoundedExecutionService,
    ):
        if not isinstance(adapter, ModelAdapter):
            raise TypeError(
                "A valid model adapter is required."
            )

        if not isinstance(
            execution_service,
            BoundedExecutionService,
        ):
            raise TypeError(
                "A valid bounded execution service is required."
            )

        self._adapter = adapter

        self._execution_service = execution_service

    @staticmethod
    def _raise_job_error(
        error: JobErrorSchema | None,
    ) -> None:
        """
        Translate sanitized job failure codes into
        controlled backend exceptions.

        Never expose original provider or model
        exception messages.
        """

        if error is None:
            raise RuntimeError(
                "Execution failed without a valid error."
            )

        if error.code == "EXECUTION_LIMIT_EXCEEDED":
            raise ExecutionLimitError(
                "Execution resource limit exceeded."
            )

        if error.code == "EXECUTION_TIMEOUT":
            raise ExecutionTimeoutError(
                "Execution deadline exceeded."
            )

        if error.code == "EXECUTION_CAPACITY_UNAVAILABLE":
            raise ExecutionCapacityError(
                "Execution capacity is unavailable."
            )

        if error.code == "MODEL_UNAVAILABLE":
            raise ModelUnavailableError(
                "Model inference is unavailable."
            )

        if error.code == "MODEL_EXECUTION_FAILED":
            raise ModelExecutionError(
                "Model execution failed."
            )

        if error.code == "DATA_PROVIDER_FAILED":
            raise DataProviderError(
                "Data preparation failed."
            )

        if error.code == "INVALID_PREDICTION_OUTPUT":
            raise PredictionOutputError(
                "Prediction output validation failed."
            )

        # Unexpected failures must remain internal
        # server errors rather than controlled 503 errors.

        raise RuntimeError(
            "An unexpected execution error occurred."
        )

    def __call__(
        self,
        request: AnalysisRequestSchema,
    ) -> dict[str, Any]:
        """
        Execute a bounded model prediction using
        shared application execution resources.
        """

        if not isinstance(
            request,
            AnalysisRequestSchema,
        ):
            raise TypeError(
                "A validated analysis request is required."
            )

        if not self._adapter.can_predict_bounded():
            raise ModelUnavailableError(
                "Bounded model inference is unavailable."
            )

        outcome = self._execution_service.execute(
            request=request,
            executor=self._adapter.predict_bounded,
        )

        if outcome.job.status == "failed":
            self._raise_job_error(
                outcome.job.error
            )

        if outcome.job.status != "completed":
            raise RuntimeError(
                "Unexpected execution job status."
            )

        if not isinstance(
            outcome.result,
            dict,
        ):
            raise PredictionOutputError(
                "Completed execution has no valid prediction result."
            )

        if outcome.result.get("job_id") != str(
            outcome.job.job_id
        ):
            raise PredictionOutputError(
                "Prediction job identifier mismatch."
            )

        return outcome.result
