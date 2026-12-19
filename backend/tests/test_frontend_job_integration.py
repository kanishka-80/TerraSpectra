from datetime import datetime, timedelta
from unittest.mock import patch
from uuid import UUID

import pytest

from fastapi.testclient import TestClient

from backend.app.core.config import settings

from backend.app.main import create_app

from backend.app.api.v1.predictions import (
    get_inference_service,
)

from backend.app.schemas.frontend import (
    FrontendJobStatusSchema,
    FrontendErrorResponseSchema,
)

from backend.app.services.inference_service import (
    InferenceService,
)

from backend.app.services.job_registry import (
    JobRegistry,
)

from backend.app.services import (
    job_registry as registry_module,
)


ORIGIN = "http://localhost:5173"

UNAUTHORIZED_ORIGIN = "https://unapproved.example"

SECRET = "PRIVATE_JOB_INTEGRATION_TEST"

ANALYZE_URL = "/api/v1/analyze"

JOBS_URL = "/api/v1/jobs"


# =====================================================
# TEST FIXTURES AND HELPERS
# =====================================================


@pytest.fixture
def configured_settings(monkeypatch):

    monkeypatch.setattr(
        settings,
        "INFERENCE_MODE",
        "mock",
    )

    monkeypatch.setattr(
        settings,
        "DEBUG",
        False,
    )

    monkeypatch.setattr(
        settings,
        "CORS_ALLOWED_ORIGINS",
        [ORIGIN],
    )

    monkeypatch.setattr(
        type(settings),
        "get_execution_limits",
        lambda self: None,
    )


@pytest.fixture
def runtime(configured_settings):

    application = create_app()

    with TestClient(
        application,
        raise_server_exceptions=False,
    ) as client:

        yield application, client


@pytest.fixture
def clock(monkeypatch):

    state = {"now": 1000.0}

    monkeypatch.setattr(
        registry_module,
        "monotonic",
        lambda: state["now"],
    )

    return state


def run_analysis(
    client,
    dataset_id="job-integration-test",
):

    response = client.post(
        ANALYZE_URL,
        json={
            "dataset_id": dataset_id,
            "sensor_name": "AVIRIS-NG",
            "bounding_box": [
                80.20,
                13.08,
                80.21,
                13.09,
            ],
            "crs": "EPSG:4326",
            "max_tiles": 3,
            "include_uncertainty": True,
            "async_execution": False,
        },
        headers={"Origin": ORIGIN},
    )

    assert response.status_code == 200, response.text

    return response.json()


def get_job(client, job_id, **kwargs):

    return client.get(
        f"{JOBS_URL}/{job_id}",
        **kwargs,
    )


def assert_request_id(response):

    request_id = response.headers["X-Request-ID"]

    UUID(request_id)

    return request_id


def assert_utc_timestamp(value):

    timestamp = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    assert timestamp.utcoffset() == timedelta(0)

    return timestamp


def assert_job_not_found(response):

    assert response.status_code == 404

    body = response.json()

    assert body["status"] == "error"

    assert body["code"] == "HTTP_404"

    assert body["error_code"] == "HTTP_404"

    assert body["message"] == "Not Found"

    FrontendErrorResponseSchema.model_validate(body)

    assert_utc_timestamp(body["timestamp"])

    assert_request_id(response)

    return body


# =====================================================
# 01. AUTOMATIC JOB REGISTRATION
# =====================================================


def test_successful_analysis_registers_job(runtime):

    application, client = runtime

    registry = application.state.job_registry

    assert registry.job_count == 0

    analysis = run_analysis(client)

    assert registry.job_count == 1

    assert registry.total_bytes > 0

    assert registry.get(
        analysis["job_id"]
    ) is not None


# =====================================================
# 02. JOB STATUS ENDPOINT
# =====================================================


def test_job_status_returns_http_200(runtime):

    _, client = runtime

    analysis = run_analysis(client)

    response = get_job(
        client,
        analysis["job_id"],
    )

    assert response.status_code == 200

    FrontendJobStatusSchema.model_validate(
        response.json()
    )


# =====================================================
# 03. ORIGINAL RESPONSE PRESERVATION
# =====================================================


def test_job_preserves_original_analysis_response(
    runtime,
):

    _, client = runtime

    analysis = run_analysis(client)

    response = get_job(
        client,
        analysis["job_id"],
    )

    assert response.status_code == 200

    assert response.json()["result"] == analysis


# =====================================================
# 04. JOB IDENTITY
# =====================================================


def test_job_identity_consistency(runtime):

    _, client = runtime

    analysis = run_analysis(client)

    job_id = analysis["job_id"]

    UUID(job_id)

    response = get_job(client, job_id)

    assert response.status_code == 200

    job = response.json()

    assert job["job_id"] == job_id

    assert job["result"]["job_id"] == job_id

    assert job["result"]["data"]["job_id"] == job_id


# =====================================================
# 05. COMPLETED JOB STATE
# =====================================================


def test_completed_job_status_and_progress(runtime):

    _, client = runtime

    analysis = run_analysis(client)

    response = get_job(
        client,
        analysis["job_id"],
    )

    assert response.status_code == 200

    job = response.json()

    assert job["status"] == "completed"

    assert job["progress"] == 1.0

    assert job["error"] is None


# =====================================================
# 06. TIMESTAMP CONSISTENCY
# =====================================================


def test_job_timestamps_are_utc_and_ordered(runtime):

    _, client = runtime

    analysis = run_analysis(client)

    response = get_job(
        client,
        analysis["job_id"],
    )

    assert response.status_code == 200

    job = response.json()

    created = assert_utc_timestamp(
        job["created_at"]
    )

    updated = assert_utc_timestamp(
        job["updated_at"]
    )

    result_time = assert_utc_timestamp(
        job["result"]["timestamp"]
    )

    assert created <= updated

    assert updated == result_time


# =====================================================
# 07. MOCK PROVENANCE
# =====================================================


def test_job_preserves_mock_provenance(runtime):

    _, client = runtime

    analysis = run_analysis(client)

    response = get_job(
        client,
        analysis["job_id"],
    )

    assert response.status_code == 200

    result = response.json()["result"]

    assert result["_isMock"] is True

    assert result["_isSampleFixture"] is False

    data = result["data"]

    assert data["prediction_type"] == "MOCK_ONLY"

    assert data["is_mock"] is True

    assert data["inference_status"] == "simulated"

    assert data["features"] == []

    assert data["metrics"] is None

    assert data["metadata"]["labels_confirmed"] is False


# =====================================================
# 08. REPEATED RETRIEVAL
# =====================================================


def test_repeated_job_retrieval_is_consistent(runtime):

    application, client = runtime

    analysis = run_analysis(client)

    first = get_job(
        client,
        analysis["job_id"],
    )

    second = get_job(
        client,
        analysis["job_id"],
    )

    assert first.status_code == 200

    assert second.status_code == 200

    assert first.json() == second.json()

    assert application.state.job_registry.job_count == 1


# =====================================================
# 09. MULTIPLE INDEPENDENT JOBS
# =====================================================


def test_multiple_jobs_preserve_independent_results(
    runtime,
):

    application, client = runtime

    first = run_analysis(
        client,
        "dataset-first",
    )

    second = run_analysis(
        client,
        "dataset-second",
    )

    assert first["job_id"] != second["job_id"]

    first_job = get_job(
        client,
        first["job_id"],
    )

    second_job = get_job(
        client,
        second["job_id"],
    )

    assert first_job.status_code == 200

    assert second_job.status_code == 200

    assert first_job.json()["result"] == first

    assert second_job.json()["result"] == second

    assert application.state.job_registry.job_count == 2


# =====================================================
# 10. UNKNOWN JOB
# =====================================================


def test_unknown_job_returns_structured_404(runtime):

    application, client = runtime

    response = get_job(
        client,
        "unknown-job",
    )

    assert_job_not_found(response)

    assert application.state.job_registry.job_count == 0


# =====================================================
# 11. EXPIRED JOB
# =====================================================


def test_expired_job_returns_structured_404(
    runtime,
    clock,
):

    application, client = runtime

    registry = JobRegistry(
        ttl_seconds=10,
    )

    application.state.job_registry = registry

    analysis = run_analysis(client)

    job_id = analysis["job_id"]

    assert get_job(
        client,
        job_id,
    ).status_code == 200

    clock["now"] += 10

    response = get_job(
        client,
        job_id,
    )

    assert_job_not_found(response)

    assert registry.job_count == 0

    assert registry.total_bytes == 0


# =====================================================
# 12. EVICTED JOB
# =====================================================


def test_evicted_job_returns_structured_404(runtime):

    application, client = runtime

    registry = JobRegistry(
        max_jobs=1,
    )

    application.state.job_registry = registry

    first = run_analysis(
        client,
        "first-dataset",
    )

    second = run_analysis(
        client,
        "second-dataset",
    )

    assert_job_not_found(
        get_job(
            client,
            first["job_id"],
        )
    )

    retained = get_job(
        client,
        second["job_id"],
    )

    assert retained.status_code == 200

    assert retained.json()["result"] == second

    assert registry.job_count == 1


# =====================================================
# 13. OVERSIZED RESULT RETENTION
# =====================================================


def test_oversized_result_remains_synchronous_success(
    runtime,
):

    application, client = runtime

    registry = JobRegistry(
        max_job_bytes=1,
        max_total_bytes=1,
    )

    application.state.job_registry = registry

    analysis = run_analysis(client)

    assert analysis["status"] == "success"

    assert registry.job_count == 0

    assert registry.total_bytes == 0

    assert_job_not_found(
        get_job(
            client,
            analysis["job_id"],
        )
    )


# =====================================================
# 14. INVALID ANALYSIS
# =====================================================


def test_invalid_analysis_does_not_register_job(
    runtime,
):

    application, client = runtime

    response = client.post(
        ANALYZE_URL,
        json={
            "bounding_box": [
                80,
                13,
                79,
                14,
            ],
        },
    )

    assert response.status_code == 422

    assert response.json()["error_code"] == (
        "VALIDATION_ERROR"
    )

    assert application.state.job_registry.job_count == 0


# =====================================================
# 15. UNSUPPORTED ASYNCHRONOUS EXECUTION
# =====================================================


def test_async_analysis_does_not_register_job(runtime):

    application, client = runtime

    response = client.post(
        ANALYZE_URL,
        json={
            "async_execution": True,
        },
    )

    assert response.status_code == 422

    assert response.json()["error_code"] == (
        "VALIDATION_ERROR"
    )

    assert application.state.job_registry.job_count == 0


# =====================================================
# 16. FAILED INFERENCE
# =====================================================


def test_failed_inference_does_not_register_job(
    runtime,
):

    application, client = runtime

    def failing_predictor(request):

        raise RuntimeError(SECRET)

    service = InferenceService(
        predictor=failing_predictor,
        validate_output=True,
    )

    application.dependency_overrides[
        get_inference_service
    ] = lambda: service

    response = client.post(
        ANALYZE_URL,
        json={},
    )

    assert response.status_code == 500

    assert response.json()["error_code"] == (
        "INTERNAL_SERVER_ERROR"
    )

    assert SECRET not in response.text

    assert application.state.job_registry.job_count == 0


# =====================================================
# 17. ALLOWED ORIGIN CORS
# =====================================================


def test_job_endpoint_allowed_origin_cors(runtime):

    _, client = runtime

    analysis = run_analysis(client)

    response = get_job(
        client,
        analysis["job_id"],
        headers={"Origin": ORIGIN},
    )

    assert response.status_code == 200

    assert response.headers[
        "access-control-allow-origin"
    ] == ORIGIN

    assert "x-request-id" in response.headers[
        "access-control-expose-headers"
    ].lower()

    missing = get_job(
        client,
        "unknown-job",
        headers={"Origin": ORIGIN},
    )

    assert_job_not_found(missing)

    assert missing.headers[
        "access-control-allow-origin"
    ] == ORIGIN


# =====================================================
# 18. UNAUTHORIZED ORIGIN CORS
# =====================================================


def test_job_endpoint_unauthorized_origin_cors(
    runtime,
):

    _, client = runtime

    analysis = run_analysis(client)

    response = get_job(
        client,
        analysis["job_id"],
        headers={
            "Origin": UNAUTHORIZED_ORIGIN,
        },
    )

    assert response.status_code == 200

    assert (
        "access-control-allow-origin"
        not in response.headers
    )

    preflight = client.options(
        f"{JOBS_URL}/{analysis['job_id']}",
        headers={
            "Origin": UNAUTHORIZED_ORIGIN,
            "Access-Control-Request-Method": "GET",
        },
    )

    assert preflight.status_code == 400

    assert (
        "access-control-allow-origin"
        not in preflight.headers
    )


# =====================================================
# 19. REQUEST ID PRESERVATION
# =====================================================


def test_job_requests_have_unique_request_ids(runtime):

    _, client = runtime

    analysis = run_analysis(client)

    first = get_job(
        client,
        analysis["job_id"],
    )

    second = get_job(
        client,
        analysis["job_id"],
    )

    missing = get_job(
        client,
        "unknown-job",
    )

    assert first.status_code == 200

    assert second.status_code == 200

    assert missing.status_code == 404

    identifiers = {
        assert_request_id(first),
        assert_request_id(second),
        assert_request_id(missing),
    }

    assert len(identifiers) == 3


# =====================================================
# 20. SANITIZED INTERNAL SERVER ERROR
# =====================================================


def test_job_endpoint_sanitizes_internal_errors(runtime):

    application, client = runtime

    registry = application.state.job_registry

    with patch.object(
        registry,
        "get",
        side_effect=RuntimeError(SECRET),
    ):

        response = get_job(
            client,
            "internal-error-test",
            headers={"Origin": ORIGIN},
        )

    assert response.status_code == 500

    body = response.json()

    assert body["status"] == "error"

    assert body["code"] == "INTERNAL_SERVER_ERROR"

    assert body["error_code"] == (
        "INTERNAL_SERVER_ERROR"
    )

    FrontendErrorResponseSchema.model_validate(body)

    assert_utc_timestamp(body["timestamp"])

    assert SECRET not in response.text

    assert_request_id(response)

    assert response.headers[
        "access-control-allow-origin"
    ] == ORIGIN


# =====================================================
# 21. LEGACY API COMPATIBILITY
# =====================================================


def test_legacy_endpoints_do_not_change_job_contract(
    runtime,
):

    application, client = runtime

    legacy = client.post(
        "/api/v1/predictions",
        json={},
    )

    assert legacy.status_code == 200

    assert "_isMock" not in legacy.json()

    assert application.state.job_registry.job_count == 0

    missing = client.get(
        "/unknown-legacy-route"
    )

    assert missing.status_code == 404

    body = missing.json()

    assert set(body) == {
        "status",
        "message",
        "code",
    }

    assert body["code"] == "HTTP_404"

    nested_missing = client.get(
        f"{JOBS_URL}/unknown/nested"
    )

    assert nested_missing.status_code == 404

    assert "error_code" not in nested_missing.json()


# =====================================================
# 22. OPENAPI CONTRACT
# =====================================================


def test_job_endpoint_openapi_contract(runtime):

    _, client = runtime

    response = client.get("/openapi.json")

    assert response.status_code == 200

    document = response.json()

    operation = document["paths"][
        "/api/v1/jobs/{job_id}"
    ]["get"]

    responses = operation["responses"]

    expected = {
        "200": "FrontendJobStatusSchema",
        "404": "FrontendErrorResponseSchema",
        "500": "FrontendErrorResponseSchema",
    }

    for status_code, schema_name in expected.items():

        schema = responses[status_code][
            "content"
        ]["application/json"]["schema"]

        assert schema["$ref"].endswith(
            f"/{schema_name}"
        )

    schemas = document["components"]["schemas"]

    assert "FrontendJobStatusSchema" in schemas

    assert "FrontendErrorResponseSchema" in schemas


# =====================================================
# 23. APPLICATION REGISTRY ISOLATION
# =====================================================


def test_application_instances_have_isolated_registries(
    configured_settings,
):

    first_app = create_app()

    second_app = create_app()

    with TestClient(first_app) as first_client:

        with TestClient(second_app) as second_client:

            analysis = run_analysis(first_client)

            assert (
                first_app.state.job_registry
                is not second_app.state.job_registry
            )

            assert first_app.state.job_registry.job_count == 1

            assert second_app.state.job_registry.job_count == 0

            assert_job_not_found(
                get_job(
                    second_client,
                    analysis["job_id"],
                )
            )

            assert get_job(
                first_client,
                analysis["job_id"],
            ).status_code == 200


# =====================================================
# 24. APPLICATION SHUTDOWN CLEANUP
# =====================================================


def test_shutdown_clears_registry_and_restart_is_fresh(
    configured_settings,
):

    application = create_app()

    with TestClient(application) as client:

        analysis = run_analysis(client)

        first_registry = application.state.job_registry

        assert first_registry.job_count == 1

        assert first_registry.total_bytes > 0

    assert first_registry.job_count == 0

    assert first_registry.total_bytes == 0

    assert first_registry.get(
        analysis["job_id"]
    ) is None

    with TestClient(application) as client:

        second_registry = application.state.job_registry

        assert second_registry is not first_registry

        assert second_registry.job_count == 0

        assert_job_not_found(
            get_job(
                client,
                analysis["job_id"],
            )
        )


def test_duplicate_job_returns_conflict(runtime):
    application, client = runtime

    def fixed_predictor(request):
        return {
            "job_id": "fixed-job-id",
            "prediction_type": "MOCK_ONLY",
            "is_mock": True,
            "inference_status": "simulated",
        }

    service = InferenceService(
        predictor=fixed_predictor,
        validate_output=True,
    )

    application.dependency_overrides[
        get_inference_service
    ] = lambda: service

    first = run_analysis(client, "first-dataset")

    second = client.post(
        ANALYZE_URL,
        json={"dataset_id": "second-dataset"},
        headers={"Origin": ORIGIN},
    )

    assert second.status_code == 409
    assert second.json()["error_code"] == "HTTP_409"
    assert_request_id(second)

    retained = get_job(client, first["job_id"])

    assert retained.status_code == 200
    assert retained.json()["result"] == first
    assert application.state.job_registry.job_count == 1


@pytest.mark.parametrize(
    "job_id",
    [
        "invalid%20job",
        "%40invalid",
        "x" * 201,
    ],
)
def test_malformed_job_identifier_returns_422(runtime, job_id):
    _, client = runtime

    response = get_job(
        client,
        job_id,
        headers={"Origin": ORIGIN},
    )

    assert response.status_code == 422
    assert response.json()["error_code"] == "VALIDATION_ERROR"
    assert_request_id(response)


def test_valid_unknown_job_still_returns_404(runtime):
    _, client = runtime
    assert_job_not_found(
        get_job(client, "valid-unknown-job_123")
    )
