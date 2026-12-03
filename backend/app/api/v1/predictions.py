
from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
)

from backend.app.core.config import settings

from backend.app.core.execution_readiness import (
    bounded_model_execution_available,
)

from backend.app.schemas.analysis import (
    AnalysisRequestSchema,
    StandardResponseEnvelope,
)

from backend.app.services.bounded_predictor import (
    BoundedPredictor,
)

from backend.app.services.inference_service import (
    InferenceService,
    inference_service,
)


from backend.app.core.analysis_admission import (
    ensure_response_size,
)

from backend.app.schemas.common import ErrorResponse


router = APIRouter()


def get_inference_service(
    http_request: Request,
) -> InferenceService:
    """
    Resolve the appropriate inference service.

    Mock execution remains available by default.

    Model execution requires initialized application
    resources, explicit authorization and a bounded
    model executor.
    """

    runtime = http_request.app.state

    startup_completed = (
        getattr(runtime, "startup_completed", False)
        is True
    )

    inference_mode = (
        getattr(runtime, "inference_mode", None)
        if startup_completed
        else settings.INFERENCE_MODE
    )

    if inference_mode == "mock":
        return inference_service

    if inference_mode != "model":
        raise HTTPException(
            status_code=503,
            detail="Inference service is unavailable.",
        )

    if not bounded_model_execution_available(runtime):
        raise HTTPException(
            status_code=503,
            detail="Inference service is unavailable.",
        )

    predictor = BoundedPredictor(
        adapter=runtime.model_adapter,
        execution_service=runtime.bounded_execution_service,
    )

    return InferenceService(
        mode="model",
        predictor=predictor,
        validate_output=True,
    )


@router.post(
    "/predictions",
    response_model=StandardResponseEnvelope,
    responses={
        409: {"model": ErrorResponse},
        413: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
def create_prediction(
    request: AnalysisRequestSchema,
    http_request: Request,
    service: InferenceService = Depends(
        get_inference_service
    ),
) -> StandardResponseEnvelope:
    """
    Execute a prediction using the configured service.

    Controlled inference exceptions propagate to the
    centralized inference exception handler.

    Unexpected exceptions propagate to the global
    internal server error handler.
    """

    admission = http_request.app.state.analysis_admission

    with admission.acquire(request):
        result = service.predict(request)

        response = StandardResponseEnvelope(
            status="success",
            timestamp=datetime.now(timezone.utc),
            job_id=result["job_id"],
            data=result,
        )

        ensure_response_size(
            response,
            settings.MAX_ANALYSIS_RESPONSE_BYTES,
        )

        return response
