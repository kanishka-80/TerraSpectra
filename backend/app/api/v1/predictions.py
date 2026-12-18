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
    """
    Resolve the active inference service using
    application-owned runtime state.

    Model mode fails closed unless all required
    readiness conditions are satisfied.
    """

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

    if inference_mode == "mock":
        return inference_service

    if inference_mode != "model":
        raise HTTPException(
            status_code=503,
            detail="Inference service is temporarily unavailable.",
        )

    adapter = getattr(
        runtime,
        "model_adapter",
        None,
    )

    real_inference_available = getattr(
        runtime,
        "real_inference_available",
        False,
    )

    if (
        not startup_completed
        or not real_inference_available
        or adapter is None
        or not adapter.can_predict()
    ):
        raise HTTPException(
            status_code=503,
            detail="Inference service is temporarily unavailable.",
        )

    return InferenceService(
    mode="model",
    predictor=adapter.predict,
    validate_output=True,
)


@router.post(
    "/predictions",
    response_model=StandardResponseEnvelope,
    summary="Generate a prediction",
    description=(
        "Accepts validated analysis inputs and executes "
        "the configured inference service. Mock mode "
        "returns simulated results. Model mode requires "
        "an initialized and authorized prediction adapter."
    ),
)
def create_prediction(
    request: AnalysisRequestSchema,
    service: InferenceService = Depends(
        get_inference_service
    ),
):
    """
    Execute prediction through the resolved service
    and return the standard API response envelope.
    """

    try:
        result = service.predict(request)

    except InferenceError as exc:
        raise HTTPException(
            status_code=503,
            detail="Inference service is temporarily unavailable.",
        ) from exc

    return StandardResponseEnvelope(
        status="success",
        timestamp=datetime.now(timezone.utc),
        job_id=result["job_id"],
        data=result,
    )