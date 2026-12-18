import pytest

from backend.app.schemas.analysis import AnalysisRequestSchema
from backend.app.services.inference_service import (
    InferenceError,
    InferenceService,
    inference_service,
)


@pytest.fixture
def analysis_request():
    return AnalysisRequestSchema(
        dataset_id="fixture-dataset",
        scene_id="fixture-scene",
        tile_id="fixture-tile",
        max_tiles=5,
    )


@pytest.fixture
def synthetic_output():
    return {
        "job_id": "synthetic-validation-test",
        "prediction_type": "SYNTHETIC_TEST_ONLY",
        "is_mock": True,
        "inference_status": "simulated",
    }


def test_default_api_service_enables_validation():
    assert inference_service.validate_output is True


def test_valid_mock_output(analysis_request):
    result = inference_service.predict(
        analysis_request
    )

    assert result["is_mock"] is True
    assert result["prediction_type"] == "MOCK_ONLY"


def test_valid_synthetic_output(
    analysis_request,
    synthetic_output,
):
    service = InferenceService(
        predictor=lambda request: synthetic_output,
        mode="model",
        validate_output=True,
    )

    result = service.predict(analysis_request)

    assert result["is_mock"] is True

    assert result["prediction_type"] == (
        "SYNTHETIC_TEST_ONLY"
    )


@pytest.mark.parametrize(
    "missing_field",
    [
        "job_id",
        "prediction_type",
        "is_mock",
        "inference_status",
    ],
)
def test_missing_identity_fields_are_rejected(
    analysis_request,
    synthetic_output,
    missing_field,
):
    del synthetic_output[missing_field]

    service = InferenceService(
        predictor=lambda request: synthetic_output,
        mode="model",
        validate_output=True,
    )

    with pytest.raises(InferenceError):
        service.predict(analysis_request)


def test_inconsistent_provenance_is_rejected(
    analysis_request,
    synthetic_output,
):
    synthetic_output["is_mock"] = False

    service = InferenceService(
        predictor=lambda request: synthetic_output,
        mode="model",
        validate_output=True,
    )

    with pytest.raises(InferenceError):
        service.predict(analysis_request)


def test_unknown_prediction_type_is_rejected(
    analysis_request,
    synthetic_output,
):
    synthetic_output["prediction_type"] = "UNKNOWN"

    service = InferenceService(
        predictor=lambda request: synthetic_output,
        mode="model",
        validate_output=True,
    )

    with pytest.raises(InferenceError):
        service.predict(analysis_request)


@pytest.mark.parametrize(
    "invalid_value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
        object(),
    ],
)
def test_invalid_additional_metadata_is_rejected(
    analysis_request,
    synthetic_output,
    invalid_value,
):
    synthetic_output["metadata"] = {
        "invalid_value": invalid_value,
    }

    service = InferenceService(
        predictor=lambda request: synthetic_output,
        mode="model",
        validate_output=True,
    )

    with pytest.raises(InferenceError):
        service.predict(analysis_request)


def test_model_mode_rejects_mock_fallback(
    analysis_request,
    synthetic_output,
):
    synthetic_output["prediction_type"] = "MOCK_ONLY"

    service = InferenceService(
        predictor=lambda request: synthetic_output,
        mode="model",
        validate_output=True,
    )

    with pytest.raises(InferenceError):
        service.predict(analysis_request)


def test_incomplete_model_output_is_rejected(
    analysis_request,
):
    output = {
        "job_id": "incomplete-model-fixture",
        "prediction_type": "MODEL_INFERENCE",
        "is_mock": False,
        "inference_status": "completed",
    }

    service = InferenceService(
        predictor=lambda request: output,
        mode="model",
        validate_output=True,
    )

    with pytest.raises(InferenceError):
        service.predict(analysis_request)


def test_mock_mode_rejects_model_output(
    analysis_request,
):
    output = {
        "job_id": "invalid-mode-fixture",
        "prediction_type": "MODEL_INFERENCE",
        "is_mock": False,
        "inference_status": "completed",
    }

    service = InferenceService(
        predictor=lambda request: output,
        mode="mock",
        validate_output=True,
    )

    with pytest.raises(InferenceError):
        service.predict(analysis_request)


def test_validation_preserves_original_output(
    analysis_request,
    synthetic_output,
):
    original = synthetic_output.copy()

    service = InferenceService(
        predictor=lambda request: synthetic_output,
        mode="model",
        validate_output=True,
    )

    result = service.predict(analysis_request)

    assert synthetic_output == original

    assert result["request_context"] == (
        analysis_request.model_dump(mode="json")
    )

    assert "request_context" not in synthetic_output


def test_legacy_custom_predictor_remains_supported(
    analysis_request,
):
    service = InferenceService(
        predictor=lambda request: {
            "job_id": "legacy-test",
        },
    )

    result = service.predict(analysis_request)

    assert result["job_id"] == "legacy-test"