import pytest

from backend.app.schemas.analysis import AnalysisRequestSchema
from backend.app.services.inference_exceptions import (
    DataProviderError,
    ModelExecutionError,
    ModelUnavailableError,
    PredictionOutputError,
)
from backend.app.services.model_adapter import ModelAdapter


class SyntheticMLException(Exception):
    """Test-only registered ML exception."""


@pytest.fixture
def analysis_request():
    return AnalysisRequestSchema(
        dataset_id="fixture-dataset",
        scene_id="fixture-scene",
        tile_id="fixture-tile",
        max_tiles=5,
    )


@pytest.fixture
def adapter_factory(tmp_path):
    artifact = tmp_path / "synthetic_model.txt"

    artifact.write_text(
        "Synthetic test artifact",
        encoding="utf-8",
    )

    def create_adapter(
        executor=None,
        expected_errors=(),
    ):
        adapter = ModelAdapter(
            artifact_path=str(artifact),
            device="cpu",
            loader=lambda path, device: object(),
            executor=executor,
            expected_execution_errors=expected_errors,
        )

        assert adapter.initialize() is True

        return adapter

    return create_adapter


def test_uninitialized_adapter_rejected(
    analysis_request,
):
    adapter = ModelAdapter()

    with pytest.raises(ModelUnavailableError):
        adapter.predict(analysis_request)


def test_missing_executor_rejected(
    adapter_factory,
    analysis_request,
):
    adapter = adapter_factory()

    with pytest.raises(ModelUnavailableError):
        adapter.predict(analysis_request)


def test_registered_exception_translated(
    adapter_factory,
    analysis_request,
):
    def executor(model, request):
        raise SyntheticMLException(
            "Sensitive internal information"
        )

    adapter = adapter_factory(
        executor=executor,
        expected_errors=(SyntheticMLException,),
    )

    with pytest.raises(ModelExecutionError) as error:
        adapter.predict(analysis_request)

    assert str(error.value) == (
        "Model prediction execution failed."
    )

    assert isinstance(
        error.value.__cause__,
        SyntheticMLException,
    )


def test_unregistered_exception_preserved(
    adapter_factory,
    analysis_request,
):
    def executor(model, request):
        raise SyntheticMLException(
            "Unregistered exception"
        )

    adapter = adapter_factory(
        executor=executor,
    )

    with pytest.raises(SyntheticMLException):
        adapter.predict(analysis_request)


def test_unexpected_runtime_error_preserved(
    adapter_factory,
    analysis_request,
):
    def executor(model, request):
        raise RuntimeError(
            "Unexpected programming error"
        )

    adapter = adapter_factory(
        executor=executor,
        expected_errors=(SyntheticMLException,),
    )

    with pytest.raises(RuntimeError):
        adapter.predict(analysis_request)


def test_data_provider_error_preserved(
    adapter_factory,
    analysis_request,
):
    original_error = DataProviderError(
        "Provider unavailable"
    )

    def executor(model, request):
        raise original_error

    adapter = adapter_factory(
        executor=executor,
    )

    with pytest.raises(DataProviderError) as error:
        adapter.predict(analysis_request)

    assert error.value is original_error


def test_invalid_executor_output_rejected(
    adapter_factory,
    analysis_request,
):
    adapter = adapter_factory(
        executor=lambda model, request: None,
    )

    with pytest.raises(PredictionOutputError):
        adapter.predict(analysis_request)


def test_shutdown_adapter_rejected(
    adapter_factory,
    analysis_request,
):
    adapter = adapter_factory(
        executor=lambda model, request: {},
    )

    adapter.shutdown()

    with pytest.raises(ModelUnavailableError):
        adapter.predict(analysis_request)


@pytest.mark.parametrize(
    "invalid_errors",
    [
        [SyntheticMLException],
        ("invalid",),
        (BaseException,),
        (Exception,),
        (123,),
    ],
)
def test_invalid_exception_registration(
    invalid_errors,
):
    with pytest.raises(TypeError):
        ModelAdapter(
            expected_execution_errors=invalid_errors,
        )


def test_successful_output_preserved(
    adapter_factory,
    analysis_request,
):
    output = {
        "job_id": "synthetic-adapter-exception-test",
        "prediction_type": "SYNTHETIC_TEST_ONLY",
        "is_mock": True,
        "inference_status": "simulated",
    }

    adapter = adapter_factory(
        executor=lambda model, request: output,
    )

    result = adapter.predict(analysis_request)

    assert result is output