import json
import logging

from datetime import datetime, timedelta

import pytest
from pydantic import ValidationError

from backend.app.core.config import Settings
from backend.app.core.logging_config import (
    JsonLogFormatter,
    configure_logging,
    get_logger,
)


def create_log_record():
    return logging.LogRecord(
        name="terraspectra.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Test log message",
        args=(),
        exc_info=None,
    )


def test_json_formatter_returns_valid_json():
    record = create_log_record()

    result = json.loads(
        JsonLogFormatter().format(record)
    )

    assert result["level"] == "INFO"
    assert result["logger"] == "terraspectra.test"
    assert result["message"] == "Test log message"
    assert result["event"] == "application_log"


def test_log_timestamp_uses_utc():
    record = create_log_record()

    result = json.loads(
        JsonLogFormatter().format(record)
    )

    timestamp = datetime.fromisoformat(
        result["timestamp"]
    )

    assert timestamp.utcoffset() == timedelta(0)


def test_formatter_preserves_safe_context():
    record = create_log_record()

    record.event = "inference_completed"
    record.request_id = "request-001"
    record.job_id = "job-001"
    record.prediction_type = "MOCK_ONLY"
    record.is_mock = True
    record.duration_ms = 12.5

    result = json.loads(
        JsonLogFormatter().format(record)
    )

    assert result["event"] == "inference_completed"
    assert result["request_id"] == "request-001"
    assert result["job_id"] == "job-001"
    assert result["prediction_type"] == "MOCK_ONLY"
    assert result["is_mock"] is True
    assert result["duration_ms"] == 12.5


def test_formatter_excludes_unsupported_context():
    record = create_log_record()

    record.password = "test-secret"
    record.authorization = "test-token"
    record.raster_data = [[1, 2, 3]]

    formatted = JsonLogFormatter().format(record)
    result = json.loads(formatted)

    assert "password" not in result
    assert "authorization" not in result
    assert "raster_data" not in result
    assert "test-secret" not in formatted
    assert "test-token" not in formatted


def test_formatter_preserves_exception_type():
    record = create_log_record()

    try:
        raise RuntimeError("private error details")
    except RuntimeError as exc:
        record.exc_info = (
            type(exc),
            exc,
            exc.__traceback__,
        )

    formatted = JsonLogFormatter().format(record)
    result = json.loads(formatted)

    assert result["exception_type"] == "RuntimeError"
    assert "private error details" not in formatted


def test_configure_logging_prevents_duplicate_handlers():
    logger = configure_logging()

    configure_logging()
    configure_logging()

    handlers = [
        handler
        for handler in logger.handlers
        if getattr(
            handler,
            "_terraspectra_handler",
            False,
        )
    ]

    assert len(handlers) == 1


def test_get_logger_uses_application_namespace():
    logger = get_logger("inference")

    assert logger.name == "terraspectra.inference"


@pytest.mark.parametrize(
    "level",
    [
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
    ],
)
def test_supported_logging_levels(level):
    config = Settings(LOG_LEVEL=level)

    assert config.LOG_LEVEL == level


def test_invalid_logging_level_is_rejected():
    with pytest.raises(ValidationError):
        Settings(LOG_LEVEL="INVALID")