from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest

from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.core.config import settings
from backend.app.api.v1.predictions import get_inference_service
from backend.app.services.inference_service import InferenceService
from backend.app.services.mock_inference import generate_mock_prediction


ANALYZE = "/api/v1/analyze"
PREDICT = "/api/v1/predictions"
ORIGIN = "http://localhost:5173"


@pytest.fixture
def runtime(monkeypatch):
    monkeypatch.setattr(settings, "INFERENCE_MODE", "mock")
    monkeypatch.setattr(settings, "DEBUG", False)
    monkeypatch.setattr(settings, "CORS_ALLOWED_ORIGINS", [ORIGIN])
    monkeypatch.setattr(settings, "MAX_ANALYSIS_REQUEST_BYTES", 1024)
    monkeypatch.setattr(settings, "MAX_ACTIVE_ANALYSES", 1)
    monkeypatch.setattr(
        type(settings),
        "get_execution_limits",
        lambda self: None,
    )

    app = create_app()

    with TestClient(app, raise_server_exceptions=False) as client:
        yield app, client


@pytest.mark.parametrize("endpoint", [ANALYZE, PREDICT])
def test_oversized_request(runtime, endpoint):
    _, client = runtime

    response = client.post(
        endpoint,
        content=b"x" * 1025,
        headers={
            "Content-Type": "application/json",
            "Origin": ORIGIN,
        },
    )

    assert response.status_code == 413
    assert response.json()["code"] == "HTTP_413"
    assert response.headers["Access-Control-Allow-Origin"] == ORIGIN
    assert response.headers["X-Request-ID"]

    if endpoint == ANALYZE:
        assert response.json()["error_code"] == "HTTP_413"
    else:
        assert "error_code" not in response.json()


def test_request_without_content_length(runtime):
    _, client = runtime

    response = client.post(
        ANALYZE,
        content=iter([b"x" * 700, b"x" * 700]),
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 413


def test_request_exactly_at_limit(runtime):
    _, client = runtime

    response = client.post(
        ANALYZE,
        content=b"{}" + b" " * 1022,
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 200


@pytest.mark.parametrize("endpoint", [ANALYZE, PREDICT])
def test_oversized_response(runtime, monkeypatch, endpoint):
    app, client = runtime

    monkeypatch.setattr(
        settings,
        "MAX_ANALYSIS_RESPONSE_BYTES",
        1024,
    )

    response = client.post(
        endpoint,
        json={"dataset_id": "x" * 700},
    )

    assert response.status_code == 500
    assert response.json()["code"] == "HTTP_500"

    assert app.state.job_registry.job_count == 0
    assert app.state.analysis_admission.active_count == 0


def test_duplicate_and_capacity_control(runtime):
    app, client = runtime

    entered = Event()
    release = Event()

    def blocking_predictor(request):
        entered.set()

        if not release.wait(timeout=10):
            raise RuntimeError("Test synchronization failed.")

        return generate_mock_prediction(request)

    service = InferenceService(
        predictor=blocking_predictor,
        validate_output=True,
    )

    app.dependency_overrides[
        get_inference_service
    ] = lambda: service

    payload = {"dataset_id": "active-workload"}

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(
            client.post,
            ANALYZE,
            json=payload,
        )

        try:
            assert entered.wait(timeout=5)

            duplicate = client.post(
                PREDICT,
                json=payload,
            )

            assert duplicate.status_code == 409

            capacity = client.post(
                ANALYZE,
                json={"dataset_id": "other-workload"},
            )

            assert capacity.status_code == 503

            assert capacity.json()["code"] == (
                "EXECUTION_CAPACITY_UNAVAILABLE"
            )

        finally:
            release.set()

        assert first.result(timeout=10).status_code == 200

    assert app.state.analysis_admission.active_count == 0

    repeat = client.post(ANALYZE, json=payload)

    assert repeat.status_code == 200


def test_admission_released_after_failure(runtime):
    app, client = runtime

    def failing_predictor(request):
        raise RuntimeError("PRIVATE_TEST_INFORMATION")

    service = InferenceService(
        predictor=failing_predictor,
        validate_output=True,
    )

    app.dependency_overrides[
        get_inference_service
    ] = lambda: service

    response = client.post(ANALYZE, json={})

    assert response.status_code == 500
    assert "PRIVATE_TEST_INFORMATION" not in response.text
    assert app.state.analysis_admission.active_count == 0

    app.dependency_overrides.clear()

    recovery = client.post(ANALYZE, json={})

    assert recovery.status_code == 200


def test_health_not_affected(runtime):
    _, client = runtime

    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/system/status").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_admission_reinitialized_on_startup(runtime):
    app = create_app()

    app.state = type(app.state)()

    with TestClient(app) as client:
        first_controller = app.state.analysis_admission

        assert first_controller.active_count == 0
        assert client.post(ANALYZE, json={}).status_code == 200
        assert client.post(PREDICT, json={}).status_code == 200
        assert first_controller.active_count == 0

    with TestClient(app) as client:
        second_controller = app.state.analysis_admission

        assert second_controller is not first_controller
        assert second_controller.active_count == 0
        assert client.post(ANALYZE, json={}).status_code == 200


def test_internal_job_lifecycle_success():
    from backend.app.services.job_lifecycle import (
        create_job,
        start_job,
        update_job_progress,
        complete_job,
    )

    queued = create_job()

    assert queued.status == "queued"
    assert queued.progress == 0.0

    running = start_job(queued)

    assert running.status == "running"
    assert running.job_id == queued.job_id

    progressed = update_job_progress(running, 0.5)

    assert progressed.progress == 0.5

    completed = complete_job(progressed)

    assert completed.status == "completed"
    assert completed.progress == 1.0
    assert completed.error is None
    assert completed.job_id == queued.job_id

    assert (
        completed.created_at
        <= completed.started_at
        <= completed.completed_at
    )

    assert queued.status == "queued"


@pytest.mark.parametrize("start_immediately", [False, True])
def test_internal_failed_job_state(start_immediately):
    from backend.app.schemas.job import JobErrorSchema

    from backend.app.services.job_lifecycle import (
        create_job,
        fail_job,
    )

    job = create_job(
        start_immediately=start_immediately
    )

    failed = fail_job(
        job,
        JobErrorSchema(
            code="EXECUTION_TIMEOUT",
            message="Execution deadline exceeded.",
        ),
    )

    assert failed.status == "failed"
    assert failed.error.code == "EXECUTION_TIMEOUT"
    assert failed.completed_at is not None
    assert failed.progress < 1.0
    assert failed.job_id == job.job_id


def test_terminal_job_cannot_restart():
    from backend.app.services.job_lifecycle import (
        create_job,
        complete_job,
        start_job,
        InvalidJobTransitionError,
    )

    completed = complete_job(
        create_job(start_immediately=True)
    )

    with pytest.raises(InvalidJobTransitionError):
        start_job(completed)


def test_job_progress_cannot_decrease():
    from backend.app.services.job_lifecycle import (
        create_job,
        update_job_progress,
        InvalidJobTransitionError,
    )

    running = create_job(start_immediately=True)

    progressed = update_job_progress(running, 0.5)

    with pytest.raises(InvalidJobTransitionError):
        update_job_progress(progressed, 0.2)
