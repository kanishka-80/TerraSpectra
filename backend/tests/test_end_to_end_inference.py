
import json
from datetime import datetime, timedelta
from uuid import UUID

import pytest

from backend.app.core.config import settings
from backend.app.main import app

from backend.app.services.inference_exceptions import (
    DataProviderError,
)

from test_real_adapter_route import (
    model_runtime,
    payload,
    endpoint,
)


SECRET = "PRIVATE_PROVIDER_TEST_INFORMATION"


def model_shaped_output(
    model,
    request,
    context,
    *,
    submitted=2,
    returned=2,
    coordinate_mode="verified",
):
    """
    Fabricated model-shaped output for isolated API tests.

    No actual model inference or real data retrieval occurs.
    """

    context.reserve_workload(
        tile_count=1,
        patch_count=submitted,
    )

    context.reserve_batch(submitted)

    predictions = []

    for index in range(returned):
        metadata = {
            "scene_id": request.scene_id,
            "tile_id": request.tile_id,
            "patch_id": f"TEST_PATCH_{index}",
            "source_id": "TEST_SOURCE",
            "source_crs": "EPSG:4326",
            "crs": "EPSG:4326",
            "row": index,
            "column": index,
            "center_coords": [
                73.5 + index * 0.01,
                18.5,
            ],
            "coordinates_verified": True,
        }

        if coordinate_mode == "unverified":
            metadata["coordinates_verified"] = False

        elif coordinate_mode == "missing":
            metadata.pop("center_coords")

        elif coordinate_mode == "invalid":
            metadata["center_coords"] = [
                200.0,
                100.0,
            ]

        elif coordinate_mode == "projected":
            metadata["crs"] = "EPSG:32643"
            metadata["source_crs"] = "EPSG:32643"
            metadata["center_coords"] = [
                500000.0,
                2050000.0,
            ]

        predictions.append({
            "sample_index": index,
            "predicted_class_id": 0,
            "predicted_class_name": "healthy",
            "logits": [1.38629436112, 0.0],
            "probabilities": {
                "healthy": 0.8,
                "stressed": 0.2,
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
        "model_name": "FABRICATED_TEST_MODEL",
        "model_version": "TEST_ONLY",
        "device": "cpu",
        "labels_confirmed": False,
        "dominant_predicted_class": "healthy",
        "class_distribution": {
            "healthy": 1.0,
            "stressed": 0.0,
        },
        "mean_confidence": 0.8,
        "mean_uncertainty": 0.2,
        "predictions": predictions,
    }


def assert_controlled_error(response):
    assert response.status_code == 503

    body = response.json()

    assert body["status"] == "error"
    assert body["code"] == "HTTP_503"
    assert "data" not in body
    assert SECRET not in response.text

    UUID(response.headers["X-Request-ID"])


def test_complete_spatial_api_pipeline(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    _, loads, executions = install(
        executor=model_shaped_output
    )

    response = client.post(endpoint, json=payload)

    assert response.status_code == 200

    body = response.json()
    data = body["data"]

    assert body["status"] == "success"
    assert body["job_id"] == data["job_id"]

    UUID(body["job_id"])
    UUID(response.headers["X-Request-ID"])

    assert data["request_context"] == payload
    assert data["metadata"]["patch_count"] == 2
    assert data["metadata"]["mapped_feature_count"] == 2
    assert data["metadata"]["unmapped_feature_count"] == 0

    assert data["metadata"]["scene_ids"] == [
        payload["scene_id"]
    ]

    assert data["metadata"]["tile_ids"] == [
        payload["tile_id"]
    ]

    assert data["metrics"]["mean_score"] == 0.8
    assert data["metadata"]["labels_confirmed"] is False

    assert len(data["features"]) == 2
    assert len(data["predictions"]) == 2

    assert data["features"][0]["geometry"] == {
        "type": "Point",
        "coordinates": [73.5, 18.5],
    }

    assert len(loads) == 1
    assert len(executions) == 1


@pytest.mark.parametrize(
    "submitted,returned",
    [
        (2, 1),
        (1, 2),
        (8, 7),
        (7, 8),
    ],
)
def test_prediction_count_mismatch(
    model_runtime,
    endpoint,
    payload,
    submitted,
    returned,
):
    client, install = model_runtime

    def executor(model, request, context):
        return model_shaped_output(
            model,
            request,
            context,
            submitted=submitted,
            returned=returned,
        )

    install(executor=executor)

    response = client.post(endpoint, json=payload)

    assert_controlled_error(response)


@pytest.mark.parametrize(
    "count",
    [1, 2, 8],
)
def test_prediction_count_matches(
    model_runtime,
    endpoint,
    payload,
    count,
):
    client, install = model_runtime

    def executor(model, request, context):
        return model_shaped_output(
            model,
            request,
            context,
            submitted=count,
            returned=count,
        )

    install(executor=executor)

    response = client.post(endpoint, json=payload)

    assert response.status_code == 200

    data = response.json()["data"]

    assert len(data["predictions"]) == count
    assert len(data["features"]) == count
    assert data["metadata"]["patch_count"] == count


@pytest.mark.parametrize(
    "coordinate_mode",
    ["unverified", "missing", "projected"],
)
def test_unmapped_spatial_features(
    model_runtime,
    endpoint,
    payload,
    coordinate_mode,
):
    client, install = model_runtime

    def executor(model, request, context):
        return model_shaped_output(
            model,
            request,
            context,
            coordinate_mode=coordinate_mode,
        )

    install(executor=executor)

    response = client.post(endpoint, json=payload)

    assert response.status_code == 200

    data = response.json()["data"]

    assert data["metadata"]["mapped_feature_count"] == 0
    assert data["metadata"]["unmapped_feature_count"] == 2

    assert all(
        feature["geometry"] is None
        for feature in data["features"]
    )


def test_invalid_geometry_rejected(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    def executor(model, request, context):
        return model_shaped_output(
            model,
            request,
            context,
            coordinate_mode="invalid",
        )

    install(executor=executor)

    response = client.post(endpoint, json=payload)

    assert_controlled_error(response)


def test_json_serialization(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    install(executor=model_shaped_output)

    response = client.post(endpoint, json=payload)

    assert response.status_code == 200

    body = response.json()

    serialized = json.dumps(
        body,
        allow_nan=False,
    )

    assert json.loads(serialized) == body

    timestamp = datetime.fromisoformat(
        body["timestamp"].replace("Z", "+00:00")
    )

    assert timestamp.utcoffset() == timedelta(0)


def test_formatted_uncertainty_disabled(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    install(executor=model_shaped_output)

    payload["include_uncertainty"] = False

    response = client.post(endpoint, json=payload)

    assert response.status_code == 200

    data = response.json()["data"]

    assert data["metrics"]["mean_uncertainty"] is None

    assert all(
        feature["properties"]["uncertainty"] is None
        for feature in data["features"]
    )


def test_provider_failure_and_recovery(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    attempts = []

    def executor(model, request, context):
        attempts.append(context.job_id)

        if len(attempts) == 1:
            raise DataProviderError(SECRET)

        return model_shaped_output(
            model,
            request,
            context,
        )

    _, loads, executions = install(
        executor=executor
    )

    first = client.post(endpoint, json=payload)

    assert_controlled_error(first)

    second = client.post(endpoint, json=payload)

    assert second.status_code == 200

    assert len(second.json()["data"]["features"]) == 2
    assert len(loads) == 1
    assert len(executions) == 2

    assert attempts[0] != attempts[1]


def test_count_failure_and_recovery(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    attempts = []

    def executor(model, request, context):
        attempts.append(context.job_id)

        return model_shaped_output(
            model,
            request,
            context,
            submitted=2,
            returned=(
                1 if len(attempts) == 1 else 2
            ),
        )

    install(executor=executor)

    first = client.post(endpoint, json=payload)

    assert_controlled_error(first)

    second = client.post(endpoint, json=payload)

    assert second.status_code == 200
    assert len(second.json()["data"]["features"]) == 2


def test_formatter_failure_and_recovery(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    contexts = []

    def executor(model, request, context):
        contexts.append(context)

        return model_shaped_output(
            model,
            request,
            context,
            coordinate_mode=(
                "invalid"
                if len(contexts) == 1
                else "verified"
            ),
        )

    install(executor=executor)

    first = client.post(endpoint, json=payload)

    assert_controlled_error(first)

    second = client.post(endpoint, json=payload)

    assert second.status_code == 200

    for context in contexts:
        with pytest.raises(RuntimeError):
            context.check_active()


def test_unique_ids_across_spatial_requests(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    _, loads, executions = install(
        executor=model_shaped_output
    )

    job_ids = set()
    request_ids = set()
    feature_ids = set()

    for _ in range(3):
        response = client.post(
            endpoint,
            json=payload,
        )

        assert response.status_code == 200

        body = response.json()

        job_ids.add(body["job_id"])

        request_ids.add(
            response.headers["X-Request-ID"]
        )

        for feature in body["data"]["features"]:
            feature_ids.add(feature["id"])

    assert len(job_ids) == 3
    assert len(request_ids) == 3
    assert len(feature_ids) == 6

    assert len(loads) == 1
    assert len(executions) == 3


def test_status_and_prediction_readiness(
    model_runtime,
    endpoint,
    payload,
):
    client, install = model_runtime

    install(executor=model_shaped_output)

    status_endpoint = (
        f"{settings.API_PREFIX}/status"
    )

    status = client.get(status_endpoint)

    assert status.status_code == 200

    assert status.json()["inference"][
        "real_inference_available"
    ] is True

    app.state.real_inference_available = False

    status = client.get(status_endpoint)

    assert status.json()["inference"][
        "real_inference_available"
    ] is False

    response = client.post(endpoint, json=payload)

    assert_controlled_error(response)

    app.state.real_inference_available = True

    response = client.post(endpoint, json=payload)

    assert response.status_code == 200
