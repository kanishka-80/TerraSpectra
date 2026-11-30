
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.api.v1.predictions import (
    router as predictions_router,
)

from backend.app.api.v1.system import (
    router as system_router,
)

from backend.app.core.config import settings
from backend.app.core.logging_config import configure_logging
from backend.app.core.middleware import RequestLoggingMiddleware
from backend.app.core.lifespan import lifespan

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


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    description="Hyperspectral Crop Stress Intelligence Platform",
    lifespan=lifespan,
)


# Request correlation and structured logging

app.add_middleware(
    RequestLoggingMiddleware
)


# Exception handlers

app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler,
)

app.add_exception_handler(
    InferenceError,
    inference_exception_handler,
)

app.add_exception_handler(
    StarletteHTTPException,
    http_exception_handler,
)

app.add_exception_handler(
    Exception,
    global_exception_handler,
)


# API routers

app.include_router(
    system_router,
    prefix=settings.API_PREFIX,
    tags=["System"],
)

app.include_router(
    predictions_router,
    prefix=settings.API_PREFIX,
    tags=["Predictions"],
)


@app.get("/")
def root():

    return {
        "message": "Welcome to TerraSpectra API",
        "status": "running",
    }


@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": settings.APP_NAME,
    }
