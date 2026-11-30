
from fastapi import APIRouter, Request

from backend.app.core.config import settings

from backend.app.core.execution_readiness import (
    execution_limits_configured,
    bounded_execution_available,
    bounded_model_execution_available,
)


router = APIRouter()


@router.get("/status")
def get_system_status(
    request: Request,
):
    """
    Report application status and inference readiness.

    Execution resource readiness is reported
    independently from model readiness.

    Real inference availability uses the same
    readiness gate as the prediction endpoint.
    """

    runtime = request.app.state

    startup_completed = (
        getattr(
            runtime,
            "startup_completed",
            False,
        ) is True
    )

    if startup_completed:
        inference_mode = getattr(
            runtime,
            "inference_mode",
            None,
        )
    else:
        inference_mode = settings.INFERENCE_MODE

    adapter = getattr(
        runtime,
        "model_adapter",
        None,
    )

    model_ready = (
        startup_completed
        and adapter is not None
        and adapter.is_ready()
    )

    initialization_state = (
        adapter.initialization_state
        if adapter is not None
        else "not_initialized"
    )

    real_inference_available = (
        bounded_model_execution_available(
            runtime
        )
    )

    return {
        "status": "operational",
        "service": settings.APP_NAME,
        "version": "v1",
        "startup_completed": startup_completed,
        "inference": {
            "mode": inference_mode,
            "mock_available": (
                inference_mode == "mock"
            ),
            "model_ready": model_ready,
            "real_inference_available": (
                real_inference_available
            ),
            "initialization_state": (
                initialization_state
            ),
            "execution_limits_configured": (
                execution_limits_configured(
                    runtime
                )
            ),
            "bounded_execution_available": (
                bounded_execution_available(
                    runtime
                )
            ),
        },
    }
