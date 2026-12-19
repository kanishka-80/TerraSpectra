import pytest

from pydantic import ValidationError
from fastapi.testclient import TestClient

from backend.app.core.config import Settings, settings
from backend.app.main import create_app


def test_production_rejects_debug_mode():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            APP_ENV="production",
            DEBUG=True,
            CORS_ALLOWED_ORIGINS=[],
        )


def test_production_rejects_http_origin():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            APP_ENV="production",
            DEBUG=False,
            CORS_ALLOWED_ORIGINS=[
                "http://localhost:5173"
            ],
        )


def test_production_accepts_https_origin():
    configuration = Settings(
        _env_file=None,
        APP_ENV="production",
        DEBUG=False,
        CORS_ALLOWED_ORIGINS=[
            "https://frontend.example.com"
        ],
    )

    assert configuration.DEBUG is False
    assert configuration.APP_ENV == "production"


def test_invalid_environment_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            APP_ENV="invalid",
        )


@pytest.mark.parametrize(
    "prefix",
    [
        "api/v1",
        "/api/v1/",
        "/api//v1",
        "https://example.com",
    ],
)
def test_invalid_api_prefix_rejected(prefix):
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            API_PREFIX=prefix,
        )


def test_configuration_error_hides_invalid_port():
    secret = "PRIVATE_CONFIG_TEST_VALUE"

    with pytest.raises(ValidationError) as error:
        Settings(
            _env_file=None,
            CORS_ALLOWED_ORIGINS=[
                f"https://example.com:{secret}"
            ],
        )

    assert secret not in str(error.value)


def test_development_documentation_available(monkeypatch):
    monkeypatch.setattr(settings, "APP_ENV", "development")
    monkeypatch.setattr(settings, "DEBUG", False)
    monkeypatch.setattr(settings, "INFERENCE_MODE", "mock")

    app = create_app()

    with TestClient(app) as client:
        assert client.get("/docs").status_code == 200
        assert client.get("/redoc").status_code == 200
        assert client.get("/openapi.json").status_code == 200


def test_production_documentation_disabled(monkeypatch):
    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(settings, "DEBUG", False)
    monkeypatch.setattr(settings, "INFERENCE_MODE", "mock")
    monkeypatch.setattr(settings, "CORS_ALLOWED_ORIGINS", [])

    app = create_app()

    with TestClient(app) as client:
        assert client.get("/docs").status_code == 404
        assert client.get("/redoc").status_code == 404
        assert client.get("/openapi.json").status_code == 404

        assert client.get("/health").status_code == 200
        assert client.get("/api/v1/system/status").status_code == 200
        assert client.post("/api/v1/analyze", json={}).status_code == 200


def test_production_startup_rejects_unsafe_debug(monkeypatch):
    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(settings, "DEBUG", True)

    with pytest.raises(ValueError):
        create_app()
