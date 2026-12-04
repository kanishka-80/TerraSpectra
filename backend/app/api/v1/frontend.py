from datetime import datetime, timezone

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request

from backend.app.api.v1.predictions import (
    get_inference_service,
)

from backend.app.api.v1.system import (
    get_system_status,
)

from backend.app.schemas.frontend import (
    FrontendJobStatusSchema,
    JOB_ID_PATTERN,
    MAX_JOB_ID_LENGTH,
    FrontendAnalysisRequestSchema,
    FrontendPredictionResponseSchema,
    FrontendSystemStatusSchema,
    FrontendErrorResponseSchema,
    FrontendValidationErrorResponseSchema,
)

from backend.app.services.frontend_formatter import (
    format_frontend_result,
)

from backend.app.services.inference_service import (
    InferenceService,
)


from backend.app.services.job_registry import JobStoreOutcome


from backend.app.core.config import settings

from backend.app.core.analysis_admission import (
    ensure_response_size,
)


from backend.app.core.logging_config import get_logger


logger = get_logger("frontend")

router = APIRouter()


@router.get(
    "/system/status",
    response_model=FrontendSystemStatusSchema,
    responses={
        500: {
            "model": FrontendErrorResponseSchema
        }
    },
)
def get_frontend_system_status(
    request: Request,
) -> FrontendSystemStatusSchema:
    """
    Expose frontend-compatible system readiness
    without falsely reporting trained model readiness.
    """

    status = get_system_status(request)

    inference = status["inference"]

    mock_available = inference["mock_available"]

    real_available = (
        inference["real_inference_available"]
    )

    if mock_available:
        active_adapter = "mock"

    elif real_available:
        active_adapter = "real"

    else:
        active_adapter = "none"

    return FrontendSystemStatusSchema(
        **status,
        model_ready=inference["model_ready"],
        mock_available=mock_available,
        real_inference_available=real_available,
        analysis_available=(
            mock_available or real_available
        ),
        active_adapter=active_adapter,
        is_mock=mock_available,
        model_metadata=None,
        timestamp=datetime.now(timezone.utc),
    )


@router.post(
    "/analyze",
    response_model=FrontendPredictionResponseSchema,
    responses={
        422: {
            "model": FrontendValidationErrorResponseSchema
        },
        409: {
            "model": FrontendErrorResponseSchema
        },
        413: {
            "model": FrontendErrorResponseSchema
        },
        503: {
            "model": FrontendErrorResponseSchema
        },
        504: {
            "model": FrontendErrorResponseSchema
        },
        500: {
            "model": FrontendErrorResponseSchema
        },
    },
)
def analyze(
    request: FrontendAnalysisRequestSchema,
    http_request: Request,
    service: InferenceService = Depends(
        get_inference_service
    ),
) -> FrontendPredictionResponseSchema:
    """
    Execute synchronous analysis through the same
    validated inference service as /predictions.
    """

    created_at = datetime.now(timezone.utc)

    analysis_request = (
        request.to_analysis_request()
    )

    admission = http_request.app.state.analysis_admission

    with admission.acquire(analysis_request):
        result = service.predict(
            analysis_request
        )

        payload = format_frontend_result(
            result,
            analysis_request,
        )

        response = FrontendPredictionResponseSchema(
            status="success",
            timestamp=datetime.now(timezone.utc),
            job_id=payload["job_id"],
            is_mock=payload["is_mock"],
            is_sample_fixture=(
                payload["prediction_type"]
                == "SYNTHETIC_TEST_ONLY"
            ),
            message=payload.get("message"),
            data=payload,
        )


        job = FrontendJobStatusSchema(
            job_id=response.job_id,
            created_at=created_at,
            updated_at=response.timestamp,
            result=response,
        )

        ensure_response_size(
            response,
            settings.MAX_ANALYSIS_RESPONSE_BYTES,
        )

        registry = http_request.app.state.job_registry

        outcome = registry.store_with_outcome(job)

        if outcome is JobStoreOutcome.DUPLICATE:
            raise HTTPException(
                status_code=409,
                detail="Duplicate job identifier.",
            )

        return response


@router.get(
    "/jobs/{job_id}",
    response_model=FrontendJobStatusSchema,
    responses={
        404: {
            "model": FrontendErrorResponseSchema
        },
        422: {
            "model": FrontendValidationErrorResponseSchema
        },
        500: {
            "model": FrontendErrorResponseSchema
        },
    },
)
def get_frontend_job_status(
    job_id: Annotated[
        str,
        Path(
            min_length=1,
            max_length=MAX_JOB_ID_LENGTH,
            pattern=JOB_ID_PATTERN,
        ),
    ],
    request: Request,
) -> FrontendJobStatusSchema:
    """
    Retrieve a retained completed synchronous analysis.

    Unknown, expired or evicted jobs return HTTP 404.

    This endpoint does not provide asynchronous execution
    or persistent job storage.
    """

    registry = request.app.state.job_registry

    job = registry.get(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found.",
        )

    logger.info(
        "Retained job retrieved",
        extra={
            "event": "job_retrieved",
            "job_id": job.job_id,
            "is_mock": job.result.is_mock,
        },
    )

    return job
