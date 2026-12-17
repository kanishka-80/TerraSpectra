import json
import logging
import sys

from datetime import datetime, timezone

from backend.app.core.config import settings

from backend.app.core.request_id import get_request_id


LOGGER_NAMESPACE = "terraspectra"

SAFE_CONTEXT_FIELDS = (
    "request_id",
    "job_id",
    "method",
    "path",
    "status_code",
    "duration_ms",
    "prediction_type",
    "is_mock",
    "inference_status",
    "error_type",
    "error_code",
)


class JsonLogFormatter(logging.Formatter):
    """Convert application log records into structured JSON."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.fromtimestamp(
                record.created,
                tz=timezone.utc,
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": getattr(
                record,
                "event",
                "application_log",
            ),
            "message": record.getMessage(),
        }

        for field in SAFE_CONTEXT_FIELDS:
            if hasattr(record, field):
                payload[field] = getattr(record, field)

        request_id = get_request_id()

        if request_id is not None and "request_id" not in payload:
            payload["request_id"] = request_id

        if record.exc_info and record.exc_info[0]:
            payload["exception_type"] = (
                record.exc_info[0].__name__
            )

        return json.dumps(
            payload,
            ensure_ascii=False,
            default=str,
        )


def configure_logging() -> logging.Logger:
    """Configure the TerraSpectra application logger."""

    logger = logging.getLogger(LOGGER_NAMESPACE)

    logger.setLevel(
        getattr(logging, settings.LOG_LEVEL)
    )

    logger.propagate = False

    # Prevent duplicate handlers during repeated configuration.
    for handler in logger.handlers:
        if getattr(
            handler,
            "_terraspectra_handler",
            False,
        ):
            handler.setLevel(logger.level)
            handler.setFormatter(JsonLogFormatter())
            return logger

    handler = logging.StreamHandler(sys.stdout)

    handler.setLevel(logger.level)
    handler.setFormatter(JsonLogFormatter())

    handler._terraspectra_handler = True

    logger.addHandler(handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """Return a named logger under the TerraSpectra namespace."""

    return logging.getLogger(
        f"{LOGGER_NAMESPACE}.{name}"
    )