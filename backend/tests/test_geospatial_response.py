
from copy import deepcopy
from uuid import uuid4

import pytest

from backend.app.schemas.analysis import (
    AnalysisRequestSchema,
)
from backend.app.services.inference_exceptions import (
    PredictionOutputError,
)
from backend.app.services.inference_service import (
    InferenceService,
)
from backend.app.services.result_formatter import (
    format_prediction_result,
)


@pytest.fixture
def request_data():
    return AnalysisRequestSchema(
        dataset_id="TEST_DATASET",
        sensor_name="TEST_SENSOR",
        scene_id="SCENE_001",
        tile_id="TILE_001",
        bounding_box=[73.0, 18.0, 74.0, 19.0],
        include_uncertainty=True,
    )


@pytest.fixture
def model_result():
    # Fabricated model-shaped fixture for contract testing.
    # No actual ML inference is performed.

    return {
        "job_id": str(uuid4()),
        "prediction_type": "MODEL_INFERENCE",
        "is_mock": False,
        "inference_status": "completed",
        "model_name": "TEST_MODEL",
        "model_version": "TEST_VERSION",
        "device": "cpu",
        "labels_confirmed": False,
        "dominant_predicted_class": "healthy",
        "class_distribution": {
            "healthy": 1.0,
            "stressed": 0.0,
        },
        "mean_confidence": 0.8,
        "mean_uncertainty": 0.2,
        "predictions": [
            {
                "sample_index": 0,
                "predicted_class_id": 0,
                "predicted_class_name": "healthy",
                "logits": [1.38629436112, 0.0],
                "probabilities": {
                    "healthy": 0.8,
                    "stressed": 0.2,
                },
                "confidence": 0.8,
                "uncertainty": 0.2,
                "geospatial_metadata": {
                    "scene_id": "SCENE_001",
                    "tile_id": "TILE_001",
                    "patch_id": "PATCH_001",
                    "source_id": "SOURCE_001",
                    "source_crs": "EPSG:4326",
                    "crs": "EPSG:4326",
                    "center_coords": [73.5, 18.5],
                    "coordinates_verified": True,
                    "row": 4,
                    "column": 8,
                },
            }
        ],
    }


def test_verified_point_geometry(
    model_result,
    request_data,
):
    result = format_prediction_result(
        model_result,
        request_data,
    )

    feature = result["features"][0]

    assert feature["type"] == "Feature"

    assert feature["geometry"] == {
        "type": "Point",
        "coordinates": [73.5, 18.5],
    }

    assert (
        feature["properties"]["coordinate_status"]
        == "verified"
    )


def test_metadata_preservation(
    model_result,
    request_data,
):
    result = format_prediction_result(
        model_result,
        request_data,
    )

    metadata = result["metadata"]
    properties = result["features"][0]["properties"]

    assert metadata["dataset_id"] == "TEST_DATASET"
    assert metadata["sensor_name"] == "TEST_SENSOR"
    assert metadata["scene_ids"] == ["SCENE_001"]
    assert metadata["tile_ids"] == ["TILE_001"]
    assert metadata["bounding_box"] == [
        73.0, 18.0, 74.0, 19.0
    ]

    assert properties["patch_id"] == "PATCH_001"

    assert (
        properties["metadata"]["source_id"]
        == "SOURCE_001"
    )

    assert properties["metadata"]["row"] == 4
    assert properties["metadata"]["column"] == 8


def test_prediction_metrics(
    model_result,
    request_data,
):
    result = format_prediction_result(
        model_result,
        request_data,
    )

    metrics = result["metrics"]

    assert metrics["dominant_class"] == "healthy"
    assert metrics["mean_score"] == 0.8
    assert metrics["mean_uncertainty"] == 0.2

    assert (
        metrics["score_type"]
        == "softmax_probability"
    )

    assert metrics["class_distribution"] == {
        "healthy": 1.0,
        "stressed": 0.0,
    }


def test_feature_counts(
    model_result,
    request_data,
):
    result = format_prediction_result(
        model_result,
        request_data,
    )

    metadata = result["metadata"]

    assert metadata["patch_count"] == 1
    assert metadata["mapped_feature_count"] == 1
    assert metadata["unmapped_feature_count"] == 0


@pytest.mark.parametrize(
    "verification",
    [False, None, "true", 1],
)
def test_unverified_coordinates(
    model_result,
    request_data,
    verification,
):
    metadata = model_result["predictions"][0][
        "geospatial_metadata"
    ]

    metadata["coordinates_verified"] = verification

    result = format_prediction_result(
        model_result,
        request_data,
    )

    feature = result["features"][0]

    assert feature["geometry"] is None

    assert (
        feature["properties"]["coordinate_status"]
        == "unverified"
    )

    assert (
        feature["properties"]["metadata"]["center_coords"]
        is None
    )


def test_missing_coordinates(
    model_result,
    request_data,
):
    metadata = model_result["predictions"][0][
        "geospatial_metadata"
    ]

    metadata.pop("center_coords")

    result = format_prediction_result(
        model_result,
        request_data,
    )

    feature = result["features"][0]

    assert feature["geometry"] is None

    assert (
        feature["properties"]["coordinate_status"]
        == "unavailable"
    )


def test_missing_spatial_metadata(
    model_result,
    request_data,
):
    model_result["predictions"][0].pop(
        "geospatial_metadata"
    )

    result = format_prediction_result(
        model_result,
        request_data,
    )

    assert result["features"][0]["geometry"] is None

    assert (
        result["metadata"]["unmapped_feature_count"]
        == 1
    )


def test_projected_coordinates_not_mapped(
    model_result,
    request_data,
):
    metadata = model_result["predictions"][0][
        "geospatial_metadata"
    ]

    metadata["crs"] = "EPSG:32643"
    metadata["source_crs"] = "EPSG:32643"
    metadata["center_coords"] = [
        500000.0,
        2050000.0,
    ]

    result = format_prediction_result(
        model_result,
        request_data,
    )

    feature = result["features"][0]

    assert feature["geometry"] is None

    assert (
        feature["properties"]["metadata"]["source_crs"]
        == "EPSG:32643"
    )


@pytest.mark.parametrize(
    "coordinates",
    [
        [181.0, 18.0],
        [73.0, 91.0],
        [-181.0, 18.0],
        [73.0, -91.0],
        [float("nan"), 18.0],
        [73.0, float("inf")],
        [73.0],
        [73.0, 18.0, 1.0],
        ["73.0", "18.0"],
        [True, 18.0],
    ],
)
def test_invalid_verified_coordinates(
    model_result,
    request_data,
    coordinates,
):
    model_result["predictions"][0][
        "geospatial_metadata"
    ]["center_coords"] = coordinates

    with pytest.raises(PredictionOutputError):
        format_prediction_result(
            model_result,
            request_data,
        )


def test_column_alias(
    model_result,
    request_data,
):
    metadata = model_result["predictions"][0][
        "geospatial_metadata"
    ]

    metadata.pop("column")
    metadata["col"] = 8

    result = format_prediction_result(
        model_result,
        request_data,
    )

    assert (
        result["features"][0]["properties"]
        ["metadata"]["column"] == 8
    )


def test_conflicting_column_alias(
    model_result,
    request_data,
):
    model_result["predictions"][0][
        "geospatial_metadata"
    ]["col"] = 99

    with pytest.raises(PredictionOutputError):
        format_prediction_result(
            model_result,
            request_data,
        )


def test_uncertainty_disabled(
    model_result,
    request_data,
):
    request = request_data.model_copy(
        update={"include_uncertainty": False}
    )

    result = format_prediction_result(
        model_result,
        request,
    )

    assert result["metrics"]["mean_uncertainty"] is None

    assert (
        result["features"][0]["properties"]["uncertainty"]
        is None
    )


def test_original_result_unchanged(
    model_result,
    request_data,
):
    original = deepcopy(model_result)

    format_prediction_result(
        model_result,
        request_data,
    )

    assert model_result == original


def test_provisional_labels_preserved(
    model_result,
    request_data,
):
    result = format_prediction_result(
        model_result,
        request_data,
    )

    assert result["metadata"]["labels_confirmed"] is False

    assert (
        result["features"][0]["properties"]["label"]
        == "healthy"
    )


@pytest.mark.parametrize(
    "prediction_type",
    ["MOCK_ONLY", "SYNTHETIC_TEST_ONLY"],
)
def test_simulated_output_unchanged(
    request_data,
    prediction_type,
):
    result = {
        "job_id": str(uuid4()),
        "prediction_type": prediction_type,
        "is_mock": True,
        "inference_status": "simulated",
    }

    formatted = format_prediction_result(
        result,
        request_data,
    )

    assert formatted == result
    assert "features" not in formatted


def test_duplicate_sample_indices(
    model_result,
    request_data,
):
    model_result["predictions"].append(
        deepcopy(model_result["predictions"][0])
    )

    with pytest.raises(PredictionOutputError):
        format_prediction_result(
            model_result,
            request_data,
        )


def test_inference_service_integration(
    model_result,
    request_data,
):
    def predictor(request):
        return deepcopy(model_result)

    service = InferenceService(
        predictor=predictor,
        mode="model",
        validate_output=True,
    )

    result = service.predict(request_data)

    assert result["job_id"] == model_result["job_id"]
    assert "features" in result
    assert "metadata" in result
    assert "metrics" in result
    assert "predictions" in result

    assert (
        result["request_context"]["scene_id"]
        == "SCENE_001"
    )

    assert (
        result["request_context"]["tile_id"]
        == "TILE_001"
    )


def test_service_rejects_invalid_geometry(
    model_result,
    request_data,
):
    model_result["predictions"][0][
        "geospatial_metadata"
    ]["center_coords"] = [200.0, 100.0]

    def predictor(request):
        return deepcopy(model_result)

    service = InferenceService(
        predictor=predictor,
        mode="model",
        validate_output=True,
    )

    with pytest.raises(PredictionOutputError):
        service.predict(request_data)


def test_mock_service_backward_compatibility(
    request_data,
):
    service = InferenceService(
        mode="mock",
        validate_output=True,
    )

    result = service.predict(request_data)

    assert result["prediction_type"] == "MOCK_ONLY"
    assert result["is_mock"] is True
    assert "request_context" in result
    assert "features" not in result
