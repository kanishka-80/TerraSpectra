from fastapi import APIRouter, Request

from backend.app.core.config import settings


router = APIRouter()


@router.get("/status")
def get_system_status(request: Request):
    """
    Report application runtime and inference availability.

    Model initialization and real inference availability
    are intentionally reported as separate states.
    """

    runtime = request.app.state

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
        startup_completed
        and inference_mode == "model"
        and model_ready
        and getattr(
            runtime,
            "real_inference_available",
            False,
        )
    )

    return {
        "status": "operational",
        "service": settings.APP_NAME,
        "version": "v1",
        "startup_completed": startup_completed,
        "inference": {
            "mode": inference_mode,
            "mock_available": inference_mode == "mock",
            "model_ready": model_ready,
            "real_inference_available": (
                real_inference_available
            ),
            "initialization_state": initialization_state,
        },
    }
