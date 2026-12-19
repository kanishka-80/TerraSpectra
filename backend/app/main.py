from fastapi import FastAPI

from fastapi.exceptions import (
    RequestValidationError,
)

from fastapi.middleware.cors import (
    CORSMiddleware,
)

from starlette.exceptions import (
    HTTPException as StarletteHTTPException,
)

from backend.app.api.v1.predictions import (
    router as predictions_router,
)

from backend.app.api.v1.system import (
    router as system_router,
)

from backend.app.api.v1.frontend import (
    router as frontend_router,
)

from backend.app.core.config import settings

from backend.app.core.logging_config import (
    configure_logging,
)

from backend.app.core.middleware import (
    RequestLoggingMiddleware,
    RequestBodyLimitMiddleware,
)

from backend.app.core.lifespan import lifespan

from backend.app.core.analysis_admission import (
    AnalysisAdmissionController,
)

from backend.app.core.exceptions import (
    global_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    inference_exception_handler,
)

from backend.app.services.inference_exceptions import (
    InferenceError,
)


configure_logging()


def root():

    return {
        "message": "Welcome to TerraSpectra API",
        "status": "running",
    }


def health_check():

    return {
        "status": "healthy",
        "service": settings.APP_NAME,
    }


def create_app() -> FastAPI:
    """
    Create an application with isolated middleware
    and lifecycle resources.
    """

    settings.validate_deployment_configuration()

    production = settings.APP_ENV == "production"

    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        debug=settings.DEBUG,
        docs_url=None if production else "/docs",
        redoc_url=None if production else "/redoc",
        openapi_url=None if production else "/openapi.json",
        description=(
            "Hyperspectral Crop Stress Intelligence Platform"
        ),
        lifespan=lifespan,
    )

    application.state.analysis_admission = (
        AnalysisAdmissionController(
            settings.MAX_ACTIVE_ANALYSES
        )
    )

    prefix = settings.API_PREFIX.rstrip("/")

    application.add_middleware(
        RequestBodyLimitMiddleware,
        max_body_bytes=settings.MAX_ANALYSIS_REQUEST_BYTES,
        paths={
            f"{prefix}/analyze",
            f"{prefix}/predictions",
        },
    )

    allowed_origins = tuple(
        settings.CORS_ALLOWED_ORIGINS
    )

    application.state.cors_allowed_origins = (
        allowed_origins
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(allowed_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Accept", "Content-Type"],
        expose_headers=["X-Request-ID"],
        max_age=600,
    )

    application.add_middleware(
        RequestLoggingMiddleware
    )

    # Centralized exception handlers

    application.add_exception_handler(
        RequestValidationError,
        validation_exception_handler,
    )

    application.add_exception_handler(
        InferenceError,
        inference_exception_handler,
    )

    application.add_exception_handler(
        StarletteHTTPException,
        http_exception_handler,
    )

    application.add_exception_handler(
        Exception,
        global_exception_handler,
    )

    # Legacy API routers

    application.include_router(
        system_router,
        prefix=settings.API_PREFIX,
        tags=["System"],
    )

    application.include_router(
        predictions_router,
        prefix=settings.API_PREFIX,
        tags=["Predictions"],
    )

    # Frontend integration router

    application.include_router(
        frontend_router,
        prefix=settings.API_PREFIX,
        tags=["Frontend Integration"],
    )

    application.get("/")(root)

    application.get("/health")(health_check)

    return application


app = create_app()
