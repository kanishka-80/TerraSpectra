import pytest

from backend.app.services.inference_exceptions import (
    ModelUnavailableError,
)
from backend.app.services.model_adapter import ModelAdapter


def test_model_adapter_is_not_ready_initially():
    adapter = ModelAdapter()

    assert adapter.is_initialized is False
    assert adapter.is_ready() is False


def test_missing_model_artifact_does_not_initialize(tmp_path):
    missing_path = tmp_path / "missing_model.pt"
    adapter = ModelAdapter(artifact_path=str(missing_path))

    assert adapter.initialize() is False
    assert adapter.is_ready() is False


def test_existing_artifact_does_not_claim_model_is_loaded(tmp_path):
    artifact = tmp_path / "model_placeholder.pt"
    artifact.write_text("placeholder", encoding="utf-8")

    adapter = ModelAdapter(artifact_path=str(artifact))

    assert adapter.initialize() is False
    assert adapter.model is None
    assert adapter.is_initialized is False
    assert adapter.is_ready() is False


def test_model_is_ready_only_when_initialized_and_loaded():
    adapter = ModelAdapter()

    adapter.is_initialized = True
    assert adapter.is_ready() is False

    adapter.model = object()
    assert adapter.is_ready() is True


def test_prediction_fails_when_model_is_not_ready():
    adapter = ModelAdapter()

    with pytest.raises(ModelUnavailableError, match="Model is not ready"):
        adapter.predict(model_input=None)
