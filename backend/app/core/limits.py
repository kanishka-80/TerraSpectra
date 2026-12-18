
from math import isfinite
from time import monotonic

from backend.app.schemas.execution import (
    ExecutionBatchSchema,
    ExecutionLimitsSchema,
    ExecutionWorkloadSchema,
)

from backend.app.services.inference_exceptions import (
    BatchLimitExceededError,
    ExecutionTimeoutError,
    PatchLimitExceededError,
    TileLimitExceededError,
)


def validate_requested_tiles(
    requested_tiles: int,
    limits: ExecutionLimitsSchema,
) -> int:
    """
    Validate the requested tile count against trusted limits.
    """

    if type(requested_tiles) is not int:
        raise TypeError(
            "Requested tile count must be an integer."
        )

    if requested_tiles < 1:
        raise ValueError(
            "Requested tile count must be positive."
        )

    if requested_tiles > limits.max_tiles:
        raise TileLimitExceededError(
            "Requested tile limit exceeded."
        )

    return requested_tiles


def validate_workload(
    workload: ExecutionWorkloadSchema,
    requested_tiles: int,
    limits: ExecutionLimitsSchema,
) -> None:
    """
    Validate observed workload counts.

    Counts must come from a trusted provider or execution
    workflow rather than untrusted client claims.
    """

    effective_tile_limit = validate_requested_tiles(
        requested_tiles,
        limits,
    )

    if workload.tile_count > effective_tile_limit:
        raise TileLimitExceededError(
            "Actual tile limit exceeded."
        )

    if workload.patch_count > limits.max_total_patches:
        raise PatchLimitExceededError(
            "Total patch limit exceeded."
        )


def validate_batch(
    batch: ExecutionBatchSchema,
    limits: ExecutionLimitsSchema,
) -> None:
    """
    Validate an individual nonempty inference batch.
    """

    if batch.patch_count > limits.max_batch_size:
        raise BatchLimitExceededError(
            "Inference batch limit exceeded."
        )


def create_execution_deadline(
    limits: ExecutionLimitsSchema,
) -> float:
    """
    Create a cooperative deadline using a monotonic clock.
    """

    deadline = monotonic() + limits.timeout_seconds

    if not isfinite(deadline):
        raise ValueError(
            "Execution deadline must be finite."
        )

    return deadline


def remaining_execution_seconds(
    deadline: float,
) -> float:
    """
    Return remaining execution time in seconds.

    The deadline must originate from the monotonic clock.
    """

    if isinstance(deadline, bool) or not isinstance(
        deadline,
        (int, float),
    ):
        raise TypeError(
            "Execution deadline must be numeric."
        )

    if not isfinite(deadline):
        raise ValueError(
            "Execution deadline must be finite."
        )

    return max(
        0.0,
        deadline - monotonic(),
    )


def check_execution_deadline(
    deadline: float,
) -> None:
    """
    Reject execution when its cooperative deadline expires.

    This function does not interrupt an active model call,
    terminate a worker or cancel GPU computation.
    """

    if remaining_execution_seconds(deadline) <= 0.0:
        raise ExecutionTimeoutError(
            "Execution deadline exceeded."
        )
