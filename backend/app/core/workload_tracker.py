
from backend.app.core.limits import (
    validate_requested_tiles,
    validate_workload,
    validate_batch,
)

from backend.app.schemas.execution import (
    ExecutionLimitsSchema,
    ExecutionWorkloadSchema,
    ExecutionBatchSchema,
)


class WorkloadTracker:
    """
    Track cumulative workload for one execution.

    This tracker is owned by a single synchronous
    execution and must not be shared across requests
    or concurrent worker threads.

    Reservations must be made before the corresponding
    provider allocation or model execution.
    """

    def __init__(
        self,
        requested_tiles: int,
        limits: ExecutionLimitsSchema,
    ):
        if not isinstance(
            limits,
            ExecutionLimitsSchema,
        ):
            raise TypeError(
                "Execution limits must be validated."
            )

        self._requested_tiles = validate_requested_tiles(
            requested_tiles,
            limits,
        )

        self._limits = limits

        self._tile_count = 0
        self._patch_count = 0

        self._submitted_patch_count = 0
        self._batch_count = 0

    @property
    def workload(self) -> ExecutionWorkloadSchema:
        """
        Return the current reserved workload snapshot.
        """

        return ExecutionWorkloadSchema(
            tile_count=self._tile_count,
            patch_count=self._patch_count,
        )

    @property
    def submitted_patch_count(self) -> int:
        return self._submitted_patch_count

    @property
    def batch_count(self) -> int:
        return self._batch_count

    @property
    def remaining_tiles(self) -> int:
        return (
            self._requested_tiles
            - self._tile_count
        )

    @property
    def remaining_patches(self) -> int:
        return (
            self._limits.max_total_patches
            - self._patch_count
        )

    @property
    def remaining_unsubmitted_patches(self) -> int:
        return (
            self._patch_count
            - self._submitted_patch_count
        )

    @staticmethod
    def _validate_increment(
        value: int,
    ) -> None:
        if type(value) is not int:
            raise TypeError(
                "Workload increment must be an integer."
            )

        if value < 0:
            raise ValueError(
                "Workload increment cannot be negative."
            )

    def reserve_workload(
        self,
        *,
        tile_count: int = 0,
        patch_count: int = 0,
    ) -> ExecutionWorkloadSchema:
        """
        Reserve additional tile and patch capacity.

        Invalid reservations leave the existing
        workload unchanged.
        """

        self._validate_increment(tile_count)
        self._validate_increment(patch_count)

        candidate = ExecutionWorkloadSchema(
            tile_count=(
                self._tile_count + tile_count
            ),
            patch_count=(
                self._patch_count + patch_count
            ),
        )

        validate_workload(
            workload=candidate,
            requested_tiles=self._requested_tiles,
            limits=self._limits,
        )

        self._tile_count = candidate.tile_count
        self._patch_count = candidate.patch_count

        return candidate

    def reserve_batch(
        self,
        patch_count: int,
    ) -> ExecutionBatchSchema:
        """
        Reserve one batch from the existing patch budget.

        This records submitted work, not successful
        model predictions.
        """

        batch = ExecutionBatchSchema(
            batch_index=self._batch_count,
            patch_count=patch_count,
        )

        validate_batch(
            batch,
            self._limits,
        )

        if (
            batch.patch_count
            > self.remaining_unsubmitted_patches
        ):
            from backend.app.services.inference_exceptions import (
                PatchLimitExceededError,
            )

            raise PatchLimitExceededError(
                "Batch exceeds reserved patch workload."
            )

        self._submitted_patch_count += (
            batch.patch_count
        )

        self._batch_count += 1

        return batch
