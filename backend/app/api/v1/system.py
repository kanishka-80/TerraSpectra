
from fastapi import APIRouter

from backend.app.core.config import settings
from backend.app.services.model_adapter import model_adapter

router = APIRouter()


@router.get("/status")
def get_system_status():
    return {
        "status": "operational",
        "service": settings.APP_NAME,
        "version": "v1",
        "inference": {
            "mode": "mock",
            "mock_available": True,
            "model_ready": model_adapter.is_ready(),
            "real_inference_available": model_adapter.is_ready(),
        },
    }
