from copy import deepcopy
from datetime import datetime
from uuid import UUID

import pytest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app.api.v1.predictions import (
    get_inference_service,
)

from backend.app.core.config import (
    Settings,
    settings,
)

from backend.app.main import create_app

from backend.app.schemas.analysis import (
    AnalysisRequestSchema,
)

from backend.app.services.frontend_formatter import (
    format_frontend_result,
)

from backend.app.services.inference_service import (
    InferenceService,
)

from backend.app.services.inference_exceptions import (
    ExecutionLimitError,
    ExecutionTimeoutError,
    ExecutionCapacityError,
    DataProviderError,
    PredictionOutputError,
)


ORIGIN = "http://localhost:5173"

UNAUTHORIZED_ORIGIN = "https://unapproved.example"

SECRET = "PRIVATE_FRONTEND_INTEGRATION_TEST"


@pytest.fixture
def runtime(monkeypatch):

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

    application = create_app()

    with TestClient(
        application,
        raise_server_exceptions=False,
    ) as client:

        yield application, client


def assert_request_id(response):

    request_id = response.headers["X-Request-ID"]

    UUID(request_id)

    return request_id


def test_health_remains_operational(runtime):

    _, client = runtime

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"

    assert_request_id(response)


def test_legacy_status_preserved(runtime):

    _, client = runtime

    response = client.get("/api/v1/status")

    assert response.status_code == 200

    data = response.json()

    assert data["inference"]["mode"] == "mock"

    assert data["inference"]["mock_available"] is True

    assert "active_adapter" not in data


def test_frontend_system_status(runtime):

    _, client = runtime

    response = client.get("/api/v1/system/status")

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "operational"

    assert body["startup_completed"] is True

    assert body["active_adapter"] == "mock"

    assert body["_isMock"] is True

    assert body["mock_available"] is True

    assert body["analysis_available"] is True

    assert body["model_ready"] is False

    assert body["real_inference_available"] is False

    assert body["model_metadata"] is None

    assert datetime.fromisoformat(
        body["timestamp"]
    ).utcoffset().total_seconds() == 0


def test_frontend_prediction_success(runtime):

    _, client = runtime

    response = client.post(
        "/api/v1/analyze",
        json={
            "dataset_id": "test-dataset",
            "sensor_name": "AVIRIS-NG",
            "bounding_box": [
                80.20,
                13.08,
                80.21,
                13.09,
            ],
            "max_tiles": 3,
            "async_execution": False,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "success"

    assert body["_isMock"] is True

    assert body["_isSampleFixture"] is False

    data = body["data"]

    assert body["job_id"] == data["job_id"]

    UUID(body["job_id"])

    assert data["prediction_type"] == "MOCK_ONLY"

    assert data["is_mock"] is True

    assert data["inference_status"] == "simulated"

    assert data["metadata"]["dataset_id"] == (
        "test-dataset"
    )

    assert data["metadata"]["sensor"] == (
        "AVIRIS-NG"
    )

    assert data["metadata"]["crs"] == "EPSG:4326"

    assert data["features"] == []

    assert data["metrics"] is None

    assert data["artifacts"] == {}

    assert_request_id(response)


def test_legacy_prediction_preserved(runtime):

    _, client = runtime

    response = client.post(
        "/api/v1/predictions",
        json={},
    )

    assert response.status_code == 200

    data = response.json()

    assert set(data) == {
        "status",
        "timestamp",
        "job_id",
        "data",
    }

    assert data["data"]["prediction_type"] == (
        "MOCK_ONLY"
    )

    assert "_isMock" not in data


def test_default_analysis_request(runtime):

    _, client = runtime

    response = client.post(
        "/api/v1/analyze",
        json={},
    )

    assert response.status_code == 200


@pytest.mark.parametrize(
    "payload",
    [
        {"async_execution": True},
        {"async_execution": "false"},
        {"async_execution": 1},
        {"async_execution": None},
        {"max_tiles": 0},
        {"max_tiles": True},
        {"bounding_box": [80, 13, 79, 14]},
        {"crs": "EPSG:3857"},
        {"unknown_field": SECRET},
    ],
)
def test_invalid_frontend_requests(
    runtime,
    payload,
):

    _, client = runtime

    response = client.post(
        "/api/v1/analyze",
        json=payload,
        headers={"Origin": ORIGIN},
    )

    assert response.status_code == 422

    body = response.json()

    assert body["status"] == "error"

    assert body["code"] == "VALIDATION_ERROR"

    assert body["error_code"] == body["code"]

    assert isinstance(body["details"], list)

    assert "timestamp" in body

    assert SECRET not in response.text

    assert (
        response.headers[
            "access-control-allow-origin"
        ]
        == ORIGIN
    )

    assert_request_id(response)


def test_legacy_error_contract_preserved(runtime):

    _, client = runtime

    response = client.post(
        "/api/v1/predictions",
        json={"max_tiles": 0},
    )

    assert response.status_code == 422

    body = response.json()

    assert set(body) == {
        "status",
        "message",
        "code",
        "details",
    }


def test_unique_execution_identifiers(runtime):

    _, client = runtime

    first = client.post(
        "/api/v1/analyze",
        json={},
    )

    second = client.post(
        "/api/v1/analyze",
        json={},
    )

    assert first.status_code == 200
    assert second.status_code == 200

    assert (
        first.json()["job_id"]
        != second.json()["job_id"]
    )

    assert (
        assert_request_id(first)
        != assert_request_id(second)
    )


def test_model_mode_unavailable_no_mock_fallback(
    runtime,
):

    application, client = runtime

    application.state.inference_mode = "model"

    application.state.real_inference_available = False

    status = client.get(
        "/api/v1/system/status"
    ).json()

    assert status["active_adapter"] == "none"

    assert status["analysis_available"] is False

    assert status["_isMock"] is False

    response = client.post(
        "/api/v1/analyze",
        json={},
    )

    assert response.status_code == 503

    assert response.json()["error_code"] == "HTTP_503"

    assert "data" not in response.json()


@pytest.mark.parametrize(
    ("error_type", "status_code", "error_code"),
    [
        (
            ExecutionLimitError,
            422,
            "EXECUTION_LIMIT_EXCEEDED",
        ),
        (
            ExecutionTimeoutError,
            504,
            "EXECUTION_TIMEOUT",
        ),
        (
            ExecutionCapacityError,
            503,
            "EXECUTION_CAPACITY_UNAVAILABLE",
        ),
        (
            DataProviderError,
            503,
            "HTTP_503",
        ),
        (
            PredictionOutputError,
            503,
            "HTTP_503",
        ),
        (
            RuntimeError,
            500,
            "INTERNAL_SERVER_ERROR",
        ),
    ],
)
def test_frontend_error_translation(
    runtime,
    error_type,
    status_code,
    error_code,
):

    application, client = runtime

    def failing_predictor(request):
        raise error_type(SECRET)

    service = InferenceService(
        predictor=failing_predictor,
        validate_output=True,
    )

    application.dependency_overrides[
        get_inference_service
    ] = lambda: service

    response = client.post(
        "/api/v1/analyze",
        json={},
        headers={"Origin": ORIGIN},
    )

    assert response.status_code == status_code

    body = response.json()

    assert body["code"] == error_code

    assert body["error_code"] == error_code

    assert body["status"] == "error"

    assert SECRET not in response.text

    assert (
        response.headers[
            "access-control-allow-origin"
        ]
        == ORIGIN
    )

    assert_request_id(response)


def test_synthetic_provenance_preserved(runtime):

    application, client = runtime

    def synthetic_predictor(request):
        return {
            "job_id": (
                "synthetic-frontend-integration-test"
            ),
            "prediction_type": "SYNTHETIC_TEST_ONLY",
            "is_mock": True,
            "inference_status": "simulated",
        }

    service = InferenceService(
        mode="model",
        predictor=synthetic_predictor,
        validate_output=True,
    )

    application.dependency_overrides[
        get_inference_service
    ] = lambda: service

    response = client.post(
        "/api/v1/analyze",
        json={},
    )

    assert response.status_code == 200

    body = response.json()

    assert body["_isMock"] is True

    assert body["_isSampleFixture"] is True

    assert body["data"]["prediction_type"] == (
        "SYNTHETIC_TEST_ONLY"
    )

    assert body["data"]["features"] == []

    assert body["data"]["metrics"] is None


def test_allowed_cors_preflight(runtime):

    _, client = runtime

    response = client.options(
        "/api/v1/analyze",
        headers={
            "Origin": ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": (
                "content-type"
            ),
        },
    )

    assert response.status_code == 200

    assert (
        response.headers[
            "access-control-allow-origin"
        ]
        == ORIGIN
    )

    assert "POST" in response.headers[
        "access-control-allow-methods"
    ]

    assert "access-control-allow-credentials" not in (
        response.headers
    )

    assert_request_id(response)


def test_unauthorized_cors_preflight(runtime):

    _, client = runtime

    response = client.options(
        "/api/v1/analyze",
        headers={
            "Origin": UNAUTHORIZED_ORIGIN,
            "Access-Control-Request-Method": "POST",
        },
    )

    assert response.status_code == 400

    assert (
        "access-control-allow-origin"
        not in response.headers
    )


def test_cors_rejects_unsupported_method(runtime):

    _, client = runtime

    response = client.options(
        "/api/v1/analyze",
        headers={
            "Origin": ORIGIN,
            "Access-Control-Request-Method": "DELETE",
        },
    )

    assert response.status_code == 400


def test_cors_exposes_request_id(runtime):

    _, client = runtime

    response = client.post(
        "/api/v1/analyze",
        json={},
        headers={"Origin": ORIGIN},
    )

    assert response.status_code == 200

    assert (
        response.headers[
            "access-control-allow-origin"
        ]
        == ORIGIN
    )

    assert "x-request-id" in response.headers[
        "access-control-expose-headers"
    ].lower()

    assert_request_id(response)


def test_unauthorized_origin_not_granted_cors(runtime):

    _, client = runtime

    response = client.get(
        "/api/v1/system/status",
        headers={
            "Origin": UNAUTHORIZED_ORIGIN,
        },
    )

    assert (
        "access-control-allow-origin"
        not in response.headers
    )


@pytest.mark.parametrize(
    "origin",
    [
        "*",
        "null",
        "ftp://example.com",
        "https://example.com/path",
        "https://user@example.com",
        "https://example.com?x=1",
        "https://example.com#fragment",
        "http://localhost:99999",
        " https://example.com",
    ],
)
def test_invalid_cors_configuration(origin):

    with pytest.raises(ValidationError):

        Settings(
            _env_file=None,
            CORS_ALLOWED_ORIGINS=[origin],
        )


def test_explicit_cors_configuration():

    configured = Settings(
        _env_file=None,
        CORS_ALLOWED_ORIGINS=[
            ORIGIN,
            ORIGIN,
            "https://frontend.example",
        ],
    )

    assert configured.CORS_ALLOWED_ORIGINS == [
        ORIGIN,
        "https://frontend.example",
    ]


def test_unconfigured_cors_defaults_to_empty(
    monkeypatch,
):

    monkeypatch.delenv(
        "CORS_ALLOWED_ORIGINS",
        raising=False,
    )

    configured = Settings(
        _env_file=None
    )

    assert configured.CORS_ALLOWED_ORIGINS == []


def test_frontend_openapi_routes(runtime):

    _, client = runtime

    response = client.get("/openapi.json")

    assert response.status_code == 200

    paths = response.json()["paths"]

    assert "post" in paths["/api/v1/analyze"]

    assert "get" in paths[
        "/api/v1/system/status"
    ]

    assert "post" in paths[
        "/api/v1/predictions"
    ]

    assert "get" in paths["/api/v1/status"]


def test_mock_formatter_does_not_invent_features():

    request = AnalysisRequestSchema()

    source = {
        "job_id": "mock-job",
        "prediction_type": "MOCK_ONLY",
        "is_mock": True,
        "inference_status": "simulated",
        "features": [{"fake": True}],
        "metrics": {"fake": True},
    }

    original = deepcopy(source)

    result = format_frontend_result(
        source,
        request,
    )

    assert source == original

    assert result["features"] == []

    assert result["metrics"] is None

    assert result["metadata"]["labels_confirmed"] is False


@pytest.fixture
def spatial_contract_fixture():
    """
    Constructed response-formatting fixture only.

    This does not execute or verify a trained model.
    """

    return {
        "job_id": "formatting-test-job",
        "prediction_type": "MODEL_INFERENCE",
        "is_mock": False,
        "inference_status": "completed",
        "metadata": {
            "dataset_id": "test-dataset",
            "sensor_name": "AVIRIS-NG",
            "model_name": "contract-test-fixture",
            "model_version": "fixture-v1",
            "is_mock": False,
            "labels_confirmed": False,
            "patch_count": 1,
            "mapped_feature_count": 0,
            "unmapped_feature_count": 1,
        },
        "metrics": {
            "dominant_class": "healthy",
            "class_distribution": {
                "healthy": 1.0,
            },
            "mean_score": 0.8,
            "mean_uncertainty": 0.2,
        },
        "features": [
            {
                "id": "test-feature-1",
                "geometry": None,
                "properties": {
                    "sample_index": 0,
                    "class_id": 0,
                    "label": "healthy",
                    "score": 0.8,
                    "scores": {
                        "healthy": 0.8,
                        "stressed": 0.2,
                    },
                    "uncertainty": 0.2,
                    "metadata": {},
                    "is_mock": False,
                    "coordinate_status": "unavailable",
                },
            }
        ],
    }


def test_spatial_frontend_compatibility(
    spatial_contract_fixture,
):

    source = spatial_contract_fixture

    original = deepcopy(source)

    result = format_frontend_result(
        source,
        AnalysisRequestSchema(),
    )

    assert source == original

    assert result["metadata"]["sensor"] == "AVIRIS-NG"

    assert result["metrics"]["score_type"] == (
        "softmax_score"
    )

    feature = result["features"][0]

    assert feature["properties"]["class"] == "healthy"

    assert feature["properties"]["score"] == 0.8

    assert feature["properties"]["_isMock"] is False

    assert feature["geometry"] is None


def test_uncertainty_preference_preserved(
    spatial_contract_fixture,
):

    result = format_frontend_result(
        spatial_contract_fixture,
        AnalysisRequestSchema(
            include_uncertainty=False,
        ),
    )

    assert result["metrics"]["mean_uncertainty"] is None

    assert (
        result["features"][0]["properties"]["uncertainty"]
        is None
    )


def test_invalid_spatial_output_rejected(
    spatial_contract_fixture,
):

    del spatial_contract_fixture["features"]

    with pytest.raises(PredictionOutputError):

        format_frontend_result(
            spatial_contract_fixture,
            AnalysisRequestSchema(),
        )
