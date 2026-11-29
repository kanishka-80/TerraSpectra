import pytest

from backend.app.schemas.analysis import AnalysisRequestSchema
from backend.app.services.exception_translation import (
    execute_model_prediction,
)
from backend.app.services.inference_exceptions import (
    DataProviderError,
    InferenceError,
    ModelExecutionError,
    ModelUnavailableError,
    PredictionOutputError,
)
from backend.app.services.inference_service import (
    InferenceError as LegacyInferenceError,
    InferenceService,
)


class SyntheticMLException(Exception):
    """
    Test-only exception representing a known ML failure.
    """


@pytest.fixture
def analysis_request():
    return AnalysisRequestSchema(
        dataset_id="fixture-dataset",
        scene_id="fixture-scene",
        tile_id="fixture-tile",
        max_tiles=5,
    )


def test_legacy_exception_import_is_preserved():
    assert LegacyInferenceError is InferenceError


@pytest.mark.parametrize(
    "error_type",
    [
        ModelUnavailableError,
        ModelExecutionError,
        DataProviderError,
        PredictionOutputError,
    ],
)
def test_exception_hierarchy(error_type):
    assert issubclass(
        error_type,
        InferenceError,
    )


def test_successful_executor_result_is_preserved(
    analysis_request,
):
    model = object()

    output = {
        "job_id": "synthetic-exception-test",
        "prediction_type": "SYNTHETIC_TEST_ONLY",
        "is_mock": True,
        "inference_status": "simulated",
    }

    def executor(received_model, received_request):
        assert received_model is model
        assert received_request is analysis_request

        return output

    result = execute_model_prediction(
        executor,
        model,
        analysis_request,
    )

    assert result is output


def test_known_ml_exception_is_translated(
    analysis_request,
):
    def executor(model, request):
        raise SyntheticMLException(
            "Sensitive internal checkpoint information"
        )

    with pytest.raises(ModelExecutionError) as error:
        execute_model_prediction(
            executor,
            object(),
            analysis_request,
            expected_errors=(SyntheticMLException,),
        )

    assert str(error.value) == (
        "Model prediction execution failed."
    )

    assert isinstance(
        error.value.__cause__,
        SyntheticMLException,
    )

    assert "Sensitive" not in str(error.value)


def test_unregistered_ml_exception_is_not_translated(
    analysis_request,
):
    def executor(model, request):
        raise SyntheticMLException(
            "Unregistered failure"
        )

    with pytest.raises(SyntheticMLException):
        execute_model_prediction(
            executor,
            object(),
            analysis_request,
        )


def test_unexpected_runtime_error_is_preserved(
    analysis_request,
):
    def executor(model, request):
        raise RuntimeError(
            "Unexpected internal error"
        )

    with pytest.raises(RuntimeError):
        execute_model_prediction(
            executor,
            object(),
            analysis_request,
            expected_errors=(SyntheticMLException,),
        )


def test_existing_backend_exception_is_preserved(
    analysis_request,
):
    original_error = DataProviderError(
        "Provider unavailable"
    )

    def executor(model, request):
        raise original_error

    with pytest.raises(DataProviderError) as error:
        execute_model_prediction(
            executor,
            object(),
            analysis_request,
        )

    assert error.value is original_error


def test_invalid_dictionary_raises_output_error(
    analysis_request,
):
    service = InferenceService(
        predictor=lambda request: None,
        mode="model",
        validate_output=True,
    )

    with pytest.raises(PredictionOutputError):
        service.predict(analysis_request)


def test_invalid_schema_raises_output_error(
    analysis_request,
):
    service = InferenceService(
        predictor=lambda request: {
            "job_id": "incomplete-fixture",
        },
        mode="model",
        validate_output=True,
    )

    with pytest.raises(PredictionOutputError):
        service.predict(analysis_request)


def test_translated_failure_does_not_trigger_fallback(
    analysis_request,
):
    execution_calls = []

    def executor(model, request):
        execution_calls.append(request)

        raise SyntheticMLException(
            "Synthetic execution failure"
        )

    def predictor(request):
        return execute_model_prediction(
            executor,
            object(),
            request,
            expected_errors=(SyntheticMLException,),
        )

    service = InferenceService(
        predictor=predictor,
        mode="model",
        validate_output=True,
    )

    with pytest.raises(ModelExecutionError):
        service.predict(analysis_request)

    assert len(execution_calls) == 1
    assert service.mode == "model"
    assert service.predictor is predictor