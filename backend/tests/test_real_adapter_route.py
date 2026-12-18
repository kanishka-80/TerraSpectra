from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import settings
from backend.app.main import app
from backend.app.schemas.analysis import AnalysisRequestSchema
from backend.app.schemas.execution import ExecutionLimitsSchema
from backend.app.services.inference_exceptions import (
    DataProviderError,
)
from backend.app.services.mock_inference import (
    generate_mock_prediction,
)
from backend.app.services.model_adapter import ModelAdapter


class SyntheticMLException(Exception):
    """Test-only ML execution exception."""


SECRET = "SENSITIVE_INTEGRATION_TEST_INFORMATION"


def synthetic_prediction(model, request, context):
    context.reserve_workload(
        tile_count=1,
        patch_count=8,
    )

    context.reserve_batch(8)

    return {
        "job_id": str(context.job_id),
        "prediction_type": "SYNTHETIC_TEST_ONLY",
        "is_mock": True,
        "inference_status": "simulated",
    }


@pytest.fixture
def payload():
    return {
        "dataset_id": "synthetic-dataset",
        "sensor_name": "synthetic-sensor",
        "scene_id": "synthetic-scene",
        "tile_id": "synthetic-tile",
        "bounding_box": [73.0, 18.0, 74.0, 19.0],
        "crs": "EPSG:4326",
        "max_tiles": 5,
        "include_uncertainty": True,
    }


@pytest.fixture
def endpoint():
    return f"{settings.API_PREFIX}/predictions"


@pytest.fixture
def model_runtime(monkeypatch, tmp_path):

    monkeypatch.setattr(
        app,
        "state",
        type(app.state)(),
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

    limits = ExecutionLimitsSchema(
        max_tiles=10,
        max_total_patches=32,
        max_batch_size=8,
        max_concurrent_executions=1,
        timeout_seconds=10.0,
    )

    monkeypatch.setattr(
        type(settings),
        "get_execution_limits",
        lambda self: limits,
    )

    artifact = tmp_path / "synthetic_model.txt"

    artifact.write_text(
        "Synthetic test artifact only",
        encoding="utf-8",
    )

    adapters = []

    with TestClient(
        app,
        raise_server_exceptions=False,
    ) as client:

        original_adapter = app.state.model_adapter

        def install_adapter(
            executor=synthetic_prediction,
        ):
            load_calls = []
            execution_calls = []
            loaded_model = object()

            def loader(path, device):
                load_calls.append((path, device))
                return loaded_model

            def tracked_executor(model, request, context):
                assert model is loaded_model

                execution_calls.append(request)

                return executor(model, request, context)

            adapter = ModelAdapter(
                artifact_path=str(artifact),
                device="cpu",
                loader=loader,
                bounded_executor=(
                    tracked_executor
                    if executor is not None
                    else None
                ),
                expected_execution_errors=(
                    SyntheticMLException,
                ),
            )

            adapters.append(adapter)

            assert adapter.initialize() is True

            app.state.model_adapter = adapter

            # Test-only authorization override.
            app.state.real_inference_available = True

            return adapter, load_calls, execution_calls

        try:
            yield client, install_adapter

        finally:
            app.state.real_inference_available = False

            for adapter in adapters:
                adapter.shutdown()

            app.state.model_adapter = original_adapter


def assert_error_response(
    response,
    expected_status,
    expected_code,
):
    assert response.status_code == expected_status

    body = response.json()

    assert body["status"] == "error"
    assert body["code"] == expected_code
    assert "data" not in body
    assert SECRET not in response.text

    assert response.headers.get("X-Request-ID")


def test_successful_synthetic_prediction(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    _, _, calls = install()

    response = client.post(
        endpoint,
        json=payload,
    )

    assert response.status_code == 200

    data = response.json()["data"]

    assert data["is_mock"] is True

    assert data["prediction_type"] == (
        "SYNTHETIC_TEST_ONLY"
    )

    assert data["inference_status"] == "simulated"
    assert len(calls) == 1


def test_complete_request_context_preserved(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    _, _, calls = install()

    response = client.post(
        endpoint,
        json=payload,
    )

    assert response.status_code == 200

    assert isinstance(
        calls[0],
        AnalysisRequestSchema,
    )

    assert calls[0].model_dump(
        mode="json"
    ) == payload

    assert response.json()["data"][
        "request_context"
    ] == payload


def test_response_envelope_and_utc_timestamp(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    install()

    response = client.post(
        endpoint,
        json=payload,
    )

    assert response.status_code == 200

    body = response.json()

    assert set(body) == {
        "status",
        "timestamp",
        "job_id",
        "data",
    }

    assert body["status"] == "success"

    assert body["job_id"] == body["data"]["job_id"]

    timestamp = datetime.fromisoformat(
        body["timestamp"].replace("Z", "+00:00")
    )

    assert timestamp.utcoffset() == timedelta(0)

    assert response.headers.get("X-Request-ID")


def test_unique_request_and_job_ids(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    install()

    first = client.post(endpoint, json=payload)
    second = client.post(endpoint, json=payload)

    assert first.status_code == 200
    assert second.status_code == 200

    assert first.headers["X-Request-ID"] != (
        second.headers["X-Request-ID"]
    )

    assert first.json()["job_id"] != (
        second.json()["job_id"]
    )


def test_disabled_authorization_rejects_prediction(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    _, _, calls = install()

    app.state.real_inference_available = False

    response = client.post(
        endpoint,
        json=payload,
    )

    assert_error_response(
        response, 503, "HTTP_503"
    )

    assert calls == []


def test_shutdown_adapter_rejects_prediction(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    adapter, _, calls = install()

    adapter.shutdown()

    response = client.post(
        endpoint,
        json=payload,
    )

    assert_error_response(
        response, 503, "HTTP_503"
    )

    assert calls == []


def test_missing_executor_rejects_prediction(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    adapter, _, calls = install(
        executor=None,
    )

    assert adapter.is_ready() is True
    assert adapter.can_predict_bounded() is False

    response = client.post(
        endpoint,
        json=payload,
    )

    assert_error_response(
        response, 503, "HTTP_503"
    )

    assert calls == []


@pytest.mark.parametrize(
    "error_type, expected_status, expected_code",
    [
        (
            SyntheticMLException,
            503,
            "HTTP_503",
        ),
        (
            DataProviderError,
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
def test_executor_exception_response(
    model_runtime,
    endpoint,
    payload,
    error_type,
    expected_status,
    expected_code,
):
    client, install = model_runtime

    def failing_executor(model, request, context):
        raise error_type(SECRET)

    _, _, calls = install(
        executor=failing_executor,
    )

    response = client.post(
        endpoint,
        json=payload,
    )

    assert_error_response(
        response,
        expected_status,
        expected_code,
    )

    assert len(calls) == 1

    assert client.get("/health").status_code == 200


def test_invalid_executor_output_rejected(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    _, _, calls = install(
        executor=lambda model, request, context: None,
    )

    response = client.post(
        endpoint,
        json=payload,
    )

    assert_error_response(
        response, 503, "HTTP_503"
    )

    assert len(calls) == 1


def test_incomplete_prediction_schema_rejected(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    install(
        executor=lambda model, request, context: {
            "job_id": str(context.job_id),
        },
    )

    response = client.post(
        endpoint,
        json=payload,
    )

    assert_error_response(
        response, 503, "HTTP_503"
    )


def test_invalid_nested_metadata_rejected(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    def executor(model, request, context):
        output = synthetic_prediction(
            model, request, context
        )

        output["metadata"] = {
            "invalid_value": float("nan"),
        }

        return output

    install(executor=executor)

    response = client.post(
        endpoint,
        json=payload,
    )

    assert_error_response(
        response, 503, "HTTP_503"
    )


def test_mock_fallback_rejected(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    _, _, calls = install(
        executor=lambda model, request, context: {
            **generate_mock_prediction(request),
            "job_id": str(context.job_id),
        },
    )

    response = client.post(
        endpoint,
        json=payload,
    )

    assert_error_response(
        response, 503, "HTTP_503"
    )

    assert len(calls) == 1


def test_invalid_request_does_not_execute_model(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    _, _, calls = install()

    payload["max_tiles"] = 0

    response = client.post(
        endpoint,
        json=payload,
    )

    assert_error_response(
        response, 422, "VALIDATION_ERROR"
    )

    assert calls == []


def test_recovery_after_execution_failure(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    attempts = []

    def executor(model, request, context):
        attempts.append(request)

        if len(attempts) == 1:
            raise SyntheticMLException(SECRET)

        return synthetic_prediction(
            model, request, context
        )

    _, load_calls, execution_calls = install(
        executor=executor,
    )

    first = client.post(
        endpoint,
        json=payload,
    )

    assert_error_response(
        first, 503, "HTTP_503"
    )

    second = client.post(
        endpoint,
        json=payload,
    )

    assert second.status_code == 200

    assert second.json()["data"]["is_mock"] is True

    assert len(load_calls) == 1
    assert len(execution_calls) == 2


def test_model_loaded_once_across_requests(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    _, load_calls, execution_calls = install()

    for _ in range(3):
        response = client.post(
            endpoint,
            json=payload,
        )

        assert response.status_code == 200

    assert len(load_calls) == 1
    assert len(execution_calls) == 3


def test_default_mock_mode_remains_operational(
    monkeypatch,
    endpoint,
    payload,
):
    monkeypatch.setattr(
        app,
        "state",
        type(app.state)(),
    )

    monkeypatch.setattr(
        settings,
        "INFERENCE_MODE",
        "mock",
    )

    with TestClient(app) as client:

        response = client.post(
            endpoint,
            json=payload,
        )

        assert response.status_code == 200

        data = response.json()["data"]

        assert data["is_mock"] is True
        assert data["prediction_type"] == "MOCK_ONLY"
        assert data["inference_status"] == "simulated"

        assert app.state.real_inference_available is False