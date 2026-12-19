from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest

from fastapi.testclient import TestClient

from backend.app.core.config import settings
from backend.app.core import limits as clock_module
from backend.app.main import create_app

from backend.app.schemas.execution import ExecutionLimitsSchema

from backend.app.services.model_adapter import ModelAdapter

from backend.app.services.inference_exceptions import (
    DataProviderError,
    ModelExecutionError,
)


ORIGIN = "http://localhost:5173"
SECRET = "PRIVATE_DAY5_EXECUTION_DETAILS"

ANALYZE = "/api/v1/analyze"
PREDICT = "/api/v1/predictions"

PAYLOAD = {
    "dataset_id": "day5-test-dataset",
    "sensor_name": "TEST_SENSOR",
    "scene_id": "fixture-scene",
    "tile_id": "fixture-tile",
    "bounding_box": [80.2, 13.08, 80.21, 13.09],
    "max_tiles": 2,
    "include_uncertainty": True,
}


@pytest.fixture
def configured(monkeypatch):

    monkeypatch.setattr(settings, "APP_ENV", "development")
    monkeypatch.setattr(settings, "DEBUG", False)
    monkeypatch.setattr(settings, "INFERENCE_MODE", "model")
    monkeypatch.setattr(settings, "MODEL_ARTIFACT_PATH", None)
    monkeypatch.setattr(settings, "CORS_ALLOWED_ORIGINS", [ORIGIN])
    monkeypatch.setattr(settings, "MAX_ACTIVE_ANALYSES", 4)

    limits = ExecutionLimitsSchema(
        max_tiles=2,
        max_total_patches=4,
        max_batch_size=2,
        max_concurrent_executions=1,
        timeout_seconds=10.0,
    )

    monkeypatch.setattr(
        type(settings),
        "get_execution_limits",
        lambda self: limits,
    )

    return monkeypatch


def synthetic_execution(model, request, context):

    context.reserve_workload(
        tile_count=1,
        patch_count=2,
    )

    context.reserve_batch(2)

    return {
        "job_id": str(context.job_id),
        "prediction_type": "SYNTHETIC_TEST_ONLY",
        "is_mock": True,
        "inference_status": "simulated",
    }


@pytest.fixture
def synthetic_runtime(configured, tmp_path):

    artifact = tmp_path / "synthetic_fixture.txt"

    artifact.write_text(
        "Synthetic test fixture only.",
        encoding="utf-8",
    )

    state = {
        "executor": synthetic_execution,
        "contexts": [],
    }

    def dispatch(model, request, context):

        state["contexts"].append(context)

        return state["executor"](
            model,
            request,
            context,
        )

    app = create_app()

    with TestClient(
        app,
        raise_server_exceptions=False,
    ) as client:

        adapter = ModelAdapter(
            artifact_path=str(artifact),
            loader=lambda path, device: object(),
            bounded_executor=dispatch,
        )

        assert adapter.initialize() is True

        # Test-only authorization. No trained model is loaded.
        app.state.model_adapter = adapter
        app.state.real_inference_available = True

        try:
            yield app, client, state
        finally:
            adapter.shutdown()


def test_complete_mock_frontend_journey(configured):

    configured.setattr(
        settings,
        "INFERENCE_MODE",
        "mock",
    )

    app = create_app()

    with TestClient(app) as client:

        assert client.get("/health").status_code == 200

        status = client.get(
            "/api/v1/system/status"
        ).json()

        assert status["active_adapter"] == "mock"
        assert status["real_inference_available"] is False

        response = client.post(
            ANALYZE,
            json=PAYLOAD,
        )

        assert response.status_code == 200

        body = response.json()

        assert body["_isMock"] is True
        assert body["data"]["features"] == []
        assert body["data"]["metrics"] is None

        job = client.get(
            f"/api/v1/jobs/{body['job_id']}"
        ).json()

        assert job["status"] == "completed"
        assert job["result"] == body

        legacy = client.post(
            PREDICT,
            json=PAYLOAD,
        )

        assert legacy.status_code == 200
        assert legacy.json()["job_id"] != body["job_id"]

        assert app.state.job_registry.job_count == 1


def test_unavailable_model_never_falls_back(configured):

    app = create_app()

    with TestClient(
        app,
        raise_server_exceptions=False,
    ) as client:

        status = client.get(
            "/api/v1/system/status"
        ).json()

        assert status["model_ready"] is False
        assert status["mock_available"] is False
        assert status["real_inference_available"] is False

        for endpoint in (ANALYZE, PREDICT):

            response = client.post(
                endpoint,
                json=PAYLOAD,
            )

            assert response.status_code == 503

        assert app.state.job_registry.job_count == 0


def test_synthetic_bounded_full_journey(synthetic_runtime):

    app, client, state = synthetic_runtime

    response = client.post(
        ANALYZE,
        json=PAYLOAD,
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

    assert (
        body["data"]["request_context"]["bounding_box"]
        == PAYLOAD["bounding_box"]
    )

    retained = client.get(
        f"/api/v1/jobs/{body['job_id']}"
    )

    assert retained.status_code == 200
    assert retained.json()["result"] == body

    context = state["contexts"][0]

    assert context.workload.tile_count == 1
    assert context.workload.patch_count == 2
    assert context.batch_count == 1

    with pytest.raises(RuntimeError):
        context.check_active()

    assert app.state.analysis_admission.active_count == 0


def spatial_fixture_execution(model, request, context):

    # Model-shaped test data; not actual trained inference.
    context.reserve_workload(
        tile_count=1,
        patch_count=2,
    )

    context.reserve_batch(2)

    predictions = []

    for index in range(2):

        metadata = {
            "scene_id": "fixture-scene",
            "tile_id": "fixture-tile",
            "patch_id": f"fixture-patch-{index}",
            "row": index,
            "column": 1,
            "spatial_resolution_m": 5.0,
        }

        if index == 0:

            metadata.update({
                "crs": "EPSG:4326",
                "center_coords": [80.2, 13.08],
                "coordinates_verified": True,
            })

        else:

            metadata.update({
                "crs": "EPSG:32644",
                "center_coords": [400000.0, 1400000.0],
                "coordinates_verified": False,
            })

        predictions.append({
            "sample_index": index,
            "predicted_class_id": 0,
            "predicted_class_name": "fixture-class-a",
            "logits": [1.0, 0.0],
            "probabilities": {
                "fixture-class-a": 0.8,
                "fixture-class-b": 0.2,
            },
            "confidence": 0.8,
            "uncertainty": 0.2,
            "geospatial_metadata": metadata,
        })

    return {
        "job_id": str(context.job_id),
        "prediction_type": "MODEL_INFERENCE",
        "is_mock": False,
        "inference_status": "completed",
        "model_name": "CONTRACT_TEST_FIXTURE",
        "model_version": "test-only",
        "labels_confirmed": False,
        "device": "cpu",
        "dominant_predicted_class": "fixture-class-a",
        "class_distribution": {
            "fixture-class-a": 1.0
        },
        "mean_confidence": 0.8,
        "mean_uncertainty": 0.2,
        "predictions": predictions,
    }


@pytest.mark.parametrize(
    "include_uncertainty",
    [True, False],
)
def test_spatial_contract_full_pipeline(
    synthetic_runtime,
    include_uncertainty,
):

    _, client, state = synthetic_runtime

    state["executor"] = spatial_fixture_execution

    response = client.post(
        ANALYZE,
        json={
            **PAYLOAD,
            "include_uncertainty": include_uncertainty,
        },
    )

    assert response.status_code == 200, response.text

    result = response.json()["data"]

    assert result["metadata"]["patch_count"] == 2
    assert result["metadata"]["mapped_feature_count"] == 1
    assert result["metadata"]["unmapped_feature_count"] == 1
    assert result["metadata"]["labels_confirmed"] is False

    first, second = result["features"]

    assert first["geometry"]["coordinates"] == [
        80.2, 13.08
    ]

    assert second["geometry"] is None

    assert (
        second["properties"]["metadata"]["source_crs"]
        == "EPSG:32644"
    )

    assert (
        first["properties"]["coordinate_status"]
        == "verified"
    )

    assert (
        second["properties"]["coordinate_status"]
        == "unverified"
    )

    assert result["metrics"]["score_type"] == "softmax_score"

    expected_uncertainty = (
        0.2 if include_uncertainty else None
    )

    assert (
        result["metrics"]["mean_uncertainty"]
        == expected_uncertainty
    )

    assert (
        first["properties"]["uncertainty"]
        == expected_uncertainty
    )


@pytest.mark.parametrize(
    "failure,expected_status,expected_code",
    [
        ("provider", 503, "HTTP_503"),
        ("model", 503, "HTTP_503"),
        ("timeout", 504, "EXECUTION_TIMEOUT"),
        ("resource", 422, "EXECUTION_LIMIT_EXCEEDED"),
        ("batch", 422, "EXECUTION_LIMIT_EXCEEDED"),
        ("identity", 503, "HTTP_503"),
        ("geometry", 503, "HTTP_503"),
        ("unexpected", 500, "INTERNAL_SERVER_ERROR"),
    ],
)
def test_execution_failure_and_recovery(
    synthetic_runtime,
    monkeypatch,
    failure,
    expected_status,
    expected_code,
):

    app, client, state = synthetic_runtime

    clock = {"now": 100.0}

    monkeypatch.setattr(
        clock_module,
        "monotonic",
        lambda: clock["now"],
    )

    def fail(model, request, context):

        if failure == "provider":
            raise DataProviderError(SECRET)

        if failure == "model":
            raise ModelExecutionError(SECRET)

        if failure == "unexpected":
            raise RuntimeError(SECRET)

        if failure == "resource":

            context.reserve_workload(
                tile_count=3,
                patch_count=2,
            )

        if failure == "batch":

            context.reserve_workload(
                tile_count=1,
                patch_count=3,
            )

            context.reserve_batch(3)

        if failure == "geometry":

            result = spatial_fixture_execution(
                model, request, context
            )

            result["predictions"][0][
                "geospatial_metadata"
            ]["center_coords"] = [500.0, 13.08]

            return result

        result = synthetic_execution(
            model, request, context
        )

        if failure == "timeout":
            clock["now"] += 11.0

        if failure == "identity":
            result["job_id"] = "wrong-job-id"

        return result

    state["executor"] = fail

    response = client.post(
        ANALYZE,
        json=PAYLOAD,
        headers={"Origin": ORIGIN},
    )

    assert response.status_code == expected_status

    assert response.json()["error_code"] == expected_code

    assert SECRET not in response.text
    assert response.headers["X-Request-ID"]

    assert app.state.job_registry.job_count == 0

    assert app.state.analysis_admission.active_count == 0

    with pytest.raises(RuntimeError):
        state["contexts"][-1].check_active()

    state["executor"] = synthetic_execution

    recovery = client.post(
        ANALYZE,
        json=PAYLOAD,
    )

    assert recovery.status_code == 200
    assert recovery.json()["_isSampleFixture"] is True

    assert app.state.job_registry.job_count == 1


def test_bounded_capacity_failure_and_recovery(
    synthetic_runtime,
):

    app, client, state = synthetic_runtime

    entered = Event()
    release = Event()

    def blocking(model, request, context):

        entered.set()

        if not release.wait(timeout=5):
            raise RuntimeError("Test synchronization failed.")

        return synthetic_execution(
            model, request, context
        )

    state["executor"] = blocking

    with ThreadPoolExecutor(max_workers=2) as pool:

        first = pool.submit(
            client.post,
            ANALYZE,
            json=PAYLOAD,
        )

        try:

            assert entered.wait(timeout=3)

            duplicate = client.post(
                ANALYZE,
                json=PAYLOAD,
            )

            assert duplicate.status_code == 409

            other = {
                **PAYLOAD,
                "dataset_id": "different-workload",
            }

            capacity = client.post(
                ANALYZE,
                json=other,
            )

            assert capacity.status_code == 503

            assert capacity.json()["error_code"] == (
                "EXECUTION_CAPACITY_UNAVAILABLE"
            )

        finally:
            release.set()

        assert first.result(timeout=10).status_code == 200

    state["executor"] = synthetic_execution

    assert client.post(
        ANALYZE,
        json=other,
    ).status_code == 200

    assert app.state.analysis_admission.active_count == 0


def test_invalid_request_never_reaches_executor(
    synthetic_runtime,
):

    app, client, state = synthetic_runtime

    response = client.post(
        ANALYZE,
        json={
            **PAYLOAD,
            "bounding_box": [80.21, 13.09, 80.2, 13.08],
        },
    )

    assert response.status_code == 422
    assert state["contexts"] == []
    assert app.state.job_registry.job_count == 0


def test_missing_real_execution_authorization(
    synthetic_runtime,
):

    app, client, state = synthetic_runtime

    app.state.real_inference_available = False

    status = client.get(
        "/api/v1/system/status"
    ).json()

    assert status["real_inference_available"] is False
    assert status["analysis_available"] is False

    response = client.post(
        ANALYZE,
        json=PAYLOAD,
    )

    assert response.status_code == 503

    assert state["contexts"] == []
    assert app.state.job_registry.job_count == 0
