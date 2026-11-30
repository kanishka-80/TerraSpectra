
from uuid import UUID

from backend.app.core.limits import (
    create_execution_deadline,
    check_execution_deadline,
    remaining_execution_seconds,
)

from backend.app.core.workload_tracker import (
    WorkloadTracker,
)

from backend.app.schemas.execution import (
    ExecutionLimitsSchema,
    ExecutionWorkloadSchema,
    ExecutionBatchSchema,
)

from backend.app.services.inference_exceptions import (
    PredictionOutputError,
)


class ExecutionContext:
    """
    Request-local context for bounded synchronous execution.

    Trusted providers and executors must reserve resources
    before allocation or model execution.
    """

    def __init__(
        self,
        job_id: UUID,
        requested_tiles: int,
        limits: ExecutionLimitsSchema,
    ):
        if not isinstance(job_id, UUID):
            raise TypeError(
                "Execution job ID must be a UUID."
            )

        self._job_id = job_id

        self._tracker = WorkloadTracker(
            requested_tiles=requested_tiles,
            limits=limits,
        )

        self._deadline = create_execution_deadline(
            limits
        )

        self._closed = False

    @property
    def job_id(self) -> UUID:
        return self._job_id

    @property
    def workload(self) -> ExecutionWorkloadSchema:
        return self._tracker.workload

    @property
    def batch_count(self) -> int:
        return self._tracker.batch_count

    @property
    def submitted_patch_count(self) -> int:
        return self._tracker.submitted_patch_count

    @property
    def remaining_tiles(self) -> int:
        return self._tracker.remaining_tiles

    @property
    def remaining_patches(self) -> int:
        return self._tracker.remaining_patches

    @property
    def remaining_unsubmitted_patches(self) -> int:
        return (
            self._tracker.remaining_unsubmitted_patches
        )

    @property
    def remaining_seconds(self) -> float:
        return remaining_execution_seconds(
            self._deadline
        )

    def check_active(self) -> None:
        if self._closed:
            raise RuntimeError(
                "Execution context is closed."
            )

        check_execution_deadline(
            self._deadline
        )

    def reserve_workload(
        self,
        *,
        tile_count: int = 0,
        patch_count: int = 0,
    ) -> ExecutionWorkloadSchema:

        self.check_active()

        return self._tracker.reserve_workload(
            tile_count=tile_count,
            patch_count=patch_count,
        )

    def reserve_batch(
        self,
        patch_count: int,
    ) -> ExecutionBatchSchema:

        self.check_active()

        return self._tracker.reserve_batch(
            patch_count
        )

    def validate_completion(self) -> None:
        """
        Verify that all reserved patches were submitted.

        Submission accounting does not independently
        prove successful model computation.
        """

        self.check_active()

        if self.remaining_unsubmitted_patches != 0:
            raise PredictionOutputError(
                "Reserved workload was not fully submitted."
            )

    def close(self) -> None:
        """
        Prevent further resource reservations.
        """

        self._closed = True
