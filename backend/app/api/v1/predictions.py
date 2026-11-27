from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request

from backend.app.core.config import settings
from backend.app.schemas.analysis import (
    AnalysisRequestSchema,
    StandardResponseEnvelope,
)
from backend.app.services.inference_service import (
    InferenceError,
    InferenceService,
    inference_service,
)


router = APIRouter()


def get_inference_service(
    http_request: Request,
) -> InferenceService:
    """Provide the inference service for the configured mode."""

    runtime = http_request.app.state

    startup_completed = getattr(
       runtime,
       "startup_completed",
       False,
   )

    inference_mode = (
       runtime.inference_mode
       if startup_completed
       else settings.INFERENCE_MODE
  )

    if inference_mode != "mock":
        raise HTTPException(
            status_code=503,
            detail="Inference service is temporarily unavailable.",
        )

    return inference_service


@router.post(
    "/predictions",
    response_model=StandardResponseEnvelope,
    summary="Generate a mock prediction",
    description=(
        "Accepts validated analysis inputs and returns "
        "a simulated prediction response for integration testing. "
        "No actual ML model is executed."
    ),
)
def create_prediction(
    request: AnalysisRequestSchema,
    service: InferenceService = Depends(get_inference_service),
):
    try:
        prediction_result = service.predict(request)

    except InferenceError as exc:
        raise HTTPException(
            status_code=503,
            detail="Inference service is temporarily unavailable.",
        ) from exc

    return StandardResponseEnvelope(
        status="success",
        timestamp=datetime.now(timezone.utc),
        job_id=prediction_result["job_id"],
        data=prediction_result,
    )
