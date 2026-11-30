
from datetime import datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)


JobStatus = Literal[
    "queued",
    "running",
    "completed",
    "failed",
]

JobErrorCode = Literal[
    "EXECUTION_LIMIT_EXCEEDED",
    "EXECUTION_TIMEOUT",
    "EXECUTION_CAPACITY_UNAVAILABLE",
    "MODEL_UNAVAILABLE",
    "MODEL_EXECUTION_FAILED",
    "DATA_PROVIDER_FAILED",
    "INVALID_PREDICTION_OUTPUT",
    "INTERNAL_SERVER_ERROR",
]

NonEmptyString = Annotated[
    str,
    StringConstraints(
        strict=True,
        strip_whitespace=True,
        min_length=1,
        max_length=200,
    ),
]


class JobErrorSchema(BaseModel):
    """
    Sanitized execution failure information.

    Raw exception messages, stack traces and internal
    resource paths must not be included.
    """

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )

    code: JobErrorCode

    message: NonEmptyString


class JobStatusSchema(BaseModel):
    """
    Immutable execution lifecycle snapshot.

    This schema does not implement persistent storage,
    background processing or job polling.
    """

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )

    job_id: UUID

    status: JobStatus

    created_at: datetime

    started_at: datetime | None = None

    completed_at: datetime | None = None

    progress: float = Field(
        default=0.0,
        strict=True,
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
    )

    error: JobErrorSchema | None = None

    @field_validator(
        "created_at",
        "started_at",
        "completed_at",
    )
    @classmethod
    def validate_utc_timestamp(cls, value):
        if value is None:
            return value

        if (
            value.tzinfo is None
            or value.utcoffset() != timedelta(0)
        ):
            raise ValueError(
                "Job timestamps must use UTC."
            )

        return value

    @model_validator(mode="after")
    def validate_lifecycle(self):
        if (
            self.started_at is not None
            and self.started_at < self.created_at
        ):
            raise ValueError(
                "Job start cannot precede creation."
            )

        if (
            self.completed_at is not None
            and self.completed_at < self.created_at
        ):
            raise ValueError(
                "Job completion cannot precede creation."
            )

        if (
            self.started_at is not None
            and self.completed_at is not None
            and self.completed_at < self.started_at
        ):
            raise ValueError(
                "Job completion cannot precede start."
            )

        if self.status == "queued":
            if (
                self.started_at is not None
                or self.completed_at is not None
                or self.error is not None
                or self.progress != 0.0
            ):
                raise ValueError(
                    "Invalid queued job state."
                )

        elif self.status == "running":
            if (
                self.started_at is None
                or self.completed_at is not None
                or self.error is not None
                or self.progress >= 1.0
            ):
                raise ValueError(
                    "Invalid running job state."
                )

        elif self.status == "completed":
            if (
                self.started_at is None
                or self.completed_at is None
                or self.error is not None
                or self.progress != 1.0
            ):
                raise ValueError(
                    "Invalid completed job state."
                )

        elif self.status == "failed":
            if (
                self.completed_at is None
                or self.error is None
                or self.progress >= 1.0
            ):
                raise ValueError(
                    "Invalid failed job state."
                )

            if (
                self.started_at is None
                and self.progress != 0.0
            ):
                raise ValueError(
                    "Unstarted jobs cannot report progress."
                )

        return self
