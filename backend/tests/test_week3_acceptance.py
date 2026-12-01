
from datetime import datetime, timedelta
from uuid import UUID

import pytest

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.config import settings
from backend.app.schemas.execution import (
    ExecutionLimitsSchema,
)


@pytest.fixture
def mock_client(monkeypatch):

    monkeypatch.setattr(
        settings,
        "INFERENCE_MODE",
        "mock",
    )

    monkeypatch.setattr(
        type(settings),
        "get_execution_limits",
        lambda self: None,
    )

    with TestClient(app) as client:
        yield client


def prediction_payload():

    return {
        "dataset_id": "ACCEPTANCE_TEST_DATASET",
        "sensor_name": "ACCEPTANCE_TEST_SENSOR",
        "scene_id": "TEST_SCENE",
        "tile_id": "TEST_TILE",
        "bounding_box": [
            73.0,
            18.0,
            74.0,
            19.0,
        ],
        "crs": "EPSG:4326",
        "max_tiles": 1,
        "include_uncertainty": True,
    }


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/health",
        "/openapi.json",
        "/docs",
        "/redoc",
    ],
)
def test_public_endpoints(mock_client, path):

    response = mock_client.get(path)

    assert response.status_code == 200

    request_id = response.headers[
        "X-Request-ID"
    ]

    UUID(request_id)


def test_openapi_prediction_contract(mock_client):

    response = mock_client.get(
        "/openapi.json"
    )

    assert response.status_code == 200

    schema = response.json()

    paths = schema["paths"]

    assert "get" in paths[
        f"{settings.API_PREFIX}/status"
    ]

    prediction = paths[
        f"{settings.API_PREFIX}/predictions"
    ]["post"]

    assert "requestBody" in prediction

    assert "200" in prediction["responses"]

    schemas = schema["components"]["schemas"]

    assert "AnalysisRequestSchema" in schemas

    assert "StandardResponseEnvelope" in schemas


def test_mock_readiness_contract(mock_client):

    response = mock_client.get(
        f"{settings.API_PREFIX}/status"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["startup_completed"] is True

    inference = result["inference"]

    assert inference["mode"] == "mock"

    assert inference["mock_available"] is True

    assert inference["model_ready"] is False

    assert (
        inference["real_inference_available"]
        is False
    )

    assert (
        inference["execution_limits_configured"]
        is False
    )

    assert (
        inference["bounded_execution_available"]
        is False
    )


def test_mock_prediction_envelope(mock_client):

    response = mock_client.post(
        f"{settings.API_PREFIX}/predictions",
        json=prediction_payload(),
    )

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == "success"

    UUID(result["job_id"])

    UUID(response.headers["X-Request-ID"])

    timestamp = datetime.fromisoformat(
        result["timestamp"]
    )

    assert timestamp.utcoffset() == timedelta(0)

    data = result["data"]

    assert data["job_id"] == result["job_id"]

    assert data["prediction_type"] == "MOCK_ONLY"

    assert data["is_mock"] is True

    assert data["inference_status"] == "simulated"

    assert (
        data["request_context"]
        == prediction_payload()
    )


def test_unique_request_and_job_identifiers(
    mock_client,
):

    endpoint = (
        f"{settings.API_PREFIX}/predictions"
    )

    first = mock_client.post(
        endpoint,
        json=prediction_payload(),
    )

    second = mock_client.post(
        endpoint,
        json=prediction_payload(),
    )

    assert first.status_code == 200

    assert second.status_code == 200

    assert (
        first.headers["X-Request-ID"]
        != second.headers["X-Request-ID"]
    )

    assert (
        first.json()["job_id"]
        != second.json()["job_id"]
    )


def test_validation_error_is_sanitized(
    mock_client,
):

    secret = "ACCEPTANCE_TEST_PRIVATE_VALUE"

    response = mock_client.post(
        f"{settings.API_PREFIX}/predictions",
        json={
            "max_tiles": 0,
            "unexpected_field": secret,
        },
    )

    assert response.status_code == 422

    result = response.json()

    assert result["status"] == "error"

    assert result["code"] == "VALIDATION_ERROR"

    assert secret not in response.text

    assert (
        "unexpected_field"
        not in response.text
    )

    UUID(response.headers["X-Request-ID"])


def test_model_mode_without_artifact(
    monkeypatch,
):

    monkeypatch.setattr(
        settings,
        "INFERENCE_MODE",
        "model",
    )

    monkeypatch.setattr(
        settings,
        "MODEL_ARTIFACT_PATH",
        None,
    )

    monkeypatch.setattr(
        type(settings),
        "get_execution_limits",
        lambda self: None,
    )

    with TestClient(app) as client:

        status = client.get(
            f"{settings.API_PREFIX}/status"
        )

        assert status.status_code == 200

        inference = status.json()["inference"]

        assert inference["mode"] == "model"

        assert inference["mock_available"] is False

        assert inference["model_ready"] is False

        assert (
            inference["real_inference_available"]
            is False
        )

        response = client.post(
            f"{settings.API_PREFIX}/predictions",
            json=prediction_payload(),
        )

        assert response.status_code == 503

        result = response.json()

        assert result["status"] == "error"

        assert "data" not in result

        UUID(response.headers["X-Request-ID"])


def test_execution_resources_do_not_authorize_model(
    monkeypatch,
):

    limits = ExecutionLimitsSchema(
        max_tiles=10,
        max_total_patches=32,
        max_batch_size=8,
        max_concurrent_executions=1,
        timeout_seconds=10.0,
    )

    monkeypatch.setattr(
        settings,
        "INFERENCE_MODE",
        "model",
    )

    monkeypatch.setattr(
        settings,
        "MODEL_ARTIFACT_PATH",
        None,
    )

    monkeypatch.setattr(
        type(settings),
        "get_execution_limits",
        lambda self: limits,
    )

    with TestClient(app) as client:

        response = client.get(
            f"{settings.API_PREFIX}/status"
        )

        assert response.status_code == 200

        inference = response.json()["inference"]

        assert (
            inference["execution_limits_configured"]
            is True
        )

        assert (
            inference["bounded_execution_available"]
            is True
        )

        assert inference["model_ready"] is False

        assert (
            inference["real_inference_available"]
            is False
        )

        prediction = client.post(
            f"{settings.API_PREFIX}/predictions",
            json=prediction_payload(),
        )

        assert prediction.status_code == 503


def test_application_lifecycle_cleanup(
    monkeypatch,
):

    monkeypatch.setattr(
        settings,
        "INFERENCE_MODE",
        "mock",
    )

    monkeypatch.setattr(
        type(settings),
        "get_execution_limits",
        lambda self: None,
    )

    with TestClient(app):

        assert app.state.startup_completed is True

        adapter = app.state.model_adapter

    assert app.state.startup_completed is False

    assert (
        app.state.real_inference_available
        is False
    )

    assert app.state.execution_limits is None

    assert (
        app.state.bounded_execution_service
        is None
    )

    assert adapter.is_ready() is False

    assert (
        adapter.initialization_state
        == "shutdown"
    )
