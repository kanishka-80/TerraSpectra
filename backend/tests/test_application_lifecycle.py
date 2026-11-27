from importlib import import_module

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import settings
from backend.app.main import app
from backend.app.services.model_adapter import ModelAdapter


lifespan_module = import_module(
    "backend.app.core.lifespan"
)


@pytest.fixture(autouse=True)
def isolate_application_state(monkeypatch):
    """Prevent lifecycle state from leaking between tests."""

    original_state = app.state

    monkeypatch.setattr(
        app,
        "state",
        type(original_state)(),
    )


@pytest.fixture
def model_artifact(tmp_path):
    """Create a synthetic artifact, not a trained checkpoint."""

    artifact = tmp_path / "synthetic_model.pt"

    artifact.write_text(
        "Synthetic lifecycle test artifact",
        encoding="utf-8",
    )

    return artifact


def configure_mode(
    monkeypatch,
    mode,
    artifact_path=None,
):
    monkeypatch.setattr(
        settings,
        "INFERENCE_MODE",
        mode,
    )

    monkeypatch.setattr(
        settings,
        "MODEL_ARTIFACT_PATH",
        artifact_path,
    )

    monkeypatch.setattr(
        settings,
        "MODEL_DEVICE",
        "cpu",
    )


def inject_loader(monkeypatch, loader):
    """Inject a controlled test loader into application startup."""

    def adapter_factory(artifact_path, device):
        return ModelAdapter(
            artifact_path=artifact_path,
            device=device,
            loader=loader,
        )

    monkeypatch.setattr(
        lifespan_module,
        "ModelAdapter",
        adapter_factory,
    )


def assert_model_unavailable(client):
    """Verify that unavailable model mode never returns mock data."""

    response = client.post(
        "/api/v1/predictions",
        json={"dataset_id": "lifecycle_test"},
    )

    assert response.status_code == 503

    body = response.json()

    assert body["status"] == "error"
    assert body["code"] == "HTTP_503"
    assert "data" not in body

    assert response.headers.get("X-Request-ID")


def test_mock_mode_skips_model_initialization(
    monkeypatch,
    model_artifact,
):
    configure_mode(
        monkeypatch,
        "mock",
        str(model_artifact),
    )

    calls = []

    def loader(path, device):
        calls.append(path)
        return object()

    inject_loader(monkeypatch, loader)

    with TestClient(app) as client:
        assert app.state.startup_completed is True
        assert calls == []

        status = client.get("/api/v1/status").json()
        inference = status["inference"]

        assert inference["mode"] == "mock"
        assert inference["mock_available"] is True
        assert inference["model_ready"] is False
        assert inference["real_inference_available"] is False

        response = client.post(
            "/api/v1/predictions",
            json={"dataset_id": "mock_test"},
        )

        assert response.status_code == 200
        assert response.json()["data"]["is_mock"] is True


def test_model_mode_without_checkpoint(monkeypatch):
    configure_mode(monkeypatch, "model")

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200

        status = client.get("/api/v1/status").json()
        inference = status["inference"]

        assert status["startup_completed"] is True
        assert inference["mode"] == "model"
        assert inference["mock_available"] is False
        assert inference["model_ready"] is False

        assert (
            inference["initialization_state"]
            == "missing_artifact"
        )

        assert_model_unavailable(client)


def test_model_mode_with_missing_checkpoint_file(
    monkeypatch,
    tmp_path,
):
    configure_mode(
        monkeypatch,
        "model",
        str(tmp_path / "missing_model.pt"),
    )

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200

        inference = client.get(
            "/api/v1/status"
        ).json()["inference"]

        assert inference["model_ready"] is False

        assert (
            inference["initialization_state"]
            == "missing_artifact"
        )

        assert_model_unavailable(client)


def test_model_mode_without_loader(
    monkeypatch,
    model_artifact,
):
    configure_mode(
        monkeypatch,
        "model",
        str(model_artifact),
    )

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200

        inference = client.get(
            "/api/v1/status"
        ).json()["inference"]

        assert inference["model_ready"] is False
        assert inference["real_inference_available"] is False

        assert (
            inference["initialization_state"]
            == "loader_unavailable"
        )

        assert_model_unavailable(client)


def test_loader_exception_does_not_stop_application(
    monkeypatch,
    model_artifact,
):
    configure_mode(
        monkeypatch,
        "model",
        str(model_artifact),
    )

    def failing_loader(path, device):
        raise RuntimeError(
            "Sensitive synthetic loading failure"
        )

    inject_loader(monkeypatch, failing_loader)

    with TestClient(app) as client:
        assert app.state.startup_completed is True
        assert client.get("/health").status_code == 200

        response = client.get("/api/v1/status")
        inference = response.json()["inference"]

        assert inference["model_ready"] is False
        assert inference["real_inference_available"] is False

        assert (
            inference["initialization_state"]
            == "initialization_failed"
        )

        assert (
            "Sensitive synthetic loading failure"
            not in response.text
        )

        assert_model_unavailable(client)


def test_loader_returning_none_keeps_model_unavailable(
    monkeypatch,
    model_artifact,
):
    configure_mode(
        monkeypatch,
        "model",
        str(model_artifact),
    )

    inject_loader(
        monkeypatch,
        lambda path, device: None,
    )

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200

        inference = client.get(
            "/api/v1/status"
        ).json()["inference"]

        assert inference["model_ready"] is False
        assert inference["real_inference_available"] is False

        assert (
            inference["initialization_state"]
            == "initialization_failed"
        )

        assert_model_unavailable(client)


def test_initialized_model_does_not_enable_real_inference(
    monkeypatch,
    model_artifact,
):
    configure_mode(
        monkeypatch,
        "model",
        str(model_artifact),
    )

    synthetic_model = object()

    inject_loader(
        monkeypatch,
        lambda path, device: synthetic_model,
    )

    with TestClient(app) as client:
        inference = client.get(
            "/api/v1/status"
        ).json()["inference"]

        assert inference["model_ready"] is True
        assert inference["mock_available"] is False
        assert inference["real_inference_available"] is False
        assert inference["initialization_state"] == "initialized"

        assert app.state.model_adapter.model is synthetic_model

        assert_model_unavailable(client)


def test_model_loader_called_once_per_lifespan(
    monkeypatch,
    model_artifact,
):
    configure_mode(
        monkeypatch,
        "model",
        str(model_artifact),
    )

    calls = []

    def loader(path, device):
        calls.append((path, device))
        return object()

    inject_loader(monkeypatch, loader)

    with TestClient(app) as client:
        assert len(calls) == 1

        for _ in range(3):
            assert client.get("/health").status_code == 200

            assert client.get(
                "/api/v1/status"
            ).status_code == 200

            assert_model_unavailable(client)

        assert len(calls) == 1


def test_shutdown_clears_application_model(
    monkeypatch,
    model_artifact,
):
    configure_mode(
        monkeypatch,
        "model",
        str(model_artifact),
    )

    inject_loader(
        monkeypatch,
        lambda path, device: object(),
    )

    with TestClient(app):
        adapter = app.state.model_adapter

        assert adapter.is_ready() is True
        assert app.state.startup_completed is True

    assert app.state.startup_completed is False
    assert app.state.real_inference_available is False
    assert adapter.model is None
    assert adapter.is_ready() is False
    assert adapter.initialization_state == "shutdown"


def test_model_mode_without_lifespan_fails_closed(
    monkeypatch,
):
    configure_mode(monkeypatch, "model")

    client = TestClient(app)

    try:
        status = client.get("/api/v1/status").json()

        assert status["startup_completed"] is False
        assert status["inference"]["mode"] == "model"
        assert status["inference"]["model_ready"] is False

        assert (
            status["inference"]["real_inference_available"]
            is False
        )

        assert_model_unavailable(client)

    finally:
        client.close()


def test_application_restart_creates_fresh_adapter(
    monkeypatch,
):
    configure_mode(monkeypatch, "mock")

    with TestClient(app):
        first_adapter = app.state.model_adapter

    assert first_adapter.initialization_state == "shutdown"

    with TestClient(app):
        second_adapter = app.state.model_adapter

        assert second_adapter is not first_adapter

        assert (
            second_adapter.initialization_state
            == "not_initialized"
        )

        assert app.state.startup_completed is True
