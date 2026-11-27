from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.app.core.config import settings
from backend.app.core.logging_config import get_logger
from backend.app.services.model_adapter import ModelAdapter


logger = get_logger("lifespan")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application startup and shutdown.

    Model initialization is attempted only when model mode
    is explicitly configured.
    """

    logger.info(
        "Application startup started",
        extra={"event": "application_startup_started"},
    )

    adapter = ModelAdapter(
        artifact_path=settings.MODEL_ARTIFACT_PATH,
        device=settings.MODEL_DEVICE,
    )

    app.state.model_adapter = adapter
    app.state.inference_mode = settings.INFERENCE_MODE
    app.state.real_inference_available = False
    app.state.startup_completed = False

    try:
        if app.state.inference_mode == "model":
            initialized = adapter.initialize()

            if initialized:
                logger.info(
                    "Model initialized; real inference integration pending",
                    extra={
                        "event": "startup_model_initialized",
                    },
                )

            else:
                logger.warning(
                    "Model initialization unavailable",
                    extra={
                        "event": "startup_model_unavailable",
                    },
                )

        else:
            logger.info(
                "Model loading skipped in mock mode",
                extra={
                    "event": "startup_mock_mode",
                },
            )

        app.state.startup_completed = True

        logger.info(
            "Application startup completed",
            extra={
                "event": "application_startup_completed",
            },
        )

        yield

    finally:
        logger.info(
            "Application shutdown started",
            extra={
                "event": "application_shutdown_started",
            },
        )

        app.state.startup_completed = False
        app.state.real_inference_available = False

        adapter.shutdown()

        logger.info(
            "Application shutdown completed",
            extra={
                "event": "application_shutdown_completed",
            },
        )
