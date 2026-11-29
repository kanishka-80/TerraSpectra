from copy import deepcopy

import pytest
from pydantic import ValidationError

from backend.app.schemas.prediction import (
    ModelPredictionOutputSchema,
    PredictionIdentitySchema,
    SamplePredictionSchema,
)


@pytest.fixture
def sample_prediction():
    return {
        "sample_index": 0,
        "predicted_class_id": 0,
        "predicted_class_name": "fixture_class_a",
        "logits": [1.38629436, 0.0],
        "probabilities": {
            "fixture_class_a": 0.8,
            "fixture_class_b": 0.2,
        },
        "confidence": 0.8,
        "uncertainty": 0.3,
    }


@pytest.fixture
def model_output(sample_prediction):
    return {
        "job_id": "schema-test-fixture",
        "prediction_type": "MODEL_INFERENCE",
        "is_mock": False,
        "inference_status": "completed",
        "model_name": "fixture-model",
        "model_version": "fixture-version",
        "dominant_predicted_class": "fixture_class_a",
        "class_distribution": {
            "fixture_class_a": 1.0,
            "fixture_class_b": 0.0,
        },
        "mean_confidence": 0.8,
        "mean_uncertainty": 0.3,
        "predictions": [sample_prediction],
    }


def test_valid_mock_identity():
    result = PredictionIdentitySchema.model_validate(
        {
            "job_id": "mock-job",
            "prediction_type": "MOCK_ONLY",
            "is_mock": True,
            "inference_status": "simulated",
        }
    )

    assert result.is_mock is True


def test_valid_synthetic_identity():
    result = PredictionIdentitySchema.model_validate(
        {
            "job_id": "synthetic-job",
            "prediction_type": "SYNTHETIC_TEST_ONLY",
            "is_mock": True,
            "inference_status": "simulated",
        }
    )

    assert result.is_mock is True


def test_mock_cannot_claim_real_inference():
    with pytest.raises(ValidationError):
        PredictionIdentitySchema.model_validate(
            {
                "job_id": "invalid-job",
                "prediction_type": "MOCK_ONLY",
                "is_mock": False,
                "inference_status": "simulated",
            }
        )


def test_empty_job_id_is_rejected():
    with pytest.raises(ValidationError):
        PredictionIdentitySchema.model_validate(
            {
                "job_id": " ",
                "prediction_type": "MOCK_ONLY",
                "is_mock": True,
                "inference_status": "simulated",
            }
        )


def test_valid_sample_prediction(sample_prediction):
    result = SamplePredictionSchema.model_validate(
        sample_prediction
    )

    assert result.confidence == 0.8


@pytest.mark.parametrize(
    "invalid_confidence",
    [
        -0.1,
        1.1,
        float("nan"),
        float("inf"),
        float("-inf"),
        "0.8",
    ],
)
def test_invalid_confidence_is_rejected(
    sample_prediction,
    invalid_confidence,
):
    sample_prediction["confidence"] = invalid_confidence

    with pytest.raises(ValidationError):
        SamplePredictionSchema.model_validate(
            sample_prediction
        )


def test_invalid_probability_sum(sample_prediction):
    sample_prediction["probabilities"] = {
        "fixture_class_a": 0.8,
        "fixture_class_b": 0.5,
    }

    with pytest.raises(ValidationError):
        SamplePredictionSchema.model_validate(
            sample_prediction
        )


def test_nonfinite_logits_are_rejected(
    sample_prediction,
):
    sample_prediction["logits"] = [
        float("nan"),
        0.0,
    ]

    with pytest.raises(ValidationError):
        SamplePredictionSchema.model_validate(
            sample_prediction
        )


def test_invalid_class_id(sample_prediction):
    sample_prediction["predicted_class_id"] = -1

    with pytest.raises(ValidationError):
        SamplePredictionSchema.model_validate(
            sample_prediction
        )


def test_confidence_mismatch(sample_prediction):
    sample_prediction["confidence"] = 0.6

    with pytest.raises(ValidationError):
        SamplePredictionSchema.model_validate(
            sample_prediction
        )


def test_invalid_output_dimensions(sample_prediction):
    sample_prediction["logits"] = [1.0]

    with pytest.raises(ValidationError):
        SamplePredictionSchema.model_validate(
            sample_prediction
        )


def test_valid_model_output(model_output):
    result = ModelPredictionOutputSchema.model_validate(
        model_output
    )

    assert len(result.predictions) == 1


def test_missing_model_version(model_output):
    del model_output["model_version"]

    with pytest.raises(ValidationError):
        ModelPredictionOutputSchema.model_validate(
            model_output
        )


def test_empty_predictions(model_output):
    model_output["predictions"] = []

    with pytest.raises(ValidationError):
        ModelPredictionOutputSchema.model_validate(
            model_output
        )


def test_duplicate_sample_indices(model_output):
    duplicate = deepcopy(
        model_output["predictions"][0]
    )

    model_output["predictions"].append(duplicate)

    with pytest.raises(ValidationError):
        ModelPredictionOutputSchema.model_validate(
            model_output
        )


def test_invalid_class_distribution(model_output):
    model_output["class_distribution"] = {
        "fixture_class_a": 0.9,
        "fixture_class_b": 0.9,
    }

    with pytest.raises(ValidationError):
        ModelPredictionOutputSchema.model_validate(
            model_output
        )


def test_additional_metadata_is_preserved(model_output):
    model_output["predictions"][0][
        "geospatial_metadata"
    ] = {
        "scene_id": "fixture-scene",
        "tile_id": "fixture-tile",
    }

    result = ModelPredictionOutputSchema.model_validate(
        model_output
    )

    serialized = result.model_dump(mode="json")

    assert serialized["predictions"][0][
        "geospatial_metadata"
    ] == {
        "scene_id": "fixture-scene",
        "tile_id": "fixture-tile",
    }