from pathlib import Path

import pytest

from backend.app.services.inference_exceptions import (
    ModelUnavailableError,
)
from backend.app.services.model_adapter import ModelAdapter


@pytest.fixture
def model_artifact(tmp_path):
    artifact = tmp_path / "test_model.pt"
    artifact.write_text(
        "synthetic test artifact",
        encoding="utf-8",
    )
    return artifact


def test_initialization_state_before_loading():
    adapter = ModelAdapter(artifact_path=None)

    assert adapter.initialization_state == "not_initialized"
    assert adapter.is_initialized is False
    assert adapter.model is None
    assert adapter.is_ready() is False


def test_missing_artifact_configuration():
    adapter = ModelAdapter(artifact_path=None)

    assert adapter.initialize() is False
    assert adapter.initialization_state == "missing_artifact"
    assert adapter.is_ready() is False


def test_missing_artifact_file(tmp_path):
    adapter = ModelAdapter(
        artifact_path=str(tmp_path / "missing.pt"),
    )

    assert adapter.initialize() is False
    assert adapter.initialization_state == "missing_artifact"
    assert adapter.model is None


def test_directory_is_not_valid_model_artifact(tmp_path):
    adapter = ModelAdapter(
        artifact_path=str(tmp_path),
    )

    assert adapter.initialize() is False
    assert adapter.initialization_state == "missing_artifact"


def test_existing_artifact_without_loader(model_artifact):
    adapter = ModelAdapter(
        artifact_path=str(model_artifact),
    )

    assert adapter.initialize() is False
    assert adapter.initialization_state == "loader_unavailable"
    assert adapter.is_ready() is False


def test_successful_model_initialization(model_artifact):
    synthetic_model = object()

    def loader(artifact_path, device):
        return synthetic_model

    adapter = ModelAdapter(
        artifact_path=str(model_artifact),
        device="cpu",
        loader=loader,
    )

    assert adapter.initialize() is True
    assert adapter.initialization_state == "initialized"
    assert adapter.is_initialized is True
    assert adapter.model is synthetic_model
    assert adapter.is_ready() is True


def test_loader_receives_configured_path_and_device(
    model_artifact,
):
    received = {}

    def loader(artifact_path, device):
        received["artifact_path"] = artifact_path
        received["device"] = device
        return object()

    adapter = ModelAdapter(
        artifact_path=str(model_artifact),
        device="cpu",
        loader=loader,
    )

    assert adapter.initialize() is True

    assert received["artifact_path"] == Path(model_artifact)
    assert received["device"] == "cpu"


def test_successful_model_is_loaded_only_once(
    model_artifact,
):
    calls = []

    def loader(artifact_path, device):
        calls.append((artifact_path, device))
        return object()

    adapter = ModelAdapter(
        artifact_path=str(model_artifact),
        loader=loader,
    )

    assert adapter.initialize() is True

    first_model = adapter.model

    assert adapter.initialize() is True
    assert adapter.initialize() is True

    assert len(calls) == 1
    assert adapter.model is first_model


def test_loader_exception_is_handled(model_artifact):
    def failing_loader(artifact_path, device):
        raise RuntimeError("Synthetic loading failure")

    adapter = ModelAdapter(
        artifact_path=str(model_artifact),
        loader=failing_loader,
    )

    assert adapter.initialize() is False
    assert adapter.initialization_state == "initialization_failed"
    assert adapter.is_initialized is False
    assert adapter.model is None
    assert adapter.is_ready() is False


def test_loader_returning_none_is_rejected(model_artifact):
    def loader(artifact_path, device):
        return None

    adapter = ModelAdapter(
        artifact_path=str(model_artifact),
        loader=loader,
    )

    assert adapter.initialize() is False
    assert adapter.initialization_state == "initialization_failed"
    assert adapter.is_ready() is False


def test_shutdown_clears_model_reference(model_artifact):
    adapter = ModelAdapter(
        artifact_path=str(model_artifact),
        loader=lambda path, device: object(),
    )

    assert adapter.initialize() is True

    adapter.shutdown()

    assert adapter.model is None
    assert adapter.is_initialized is False
    assert adapter.is_ready() is False
    assert adapter.initialization_state == "shutdown"


def test_repeated_shutdown_is_safe(model_artifact):
    adapter = ModelAdapter(
        artifact_path=str(model_artifact),
        loader=lambda path, device: object(),
    )

    assert adapter.initialize() is True

    adapter.shutdown()
    adapter.shutdown()

    assert adapter.initialization_state == "shutdown"
    assert adapter.model is None
    assert adapter.is_ready() is False


def test_model_can_initialize_after_shutdown(model_artifact):
    adapter = ModelAdapter(
        artifact_path=str(model_artifact),
        loader=lambda path, device: object(),
    )

    assert adapter.initialize() is True

    first_model = adapter.model

    adapter.shutdown()

    assert adapter.initialize() is True
    assert adapter.model is not first_model
    assert adapter.initialization_state == "initialized"


def test_initialized_model_does_not_enable_real_prediction(
    model_artifact,
):
    adapter = ModelAdapter(
        artifact_path=str(model_artifact),
        loader=lambda path, device: object(),
    )

    assert adapter.initialize() is True

    assert adapter.is_ready() is True

    assert adapter.can_predict() is False

    with pytest.raises(
        ModelUnavailableError,
        match="Model prediction executor is unavailable",
    ):
        adapter.predict(model_input=None)


def test_missing_artifact_does_not_call_loader(tmp_path):
    calls = []

    def loader(artifact_path, device):
        calls.append(artifact_path)
        return object()

    adapter = ModelAdapter(
        artifact_path=str(tmp_path / "missing.pt"),
        loader=loader,
    )

    assert adapter.initialize() is False
    assert calls == []
    assert adapter.is_ready() is False
