from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from backend.app.schemas.analysis import (
    AnalysisRequestSchema,
    PredictionMetricsSchema,
    StandardResponseEnvelope,
)


def test_analysis_request_defaults():
    request = AnalysisRequestSchema()

    assert request.dataset_id is None
    assert request.sensor_name is None
    assert request.bounding_box is None
    assert request.include_uncertainty is True


def test_valid_analysis_request():
    request = AnalysisRequestSchema(
        dataset_id="dataset_001",
        sensor_name="PRISMA",
        bounding_box=[75.5, 20.0, 76.5, 21.0],
        include_uncertainty=False,
    )

    assert request.dataset_id == "dataset_001"
    assert request.bounding_box == [75.5, 20.0, 76.5, 21.0]


def test_invalid_bounding_box_length():
    with pytest.raises(ValidationError):
        AnalysisRequestSchema(bounding_box=[75.5, 20.0, 76.5])


@pytest.mark.parametrize(
    "bounding_box",
    [
        [181, 20, 190, 21],
        [75, -91, 76, 21],
        [75, 20, 76, 91],
        [76, 20, 75, 21],
        [75, 21, 76, 20],
    ],
)
def test_invalid_bounding_box_coordinates(bounding_box):
    with pytest.raises(ValidationError):
        AnalysisRequestSchema(bounding_box=bounding_box)


def test_valid_prediction_metrics():
    metrics = PredictionMetricsSchema(
        dominant_class="TBD",
        class_distribution={"class_a": 0.6, "class_b": 0.4},
        mean_confidence=0.85,
        mean_uncertainty=0.15,
    )

    assert metrics.mean_confidence == 0.85
    assert metrics.mean_uncertainty == 0.15


@pytest.mark.parametrize("confidence", [-0.1, 1.1])
def test_invalid_mean_confidence(confidence):
    with pytest.raises(ValidationError):
        PredictionMetricsSchema(
            dominant_class="TBD",
            class_distribution={},
            mean_confidence=confidence,
        )


def test_invalid_mean_uncertainty():
    with pytest.raises(ValidationError):
        PredictionMetricsSchema(
            dominant_class="TBD",
            class_distribution={},
            mean_confidence=0.8,
            mean_uncertainty=1.5,
        )


def test_valid_response_envelope():
    response = StandardResponseEnvelope(
        timestamp=datetime.now(timezone.utc),
        job_id="job_001",
        data={"metrics": {"mean_confidence": 0.9}},
    )

    assert response.status == "success"
    assert response.job_id == "job_001"


def test_response_rejects_naive_timestamp():
    with pytest.raises(ValidationError):
        StandardResponseEnvelope(
            timestamp=datetime(2026, 11, 15, 10, 0, 0),
            job_id="job_001",
            data={},
        )

@pytest.mark.parametrize("identifier", ["", "   "])
def test_rejects_blank_dataset_id(identifier):
    with pytest.raises(ValidationError):
        AnalysisRequestSchema(dataset_id=identifier)


@pytest.mark.parametrize("sensor", ["", "   "])
def test_rejects_blank_sensor_name(sensor):
    with pytest.raises(ValidationError):
        AnalysisRequestSchema(sensor_name=sensor)


@pytest.mark.parametrize(
    "bounding_box",
    [
        [float("nan"), 20, 76, 21],
        [75, float("inf"), 76, 21],
        [75, 20, float("-inf"), 21],
    ],
)
def test_rejects_non_finite_bounding_box_coordinates(bounding_box):
    with pytest.raises(ValidationError):
        AnalysisRequestSchema(bounding_box=bounding_box)


@pytest.mark.parametrize(
    "distribution",
    [
        {"class_a": float("nan")},
        {"class_a": float("inf")},
        {"class_a": -0.1},
        {"class_a": 1.1},
        {"": 0.5},
    ],
)
def test_rejects_invalid_class_distribution(distribution):
    with pytest.raises(ValidationError):
        PredictionMetricsSchema(
            dominant_class="class_a",
            class_distribution=distribution,
            mean_confidence=0.8,
        )


@pytest.mark.parametrize("confidence", [float("nan"), float("inf"), float("-inf")])
def test_rejects_non_finite_confidence(confidence):
    with pytest.raises(ValidationError):
        PredictionMetricsSchema(
            dominant_class="class_a",
            class_distribution={},
            mean_confidence=confidence,
        )


@pytest.mark.parametrize("uncertainty", [float("nan"), float("inf")])
def test_rejects_non_finite_uncertainty(uncertainty):
    with pytest.raises(ValidationError):
        PredictionMetricsSchema(
            dominant_class="class_a",
            class_distribution={},
            mean_confidence=0.8,
            mean_uncertainty=uncertainty,
        )


def test_rejects_blank_dominant_class():
    with pytest.raises(ValidationError):
        PredictionMetricsSchema(
            dominant_class="   ",
            class_distribution={},
            mean_confidence=0.8,
        )


@pytest.mark.parametrize("job_id", ["", "   "])
def test_rejects_blank_job_id(job_id):
    with pytest.raises(ValidationError):
        StandardResponseEnvelope(
            timestamp=datetime.now(timezone.utc),
            job_id=job_id,
            data={},
        )


def test_rejects_blank_response_status():
    with pytest.raises(ValidationError):
        StandardResponseEnvelope(
            status="   ",
            timestamp=datetime.now(timezone.utc),
            job_id="job_001",
            data={},
        )
