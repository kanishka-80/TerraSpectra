import pytest

from backend.app.schemas.analysis import AnalysisRequestSchema
from backend.app.services.inference_service import (
    InferenceError,
    InferenceService,
)
from backend.app.services.mock_inference import (
    generate_mock_prediction,
)


@pytest.fixture
def analysis_request():
    return AnalysisRequestSchema(
        dataset_id="synthetic_dataset",
        sensor_name="synthetic_sensor",
        scene_id="synthetic_scene",
        tile_id="synthetic_tile",
        bounding_box=[75.80, 22.60, 75.90, 22.70],
        max_tiles=5,
        include_uncertainty=True,
    )


def test_default_mode_is_mock():
    service = InferenceService()

    assert service.mode == "mock"


def test_explicit_mock_mode(analysis_request):
    service = InferenceService(mode="mock")

    result = service.predict(analysis_request)

    assert result["is_mock"] is True
    assert result["prediction_type"] == "MOCK_ONLY"


def test_model_mode_requires_predictor():
    with pytest.raises(InferenceError):
        InferenceService(mode="model")


def test_invalid_inference_mode_is_rejected():
    with pytest.raises(ValueError):
        InferenceService(mode="invalid")


def test_non_callable_predictor_is_rejected():
    with pytest.raises(TypeError):
        InferenceService(predictor=123)


def test_model_mode_rejects_default_mock_predictor():
    with pytest.raises(InferenceError):
        InferenceService(
            mode="model",
            predictor=generate_mock_prediction,
        )


def test_model_mode_accepts_injected_callable(
    analysis_request,
):
    received_requests = []

    def synthetic_predictor(request):
        received_requests.append(request)

        return {
            "job_id": "synthetic-job-001",
            "prediction_type": "SYNTHETIC_TEST_ONLY",
            "is_mock": True,
            "inference_status": "simulated",
        }

    service = InferenceService(
        mode="model",
        predictor=synthetic_predictor,
    )

    result = service.predict(analysis_request)

    assert service.mode == "model"
    assert len(received_requests) == 1
    assert received_requests[0] is analysis_request
    assert result["prediction_type"] == "SYNTHETIC_TEST_ONLY"
    assert result["is_mock"] is True


def test_model_mode_preserves_complete_request_context(
    analysis_request,
):
    def synthetic_predictor(request):
        return {"job_id": "synthetic-context-job"}

    service = InferenceService(
        mode="model",
        predictor=synthetic_predictor,
    )

    result = service.predict(analysis_request)

    assert result["request_context"] == (
        analysis_request.model_dump(mode="json")
    )


def test_invalid_predictor_output_is_rejected(
    analysis_request,
):
    def invalid_predictor(request):
        return None

    service = InferenceService(
        mode="model",
        predictor=invalid_predictor,
    )

    with pytest.raises(InferenceError):
        service.predict(analysis_request)


def test_model_failure_does_not_fall_back_to_mock(
    analysis_request,
):
    calls = []

    def failing_predictor(request):
        calls.append(request)

        raise RuntimeError("Synthetic execution failure")

    service = InferenceService(
        mode="model",
        predictor=failing_predictor,
    )

    with pytest.raises(RuntimeError):
        service.predict(analysis_request)

    assert len(calls) == 1
    assert service.predictor is failing_predictor
    assert service.mode == "model"