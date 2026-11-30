
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from backend.app.core.execution_capacity import (
    ExecutionCapacityController,
)

from backend.app.core.execution_context import (
    ExecutionContext,
)

from backend.app.core.limits import (
    validate_requested_tiles,
)

from backend.app.schemas.analysis import (
    AnalysisRequestSchema,
)

from backend.app.schemas.execution import (
    ExecutionLimitsSchema,
    ExecutionWorkloadSchema,
)

from backend.app.schemas.job import (
    JobStatusSchema,
)

from backend.app.services.execution_error_mapper import (
    map_execution_error,
)

from backend.app.services.inference_exceptions import (
    PredictionOutputError,
)

from backend.app.services.job_lifecycle import (
    create_job,
    complete_job,
    fail_job,
)

from backend.app.services.output_validator import (
    validate_prediction_output,
)


ExecutionCallback = Callable[
    [AnalysisRequestSchema, ExecutionContext],
    dict[str, Any],
]


@dataclass(frozen=True)
class BoundedExecutionResult:
    """
    Internal synchronous execution outcome.

    This is not a public API response schema.
    """

    job: JobStatusSchema
    workload: ExecutionWorkloadSchema
    batch_count: int
    submitted_patch_count: int
    result: dict[str, Any] | None = None


class BoundedExecutionService:
    """
    Coordinate bounded synchronous execution.

    One service instance should be shared by requests
    within the application process.

    The execution callback must cooperate with resource
    reservations and deadline checks.
    """

    def __init__(
        self,
        limits: ExecutionLimitsSchema,
    ):
        if not isinstance(
            limits,
            ExecutionLimitsSchema,
        ):
            raise TypeError(
                "Execution limits must be validated."
            )

        self._limits = limits

        self._capacity = ExecutionCapacityController(
            limits
        )

    def execute(
        self,
        request: AnalysisRequestSchema,
        executor: ExecutionCallback,
    ) -> BoundedExecutionResult:

        if not isinstance(
            request,
            AnalysisRequestSchema,
        ):
            raise TypeError(
                "A validated analysis request is required."
            )

        if not callable(executor):
            raise TypeError(
                "Execution callback must be callable."
            )

        validate_requested_tiles(
            request.max_tiles,
            self._limits,
        )

        with self._capacity.acquire():

            job = create_job(
                start_immediately=True
            )

            context = ExecutionContext(
                job_id=job.job_id,
                requested_tiles=request.max_tiles,
                limits=self._limits,
            )

            try:
                context.check_active()

                result = executor(
                    request,
                    context,
                )

                context.check_active()

                if not isinstance(result, dict):
                    raise PredictionOutputError(
                        "Execution result must be a dictionary."
                    )

                if result.get("job_id") != str(job.job_id):
                    raise PredictionOutputError(
                        "Execution job identifier mismatch."
                    )

                try:
                    validate_prediction_output(
                        result,
                        mode="model",
                    )
                except (
                    ValueError,
                    TypeError,
                    OverflowError,
                    RecursionError,
                ) as error:
                    raise PredictionOutputError(
                        "Prediction output validation failed."
                    ) from error

                context.validate_completion()

                if result.get(
                    "prediction_type"
                ) == "MODEL_INFERENCE":

                    predictions = result.get(
                        "predictions",
                        [],
                    )

                    if (
                        len(predictions)
                        != context.submitted_patch_count
                    ):
                        raise PredictionOutputError(
                            "Prediction count does not match "
                            "submitted patch count."
                        )

                context.check_active()

                job = complete_job(job)

                return BoundedExecutionResult(
                    job=job,
                    workload=context.workload,
                    batch_count=context.batch_count,
                    submitted_patch_count=(
                        context.submitted_patch_count
                    ),
                    result=result,
                )

            except Exception as error:

                job = fail_job(
                    job,
                    map_execution_error(error),
                )

                return BoundedExecutionResult(
                    job=job,
                    workload=context.workload,
                    batch_count=context.batch_count,
                    submitted_patch_count=(
                        context.submitted_patch_count
                    ),
                    result=None,
                )

            finally:
                context.close()
