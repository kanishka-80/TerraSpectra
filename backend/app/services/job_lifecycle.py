
from datetime import datetime, timezone
from uuid import uuid4

from backend.app.schemas.job import (
    JobErrorSchema,
    JobStatusSchema,
)


class InvalidJobTransitionError(ValueError):
    """An invalid job lifecycle transition was attempted."""


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def create_job(
    *,
    start_immediately: bool = False,
) -> JobStatusSchema:
    """
    Create a queued or immediately running job.

    Synchronous callers should create running jobs
    only after acquiring execution capacity.
    """

    now = utc_now()

    return JobStatusSchema(
        job_id=uuid4(),
        status=(
            "running"
            if start_immediately
            else "queued"
        ),
        created_at=now,
        started_at=(
            now
            if start_immediately
            else None
        ),
        progress=0.0,
    )


def start_job(
    job: JobStatusSchema,
) -> JobStatusSchema:
    """
    Transition a queued job into running.
    """

    if job.status != "queued":
        raise InvalidJobTransitionError(
            "Only queued jobs can be started."
        )

    return JobStatusSchema.model_validate({
        **job.model_dump(),
        "status": "running",
        "started_at": utc_now(),
    })


def update_job_progress(
    job: JobStatusSchema,
    progress: float,
) -> JobStatusSchema:
    """
    Update observed progress for a running job.

    Progress must not decrease or reach completion
    before the result has been validated.
    """

    if job.status != "running":
        raise InvalidJobTransitionError(
            "Only running jobs can update progress."
        )

    if (
        isinstance(progress, bool)
        or not isinstance(progress, (int, float))
    ):
        raise TypeError(
            "Job progress must be numeric."
        )

    if progress < job.progress:
        raise InvalidJobTransitionError(
            "Job progress cannot decrease."
        )

    return JobStatusSchema.model_validate({
        **job.model_dump(),
        "progress": progress,
    })


def complete_job(
    job: JobStatusSchema,
) -> JobStatusSchema:
    """
    Transition a running job into completed.

    The caller must validate the prediction result
    before invoking this function.
    """

    if job.status != "running":
        raise InvalidJobTransitionError(
            "Only running jobs can be completed."
        )

    return JobStatusSchema.model_validate({
        **job.model_dump(),
        "status": "completed",
        "completed_at": utc_now(),
        "progress": 1.0,
    })


def fail_job(
    job: JobStatusSchema,
    error: JobErrorSchema,
) -> JobStatusSchema:
    """
    Transition a queued or running job into failed.
    """

    if job.status not in ("queued", "running"):
        raise InvalidJobTransitionError(
            "Terminal jobs cannot transition to failed."
        )

    if not isinstance(error, JobErrorSchema):
        raise TypeError(
            "Job error must be validated."
        )

    return JobStatusSchema.model_validate({
        **job.model_dump(),
        "status": "failed",
        "completed_at": utc_now(),
        "error": error.model_dump(),
    })
