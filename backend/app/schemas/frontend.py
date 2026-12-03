from datetime import datetime
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    field_validator,
)

from backend.app.schemas.analysis import (
    AnalysisRequestSchema,
    StandardResponseEnvelope,
)

from backend.app.schemas.common import ErrorResponse


JOB_ID_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._-]*$"
MAX_JOB_ID_LENGTH = 200


class FrontendAnalysisRequestSchema(
    AnalysisRequestSchema
):
    """
    Frontend-compatible synchronous analysis request.

    Asynchronous execution is not supported until a
    persistent job execution infrastructure exists.
    """

    async_execution: StrictBool = False

    @field_validator("async_execution")
    @classmethod
    def validate_execution_mode(cls, value):
        if value:
            raise ValueError(
                "Asynchronous execution is not supported."
            )

        return value

    def to_analysis_request(self) -> AnalysisRequestSchema:
        return AnalysisRequestSchema.model_validate(
            self.model_dump(
                exclude={"async_execution"},
                exclude_unset=True,
            )
        )


class FrontendPredictionResponseSchema(
    StandardResponseEnvelope
):
    model_config = ConfigDict(
        populate_by_name=True
    )

    is_mock: StrictBool = Field(
        alias="_isMock"
    )

    is_sample_fixture: StrictBool = Field(
        default=False,
        alias="_isSampleFixture",
    )

    message: str | None = None


class FrontendSystemStatusSchema(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True
    )

    status: str

    service: str

    version: str

    startup_completed: bool

    model_ready: StrictBool

    mock_available: StrictBool

    real_inference_available: StrictBool

    analysis_available: StrictBool

    active_adapter: Literal[
        "mock",
        "real",
        "none",
    ]

    is_mock: StrictBool = Field(
        alias="_isMock"
    )

    model_metadata: dict[str, Any] | None = None

    inference: dict[str, Any]

    timestamp: datetime


class FrontendErrorResponseSchema(ErrorResponse):
    error_code: str

    timestamp: datetime


class FrontendValidationErrorResponseSchema(
    FrontendErrorResponseSchema
):
    details: list[dict[str, Any]] | None = None

class FrontendJobStatusSchema(BaseModel):
    """
    Public response for retrieving a successfully
    completed synchronous analysis.

    This schema does not imply asynchronous execution
    or persistent job storage.
    """

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )

    job_id: str = Field(
        min_length=1,
        max_length=MAX_JOB_ID_LENGTH,
        pattern=JOB_ID_PATTERN,
    )

    status: Literal["completed"] = "completed"

    created_at: datetime

    updated_at: datetime

    progress: Literal[1.0] = 1.0

    result: FrontendPredictionResponseSchema

    error: None = None

    @field_validator(
        "created_at",
        "updated_at",
    )
    @classmethod
    def validate_job_timestamp(cls, value):

        from datetime import timedelta

        if (
            value.tzinfo is None
            or value.utcoffset() != timedelta(0)
        ):
            raise ValueError(
                "Job timestamps must use UTC."
            )

        return value
