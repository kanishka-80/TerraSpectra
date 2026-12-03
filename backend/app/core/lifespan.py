from backend.app.core.analysis_admission import AnalysisAdmissionController
from backend.app.services.job_registry import JobRegistry


from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.app.core.config import settings
from backend.app.core.logging_config import get_logger

from backend.app.services.model_adapter import (
    ModelAdapter,
)

from backend.app.services.bounded_execution import (
    BoundedExecutionService,
)


logger = get_logger("lifespan")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application startup and shutdown.

    Model initialization is attempted only when model
    mode is explicitly configured.

    Bounded execution resources are initialized once
    per application lifespan when execution limits
    are configured.

    Resource initialization does not establish
    real inference readiness.
    """

    logger.info(
        "Application startup started",
        extra={
            "event": "application_startup_started",
        },
    )

    adapter = ModelAdapter(
        artifact_path=settings.MODEL_ARTIFACT_PATH,
        device=settings.MODEL_DEVICE,
    )

    app.state.model_adapter = adapter

    app.state.inference_mode = (
        settings.INFERENCE_MODE
    )

    app.state.real_inference_available = False
    app.state.startup_completed = False

    app.state.job_registry = JobRegistry()

    app.state.analysis_admission = AnalysisAdmissionController(
        settings.MAX_ACTIVE_ANALYSES
    )


    app.state.execution_limits = None
    app.state.bounded_execution_service = None

    try:
        execution_limits = (
            settings.get_execution_limits()
        )

        if execution_limits is not None:

            execution_service = (
                BoundedExecutionService(
                    execution_limits
                )
            )

            app.state.execution_limits = (
                execution_limits
            )

            app.state.bounded_execution_service = (
                execution_service
            )

            logger.info(
                "Bounded execution resources initialized",
                extra={
                    "event": (
                        "bounded_execution_initialized"
                    ),
                },
            )

        else:
            logger.info(
                "Bounded execution limits not configured",
                extra={
                    "event": (
                        "bounded_execution_not_configured"
                    ),
                },
            )

        if app.state.inference_mode == "model":

            initialized = adapter.initialize()

            if initialized:
                logger.info(
                    "Model initialized; real inference integration pending",
                    extra={
                        "event": (
                            "startup_model_initialized"
                        ),
                    },
                )

            else:
                logger.warning(
                    "Model initialization unavailable",
                    extra={
                        "event": (
                            "startup_model_unavailable"
                        ),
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
                "event": (
                    "application_startup_completed"
                ),
            },
        )

        yield

    finally:

        app.state.job_registry.clear()

        logger.info(
            "Application shutdown started",
            extra={
                "event": (
                    "application_shutdown_started"
                ),
            },
        )

        app.state.startup_completed = False
        app.state.real_inference_available = False

        app.state.bounded_execution_service = None
        app.state.execution_limits = None

        adapter.shutdown()

        logger.info(
            "Application shutdown completed",
            extra={
                "event": (
                    "application_shutdown_completed"
                ),
            },
        )
