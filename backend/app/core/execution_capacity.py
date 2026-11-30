
from collections.abc import Iterator
from contextlib import contextmanager
from threading import BoundedSemaphore

from backend.app.schemas.execution import (
    ExecutionLimitsSchema,
)

from backend.app.services.inference_exceptions import (
    ExecutionCapacityError,
)


class ExecutionCapacityController:
    """
    Control concurrent execution admission within one process.

    Capacity is acquired without waiting and is released
    when execution finishes or raises an exception.

    This controller does not provide distributed locking,
    persistent queues or hard computation cancellation.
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

        self._max_concurrent_executions = (
            limits.max_concurrent_executions
        )

        self._semaphore = BoundedSemaphore(
            self._max_concurrent_executions
        )

    @property
    def max_concurrent_executions(self) -> int:
        """
        Return the configured execution capacity.
        """

        return self._max_concurrent_executions

    @contextmanager
    def acquire(self) -> Iterator[None]:
        """
        Acquire one execution slot without blocking.

        Always release an acquired slot, including when
        execution fails.
        """

        acquired = self._semaphore.acquire(
            blocking=False
        )

        if not acquired:
            raise ExecutionCapacityError(
                "Execution capacity is temporarily unavailable."
            )

        try:
            yield

        finally:
            self._semaphore.release()
