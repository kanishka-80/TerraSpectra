import json
import logging

from concurrent.futures import ThreadPoolExecutor
from uuid import UUID

import pytest

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.api.v1.predictions import get_inference_service
from backend.app.core.logging_config import JsonLogFormatter
from backend.app.core.request_id import (
    get_request_id,
    set_request_id,
    reset_request_id,
)
from backend.app.services.inference_service import (
    InferenceService,
    InferenceError,
)


PREDICTION_URL = "/api/v1/predictions"


class CaptureJsonHandler(logging.Handler):
    """Capture structured application logs for assertions."""

    def __init__(self):
        super().__init__()
        self.records = []
        self.setFormatter(JsonLogFormatter())

    def emit(self, record):
        self.records.append(
            json.loads(self.format(record))
        )


@pytest.fixture
def captured_logs():
    logger = logging.getLogger("terraspectra")
    handler = CaptureJsonHandler()

    previous_level = logger.level

    logger.setLevel(logging.INFO)
    logger.addHandler(handler)

    try:
        yield handler.records
    finally:
        logger.removeHandler(handler)
        logger.setLevel(previous_level)
        handler.close()


@pytest.fixture
def client():
    with TestClient(
        app,
        raise_server_exceptions=False,
    ) as test_client:
        yield test_client


@pytest.fixture
def override_predictor():
    previous_overrides = app.dependency_overrides.copy()

    def configure(predictor):
        service = InferenceService(
            predictor=predictor
        )

        app.dependency_overrides[
            get_inference_service
        ] = lambda: service

    try:
        yield configure
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(
            previous_overrides
        )


def logs_for_request(logs, request_id):
    return [
        record
        for record in logs
        if record.get("request_id") == request_id
    ]


# --------------------------------------------------
# Request ID tests
# --------------------------------------------------


def test_response_contains_valid_request_id(client):
    response = client.get("/health")

    assert response.status_code == 200

    request_id = response.headers["X-Request-ID"]

    assert UUID(request_id).version == 4


def test_sequential_requests_have_unique_ids(client):
    first = client.get("/health")
    second = client.get("/health")

    assert first.headers["X-Request-ID"] != (
        second.headers["X-Request-ID"]
    )


def test_client_request_id_is_not_trusted(client):
    response = client.get(
        "/health",
        headers={
            "X-Request-ID": "untrusted-client-id"
        },
    )

    request_id = response.headers["X-Request-ID"]

    assert request_id != "untrusted-client-id"
    assert UUID(request_id).version == 4


# --------------------------------------------------
# Successful prediction tests
# --------------------------------------------------


def test_successful_prediction_returns_200(client):
    response = client.post(
        PREDICTION_URL,
        json={
            "dataset_id": "DEMO_DATASET_01",
            "max_tiles": 1,
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "success"


def test_successful_prediction_event_sequence(
    client,
    captured_logs,
):
    response = client.post(
        PREDICTION_URL,
        json={},
    )

    assert response.status_code == 200

    records = logs_for_request(
        captured_logs,
        response.headers["X-Request-ID"],
    )

    events = [
        record["event"]
        for record in records
    ]

    assert events == [
        "request_started",
        "inference_started",
        "inference_completed",
        "request_completed",
    ]


def test_request_id_matches_all_lifecycle_logs(
    client,
    captured_logs,
):
    response = client.post(
        PREDICTION_URL,
        json={},
    )

    request_id = response.headers["X-Request-ID"]

    records = [
        record
        for record in captured_logs
        if record["event"] in {
            "request_started",
            "inference_started",
            "inference_completed",
            "request_completed",
        }
    ]

    assert len(records) == 4

    assert all(
        record.get("request_id") == request_id
        for record in records
    )


def test_job_id_matches_inference_log(
    client,
    captured_logs,
):
    response = client.post(
        PREDICTION_URL,
        json={},
    )

    job_id = response.json()["job_id"]

    completed = [
        record
        for record in captured_logs
        if record["event"] == "inference_completed"
    ]

    assert len(completed) == 1
    assert completed[0]["job_id"] == job_id


def test_mock_status_is_preserved_in_logs(
    client,
    captured_logs,
):
    response = client.post(
        PREDICTION_URL,
        json={},
    )

    data = response.json()["data"]

    completed = next(
        record
        for record in captured_logs
        if record["event"] == "inference_completed"
    )

    assert data["is_mock"] is True
    assert completed["is_mock"] is True

    assert completed["prediction_type"] == "MOCK_ONLY"
    assert completed["inference_status"] == "simulated"


# --------------------------------------------------
# Validation error tests
# --------------------------------------------------


def test_validation_failure_is_correlated(
    client,
    captured_logs,
):
    response = client.post(
        PREDICTION_URL,
        json={"max_tiles": 0},
    )

    assert response.status_code == 422

    request_id = response.headers["X-Request-ID"]

    records = logs_for_request(
        captured_logs,
        request_id,
    )

    events = [
        record["event"]
        for record in records
    ]

    assert events == [
        "request_started",
        "validation_failed",
        "request_completed",
    ]

    assert records[-1]["status_code"] == 422


def test_validation_does_not_expose_raw_input(
    client,
    captured_logs,
):
    response = client.post(
        PREDICTION_URL,
        json={
            "PRIVATE_FIELD_NAME": "SENSITIVE_TEST_VALUE",
        },
    )

    assert response.status_code == 422

    assert "SENSITIVE_TEST_VALUE" not in response.text
    assert "PRIVATE_FIELD_NAME" not in response.text

    details = response.json()["details"]

    assert details

    for detail in details:
        assert "input" not in detail
        assert "ctx" not in detail

    serialized_logs = json.dumps(captured_logs)

    assert "SENSITIVE_TEST_VALUE" not in serialized_logs
    assert "PRIVATE_FIELD_NAME" not in serialized_logs


# --------------------------------------------------
# Inference failure tests
# --------------------------------------------------


def test_controlled_inference_failure(
    client,
    captured_logs,
    override_predictor,
):
    def failing_predictor(request):
        raise InferenceError(
            "PRIVATE_MODEL_FAILURE"
        )

    override_predictor(failing_predictor)

    response = client.post(
        PREDICTION_URL,
        json={},
    )

    assert response.status_code == 503
    assert response.json()["code"] == "HTTP_503"

    records = logs_for_request(
        captured_logs,
        response.headers["X-Request-ID"],
    )

    events = [
        record["event"]
        for record in records
    ]

    assert events == [
        "request_started",
        "inference_started",
        "inference_failed",
        "inference_exception",
        "request_completed",
    ]

    assert records[-1]["status_code"] == 503

    assert "PRIVATE_MODEL_FAILURE" not in response.text
    assert "PRIVATE_MODEL_FAILURE" not in (
        json.dumps(captured_logs)
    )


def test_unexpected_failure_preserves_request_id(
    client,
    captured_logs,
    override_predictor,
):
    def failing_predictor(request):
        raise RuntimeError(
            "INTERNAL_TEST_SECRET"
        )

    override_predictor(failing_predictor)

    response = client.post(
        PREDICTION_URL,
        json={},
    )

    assert response.status_code == 500

    request_id = response.headers["X-Request-ID"]

    assert UUID(request_id).version == 4

    records = logs_for_request(
        captured_logs,
        request_id,
    )

    events = [
        record["event"]
        for record in records
    ]

    assert events == [
        "request_started",
        "inference_started",
        "inference_failed",
        "request_failed",
        "internal_server_error",
    ]

    assert records[-1]["status_code"] == 500

    assert response.json()["code"] == (
        "INTERNAL_SERVER_ERROR"
    )


def test_unexpected_error_does_not_expose_details(
    client,
    captured_logs,
    override_predictor,
):
    def failing_predictor(request):
        raise RuntimeError(
            "PRIVATE_INTERNAL_EXCEPTION"
        )

    override_predictor(failing_predictor)

    response = client.post(
        PREDICTION_URL,
        json={},
    )

    assert response.status_code == 500

    assert "PRIVATE_INTERNAL_EXCEPTION" not in (
        response.text
    )

    assert "PRIVATE_INTERNAL_EXCEPTION" not in (
        json.dumps(captured_logs)
    )

    assert response.json()["message"] == (
        "An unexpected server error occurred."
    )


# --------------------------------------------------
# Route logging tests
# --------------------------------------------------


def test_unknown_route_is_safely_logged(
    client,
    captured_logs,
):
    response = client.get(
        "/unknown-private-test-route"
    )

    assert response.status_code == 404
    assert response.json()["code"] == "HTTP_404"

    records = logs_for_request(
        captured_logs,
        response.headers["X-Request-ID"],
    )

    completed = next(
        record
        for record in records
        if record["event"] == "request_completed"
    )

    assert completed["path"] == "unmatched"
    assert completed["status_code"] == 404

    assert "unknown-private-test-route" not in (
        json.dumps(captured_logs)
    )


def test_prediction_route_and_duration(
    client,
    captured_logs,
):
    response = client.post(
        PREDICTION_URL,
        json={},
    )

    assert response.status_code == 200

    completed = next(
        record
        for record in captured_logs
        if record["event"] == "request_completed"
    )

    assert completed["path"] == PREDICTION_URL
    assert completed["duration_ms"] >= 0
    assert completed["status_code"] == 200


# --------------------------------------------------
# Context isolation tests
# --------------------------------------------------


def test_concurrent_requests_have_isolated_ids(
    captured_logs,
):
    def execute_request(index):
        with TestClient(app) as local_client:
            response = local_client.post(
                PREDICTION_URL,
                json={
                    "dataset_id": f"DEMO_{index}",
                },
            )

            assert response.status_code == 200

            return (
                response.headers["X-Request-ID"],
                response.json()["job_id"],
            )

    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(
            executor.map(execute_request, range(8))
        )

    request_ids = [
        request_id
        for request_id, _ in results
    ]

    assert len(set(request_ids)) == 8

    for request_id, job_id in results:
        records = logs_for_request(
            captured_logs,
            request_id,
        )

        assert len(records) == 4

        completed = next(
            record
            for record in records
            if record["event"] == "inference_completed"
        )

        assert completed["job_id"] == job_id


def test_nested_request_context_is_restored():
    original = get_request_id()

    outer_token = set_request_id("request-A")

    try:
        assert get_request_id() == "request-A"

        inner_token = set_request_id("request-B")

        try:
            assert get_request_id() == "request-B"
        finally:
            reset_request_id(inner_token)

        assert get_request_id() == "request-A"

    finally:
        reset_request_id(outer_token)

    assert get_request_id() == original