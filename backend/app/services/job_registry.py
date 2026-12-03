from collections import OrderedDict
from dataclasses import dataclass
from enum import Enum
from threading import RLock
from time import monotonic
from math import isfinite

from backend.app.schemas.frontend import (
    FrontendJobStatusSchema,
)


@dataclass(frozen=True)
class StoredJob:
    """
    Internal immutable serialized job record.
    """

    payload: bytes
    expires_at: float

    @property
    def size_bytes(self) -> int:
        return len(self.payload)


class JobStoreOutcome(str, Enum):
    STORED = "stored"
    DUPLICATE = "duplicate"
    OVERSIZED = "oversized"


class JobRegistry:
    """
    Thread-safe, bounded, process-local registry for
    successfully completed synchronous analysis jobs.

    This registry does not provide persistent storage,
    asynchronous execution or background processing.
    """

    def __init__(
        self,
        *,
        max_jobs: int = 100,
        ttl_seconds: float = 1800.0,
        max_job_bytes: int = 2 * 1024 * 1024,
        max_total_bytes: int = 32 * 1024 * 1024,
    ):

        limits = (
            max_jobs,
            max_job_bytes,
            max_total_bytes,
        )

        if any(
            type(value) is not int or value <= 0
            for value in limits
        ):
            raise ValueError(
                "Registry limits must be positive integers."
            )

        if (
            isinstance(ttl_seconds, bool)
            or not isinstance(ttl_seconds, (int, float))
            or not isfinite(ttl_seconds)
            or ttl_seconds <= 0
        ):
            raise ValueError(
                "Job TTL must be positive and finite."
            )

        if max_job_bytes > max_total_bytes:
            raise ValueError(
                "Single job limit exceeds total storage limit."
            )

        self._max_jobs = max_jobs
        self._ttl_seconds = ttl_seconds
        self._max_job_bytes = max_job_bytes
        self._max_total_bytes = max_total_bytes

        self._jobs: OrderedDict[str, StoredJob] = (
            OrderedDict()
        )

        self._total_bytes = 0
        self._lock = RLock()

    def _remove_locked(
        self,
        job_id: str,
    ) -> None:

        record = self._jobs.pop(job_id, None)

        if record is not None:
            self._total_bytes -= record.size_bytes

    def _purge_expired_locked(
        self,
        now: float,
    ) -> None:

        expired_ids = [
            job_id
            for job_id, record in self._jobs.items()
            if record.expires_at <= now
        ]

        for job_id in expired_ids:
            self._remove_locked(job_id)

    def store(
        self,
        job: FrontendJobStatusSchema,
    ) -> bool:
        """Preserve the existing boolean storage contract."""
        return self.store_with_outcome(job) is JobStoreOutcome.STORED

    def store_with_outcome(
        self,
        job: FrontendJobStatusSchema,
    ) -> JobStoreOutcome:
        """
        Store a validated completed analysis.

        Distinguish successful storage, duplicate IDs
        and oversized results.
        """

        if not isinstance(
            job,
            FrontendJobStatusSchema,
        ):
            raise TypeError(
                "A validated frontend job is required."
            )

        if (
            job.job_id != job.result.job_id
            or job.job_id != job.result.data.get("job_id")
        ):
            raise ValueError(
                "Job identifier mismatch."
            )

        if job.updated_at < job.created_at:
            raise ValueError(
                "Job update cannot precede creation."
            )

        payload = job.model_dump_json(
            by_alias=True,
        ).encode("utf-8")

        payload_size = len(payload)

        with self._lock:

            now = monotonic()

            self._purge_expired_locked(now)

            if job.job_id in self._jobs:
                return JobStoreOutcome.DUPLICATE

            if payload_size > self._max_job_bytes:
                return JobStoreOutcome.OVERSIZED

            while self._jobs and (
                len(self._jobs) >= self._max_jobs
                or (
                    self._total_bytes + payload_size
                    > self._max_total_bytes
                )
            ):

                oldest_id = next(iter(self._jobs))

                self._remove_locked(oldest_id)

            record = StoredJob(
                payload=payload,
                expires_at=now + self._ttl_seconds,
            )

            self._jobs[job.job_id] = record

            self._total_bytes += record.size_bytes

            return JobStoreOutcome.STORED

    def get(
        self,
        job_id: str,
    ) -> FrontendJobStatusSchema | None:
        """
        Retrieve an isolated copy of a retained job.

        Unknown, expired or evicted jobs return None.
        """

        with self._lock:

            self._purge_expired_locked(monotonic())

            record = self._jobs.get(job_id)

            if record is None:
                return None

            payload = record.payload

        return FrontendJobStatusSchema.model_validate_json(
            payload
        )

    def clear(self) -> None:
        """
        Remove all retained jobs.
        """

        with self._lock:

            self._jobs.clear()

            self._total_bytes = 0

    @property
    def job_count(self) -> int:

        with self._lock:

            self._purge_expired_locked(monotonic())

            return len(self._jobs)

    @property
    def total_bytes(self) -> int:

        with self._lock:

            self._purge_expired_locked(monotonic())

            return self._total_bytes
