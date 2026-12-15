
from fastapi import FastAPI, Query
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.exceptions import validation_exception_handler
from backend.app.api.v1.predictions import get_inference_service
from backend.app.services.inference_service import (
    InferenceError,
    InferenceService,
)


client = TestClient(app)

# Allows tests to inspect HTTP 500 responses instead of re-raising exceptions.
error_client = TestClient(
    app,
    raise_server_exceptions=False,
)


validation_app = FastAPI()

validation_app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler,
)


@validation_app.get("/test-validation")
def validation_endpoint(limit: int = Query(...)):
    return {"limit": limit}


validation_client = TestClient(validation_app)


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Welcome to TerraSpectra API",
        "status": "running",
    }


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_system_status_endpoint():
    response = client.get("/api/v1/status")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "operational"
    assert data["service"] == "TerraSpectra API"
    assert data["version"] == "v1"

    assert data["inference"]["mode"] == "mock"
    assert data["inference"]["mock_available"] is True
    assert data["inference"]["model_ready"] is False
    assert data["inference"]["real_inference_available"] is False


def test_not_found_error():
    response = client.get("/api/v1/does-not-exist")

    assert response.status_code == 404
    assert response.json() == {
        "status": "error",
        "message": "Not Found",
        "code": "HTTP_404",
    }


def test_validation_error():
    response = validation_client.get("/test-validation?limit=abc")

    assert response.status_code == 422
    assert response.json()["status"] == "error"
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert response.json()["message"] == "Request validation failed."
    assert "details" in response.json()


def test_prediction_returns_503_when_inference_fails():
    def failing_predictor(request):
        raise InferenceError("Internal model failure")

    failing_service = InferenceService(predictor=failing_predictor)

    app.dependency_overrides[get_inference_service] = lambda: failing_service

    try:
        response = client.post(
            "/api/v1/predictions",
            json={
                "dataset_id": "demo_dataset_001",
                "sensor_name": "Demo Sensor",
                "bounding_box": [75.8, 22.6, 75.9, 22.7],
                "include_uncertainty": True,
            },
        )
    finally:
        app.dependency_overrides.pop(get_inference_service, None)

    assert response.status_code == 503
    assert response.json()["status"] == "error"
    assert response.json()["message"] == (
        "Inference service is temporarily unavailable."
    )
    assert response.json()["code"] == "HTTP_503"
    assert "Internal model failure" not in response.text


def test_prediction_returns_500_for_unexpected_error():
    def unexpected_predictor(request):
        raise RuntimeError("Sensitive internal details")

    failing_service = InferenceService(predictor=unexpected_predictor)

    app.dependency_overrides[get_inference_service] = lambda: failing_service

    try:
        response = error_client.post(
            "/api/v1/predictions",
            json={
                "dataset_id": "demo_dataset_001",
                "sensor_name": "Demo Sensor",
                "bounding_box": [75.8, 22.6, 75.9, 22.7],
                "include_uncertainty": True,
            },
        )
    finally:
        app.dependency_overrides.pop(get_inference_service, None)

    assert response.status_code == 500
    assert response.json()["status"] == "error"
    assert response.json()["code"] == "INTERNAL_SERVER_ERROR"
    assert response.json()["message"] == (
        "An unexpected server error occurred."
    )
    assert "Sensitive internal details" not in response.text
