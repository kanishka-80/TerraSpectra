from datetime import datetime, timezone
from http import HTTPStatus

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from starlette.exceptions import (
    HTTPException as StarletteHTTPException,
)

from backend.app.core.config import settings

from backend.app.core.logging_config import (
    get_logger,
)

from backend.app.core.http_failure_translation import (
    translate_inference_error,
)

from backend.app.schemas.common import ErrorResponse

from backend.app.services.inference_exceptions import (
    InferenceError,
)


logger = get_logger("exceptions")


SAFE_VALIDATION_LOCATIONS = {
    "body",
    "query",
    "path",
    "header",
    "cookie",
    "dataset_id",
    "sensor_name",
    "scene_id",
    "tile_id",
    "bounding_box",
    "crs",
    "max_tiles",
    "include_uncertainty",
    "limit",
}


SAFE_VALIDATION_MESSAGES = {
    "missing": "Required field is missing.",
    "extra_forbidden": "Extra inputs are not permitted.",
    "greater_than_equal": "Value is below the permitted minimum.",
    "less_than_equal": "Value exceeds the permitted maximum.",
    "int_type": "Input must be an integer.",
    "string_type": "Input must be a string.",
    "bool_type": "Input must be a boolean.",
    "literal_error": "Input contains an unsupported value.",
    "json_invalid": "Request contains invalid JSON.",
    "value_error": "Input failed validation.",
}


def is_frontend_endpoint(
    request: Request,
) -> bool:

    prefix = settings.API_PREFIX.rstrip("/")

    path = request.url.path

    if path in {
        f"{prefix}/analyze",
        f"{prefix}/system/status",
    }:
        return True

    jobs_prefix = f"{prefix}/jobs/"

    if path.startswith(jobs_prefix):

        job_id = path[len(jobs_prefix):]

        return bool(job_id) and "/" not in job_id

    return False


def build_error_payload(
    request: Request,
    error: ErrorResponse,
) -> dict:
    """
    Preserve legacy error responses and expose the
    additional frontend error code alias.
    """

    payload = error.model_dump()

    if is_frontend_endpoint(request):

        payload["error_code"] = error.code

        payload["timestamp"] = datetime.now(
            timezone.utc
        ).isoformat()

    return payload


def get_request_headers(
    request: Request,
) -> dict[str, str]:

    request_id = getattr(
        request.state,
        "request_id",
        None,
    )

    if request_id:
        return {"X-Request-ID": request_id}

    return {}


def get_server_error_headers(
    request: Request,
) -> dict[str, str]:
    """
    Preserve allowed-origin CORS headers for errors
    handled outside the ordinary CORS middleware.
    """

    headers = get_request_headers(request)

    allowed_origins = getattr(
        request.app.state,
        "cors_allowed_origins",
        (),
    )

    origin = request.headers.get("origin")

    if origin and origin in allowed_origins:

        headers.update({
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Expose-Headers": "X-Request-ID",
            "Vary": "Origin",
        })

    return headers


def sanitize_validation_errors(
    exc: RequestValidationError,
    *,
    frontend: bool = False,
) -> list[dict]:

    details = []

    safe_locations = SAFE_VALIDATION_LOCATIONS

    if frontend:
        safe_locations = (
            safe_locations | {"async_execution", "job_id"}
        )

    for error in exc.errors():

        error_type = error.get(
            "type",
            "validation_error",
        )

        safe_location = [
            part
            if isinstance(part, int)
            or (
                isinstance(part, str)
                and part in safe_locations
            )
            else "unknown_field"
            for part in error.get("loc", ())
        ]

        details.append({
            "type": error_type,
            "loc": safe_location,
            "msg": SAFE_VALIDATION_MESSAGES.get(
                error_type,
                "Invalid input.",
            ),
        })

    return details


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):

    error = ErrorResponse(
        status="error",
        message="Request validation failed.",
        code="VALIDATION_ERROR",
    )

    logger.warning(
        "Request validation failed",
        extra={
            "event": "validation_failed",
            "status_code": 422,
            "error_code": "VALIDATION_ERROR",
        },
    )

    return JSONResponse(
        status_code=422,
        content={
            **build_error_payload(
                request,
                error,
            ),
            "details": sanitize_validation_errors(
                exc,
                frontend=is_frontend_endpoint(
                    request
                ),
            ),
        },
        headers=get_request_headers(request),
    )


async def inference_exception_handler(
    request: Request,
    exc: InferenceError,
):

    failure = translate_inference_error(exc)

    error = ErrorResponse(
        status="error",
        message=failure.message,
        code=failure.code,
    )

    logger.log(
        40 if failure.status_code >= 500 else 30,
        "Inference exception handled",
        extra={
            "event": "inference_exception",
            "status_code": failure.status_code,
            "error_code": failure.code,
            "error_type": type(exc).__name__,
        },
    )

    return JSONResponse(
        status_code=failure.status_code,
        content=build_error_payload(
            request,
            error,
        ),
        headers=get_request_headers(request),
    )


async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
):

    if exc.status_code == 503:

        message = (
            "Inference service is temporarily unavailable."
        )

    else:

        try:
            message = HTTPStatus(
                exc.status_code
            ).phrase

        except ValueError:
            message = "HTTP request failed."

    error = ErrorResponse(
        status="error",
        message=message,
        code=f"HTTP_{exc.status_code}",
    )

    logger.log(
        40 if exc.status_code >= 500 else 30,
        "HTTP exception handled",
        extra={
            "event": "http_exception",
            "status_code": exc.status_code,
            "error_code": error.code,
        },
    )

    headers = {
        **(exc.headers or {}),
        **get_request_headers(request),
    }

    return JSONResponse(
        status_code=exc.status_code,
        content=build_error_payload(
            request,
            error,
        ),
        headers=headers,
    )


async def global_exception_handler(
    request: Request,
    exc: Exception,
):

    error = ErrorResponse(
        status="error",
        message="An unexpected server error occurred.",
        code="INTERNAL_SERVER_ERROR",
    )

    request_id = getattr(
        request.state,
        "request_id",
        None,
    )

    logger.error(
        "Unexpected server error handled",
        extra={
            "event": "internal_server_error",
            "request_id": request_id,
            "status_code": 500,
            "error_code": "INTERNAL_SERVER_ERROR",
            "error_type": type(exc).__name__,
        },
    )

    return JSONResponse(
        status_code=500,
        content=build_error_payload(
            request,
            error,
        ),
        headers=get_server_error_headers(
            request
        ),
    )
