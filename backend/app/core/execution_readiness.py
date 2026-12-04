
from starlette.datastructures import State

from backend.app.schemas.execution import (
    ExecutionLimitsSchema,
)

from backend.app.services.bounded_execution import (
    BoundedExecutionService,
)

from backend.app.services.model_adapter import (
    ModelAdapter,
)


def execution_limits_configured(
    runtime: State,
) -> bool:
    """
    Report whether validated execution limits are
    available in application runtime state.
    """

    return (
        getattr(
            runtime,
            "startup_completed",
            False,
        ) is True
        and isinstance(
            getattr(
                runtime,
                "execution_limits",
                None,
            ),
            ExecutionLimitsSchema,
        )
    )


def bounded_execution_available(
    runtime: State,
) -> bool:
    """
    Report whether application-owned bounded
    execution resources are initialized.

    This does not establish model readiness,
    free execution capacity or provider readiness.
    """

    return (
        execution_limits_configured(runtime)
        and isinstance(
            getattr(
                runtime,
                "bounded_execution_service",
                None,
            ),
            BoundedExecutionService,
        )
    )


def bounded_model_execution_available(
    runtime: State,
) -> bool:
    """
    Evaluate the shared readiness gate for bounded
    model prediction.

    Require completed startup, model inference mode,
    explicit authorization, initialized execution
    resources and a context-aware model executor.

    This gate does not independently establish
    checkpoint training provenance, provider
    correctness or production readiness.
    """

    if getattr(
        runtime,
        "startup_completed",
        False,
    ) is not True:
        return False

    if getattr(
        runtime,
        "inference_mode",
        None,
    ) != "model":
        return False

    if getattr(
        runtime,
        "real_inference_available",
        False,
    ) is not True:
        return False

    if not bounded_execution_available(
        runtime
    ):
        return False

    adapter = getattr(
        runtime,
        "model_adapter",
        None,
    )

    if not isinstance(
        adapter,
        ModelAdapter,
    ):
        return False

    return adapter.can_predict_bounded() is True
