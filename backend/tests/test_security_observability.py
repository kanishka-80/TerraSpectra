import io
import json
import logging

import pytest

from fastapi.testclient import TestClient

from backend.app.core.config import settings
from backend.app.main import create_app
from backend.app.core.logging_config import JsonLogFormatter
from backend.app.api.v1.predictions import get_inference_service
from backend.app.services.inference_service import InferenceService
from backend.app.services.inference_exceptions import DataProviderError
from backend.app.services.model_adapter import ModelAdapter


SECRET = "PRIVATE_SECURITY_TEST_VALUE"
ORIGIN = "http://localhost:5173"


@pytest.fixture
def runtime(monkeypatch):
    monkeypatch.setattr(settings, "APP_ENV", "development")
    monkeypatch.setattr(settings, "DEBUG", False)
    monkeypatch.setattr(settings, "INFERENCE_MODE", "mock")
    monkeypatch.setattr(settings, "CORS_ALLOWED_ORIGINS", [ORIGIN])

    monkeypatch.setattr(
        type(settings),
        "get_execution_limits",
        lambda self: None,
    )

    app = create_app()

    with TestClient(
        app,
        raise_server_exceptions=False,
    ) as client:
        yield app, client


@pytest.fixture
def captured_logs():
    stream = io.StringIO()

    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonLogFormatter())

    logger = logging.getLogger("terraspectra")
    logger.addHandler(handler)

    try:
        yield stream
    finally:
        logger.removeHandler(handler)


@pytest.mark.parametrize("adapter", [None, object()])
def test_invalid_adapter_readiness(runtime, adapter):
    app, client = runtime

    app.state.model_adapter = adapter

    response = client.get("/api/v1/system/status")

    assert response.status_code == 200
    assert response.json()["model_ready"] is False
    assert response.json()["real_inference_available"] is False


def test_invalid_runtime_mode_fails_closed(runtime):
    app, client = runtime

    app.state.inference_mode = SECRET

    response = client.get("/api/v1/system/status")

    assert response.status_code == 200
    assert response.json()["active_adapter"] == "none"
    assert response.json()["analysis_available"] is False
    assert response.json()["inference"]["mode"] == "unavailable"
    assert SECRET not in response.text

    assert client.post(
        "/api/v1/analyze",
        json={},
    ).status_code == 503


def test_invalid_initialization_state_not_exposed(runtime):
    app, client = runtime

    app.state.model_adapter.initialization_state = SECRET

    response = client.get("/api/v1/system/status")

    assert response.status_code == 200
    assert SECRET not in response.text

    assert (
        response.json()["inference"]["initialization_state"]
        == "not_initialized"
    )


def test_adapter_requires_strict_boolean_readiness():
    adapter = ModelAdapter()

    adapter.is_initialized = 1
    adapter.model = object()

    assert adapter.is_ready() is False


@pytest.mark.parametrize(
    "error,expected_status",
    [
        (DataProviderError, 503),
        (RuntimeError, 500),
    ],
)
def test_errors_do_not_expose_private_details(
    runtime,
    captured_logs,
    error,
    expected_status,
):
    app, client = runtime

    def failing_predictor(request):
        raise error(SECRET)

    app.dependency_overrides[
        get_inference_service
    ] = lambda: InferenceService(
        predictor=failing_predictor
    )

    response = client.post(
        "/api/v1/analyze",
        json={},
        headers={"Origin": ORIGIN},
    )

    assert response.status_code == expected_status
    assert SECRET not in response.text
    assert SECRET not in captured_logs.getvalue()
    assert response.headers["X-Request-ID"]
    assert response.headers["Access-Control-Allow-Origin"] == ORIGIN


def test_client_cannot_submit_artifact_references(runtime):
    _, client = runtime

    response = client.post(
        "/api/v1/analyze",
        json={
            "checkpoint_path": SECRET,
            "source_url": SECRET,
            "model_artifact_path": SECRET,
            SECRET: SECRET,
        },
    )

    assert response.status_code == 422
    assert SECRET not in response.text

    assert response.json()["error_code"] == (
        "VALIDATION_ERROR"
    )


def test_checkpoint_failure_does_not_expose_path(
    captured_logs,
    tmp_path,
):
    artifact = tmp_path / SECRET
    artifact.write_text("Synthetic fixture")

    def failing_loader(path, device):
        raise RuntimeError(SECRET)

    adapter = ModelAdapter(
        artifact_path=str(artifact),
        loader=failing_loader,
    )

    assert adapter.initialize() is False
    assert adapter.is_ready() is False
    assert SECRET not in captured_logs.getvalue()


def test_request_and_job_correlation(runtime, captured_logs):
    _, client = runtime

    response = client.post(
        "/api/v1/analyze",
        json={"dataset_id": "correlation-test"},
        headers={
            "X-Request-ID": SECRET,
            "Authorization": f"Bearer {SECRET}",
        },
    )

    assert response.status_code == 200

    request_id = response.headers["X-Request-ID"]
    job_id = response.json()["job_id"]

    assert request_id != SECRET

    retained = client.get(
        f"/api/v1/jobs/{job_id}"
    )

    assert retained.status_code == 200

    retrieval_id = retained.headers["X-Request-ID"]

    assert retrieval_id != request_id

    records = [
        json.loads(line)
        for line in captured_logs.getvalue().splitlines()
    ]

    assert any(
        record.get("event") == "inference_completed"
        and record.get("request_id") == request_id
        and record.get("job_id") == job_id
        for record in records
    )

    assert any(
        record.get("event") == "job_retrieved"
        and record.get("request_id") == retrieval_id
        and record.get("job_id") == job_id
        for record in records
    )

    assert SECRET not in captured_logs.getvalue()


def test_documentation_route_logging(runtime, captured_logs):
    _, client = runtime

    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 200

    client.get(f"/unknown/{SECRET}")

    records = [
        json.loads(line)
        for line in captured_logs.getvalue().splitlines()
    ]

    paths = {
        record.get("path")
        for record in records
        if record.get("event") == "request_completed"
    }

    assert "/docs" in paths
    assert "/redoc" in paths
    assert "/openapi.json" in paths

    assert SECRET not in captured_logs.getvalue()


def test_formatter_rejects_invalid_prediction_context():
    record = logging.LogRecord(
        name="terraspectra.security_test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Synthetic log record",
        args=(),
        exc_info=None,
    )

    record.job_id = f"private/{SECRET}"
    record.prediction_type = SECRET
    record.inference_status = SECRET
    record.is_mock = SECRET

    formatted = JsonLogFormatter().format(record)

    assert SECRET not in formatted
