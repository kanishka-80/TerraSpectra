
from pathlib import Path
from typing import Any, Callable, Literal

from backend.app.core.config import settings
from backend.app.core.logging_config import get_logger

from backend.app.core.execution_context import (
    ExecutionContext,
)

from backend.app.schemas.analysis import (
    AnalysisRequestSchema,
)

from backend.app.services.exception_translation import (
    execute_model_prediction,
    execute_bounded_model_prediction,
)

from backend.app.services.inference_exceptions import (
    ModelUnavailableError,
    PredictionOutputError,
)


logger = get_logger("model_adapter")


InitializationState = Literal[
    "not_initialized",
    "initializing",
    "missing_artifact",
    "loader_unavailable",
    "initialization_failed",
    "initialized",
    "shutdown",
]


ModelLoader = Callable[
    [Path, str],
    Any,
]


ModelExecutor = Callable[
    [Any, AnalysisRequestSchema],
    dict[str, Any],
]


BoundedModelExecutor = Callable[
    [Any, AnalysisRequestSchema, ExecutionContext],
    dict[str, Any],
]


class ModelAdapter:
    """
    Manage model initialization, prediction execution,
    bounded execution, exception translation,
    readiness and shutdown.

    Successful initialization does not establish
    production inference readiness.

    Legacy and bounded prediction interfaces are
    intentionally maintained separately.
    """

    def __init__(
        self,
        artifact_path: str | None = settings.MODEL_ARTIFACT_PATH,
        device: str = settings.MODEL_DEVICE,
        loader: ModelLoader | None = None,
        executor: ModelExecutor | None = None,
        expected_execution_errors: tuple[
            type[Exception], ...
        ] = (),
        bounded_executor: BoundedModelExecutor | None = None,
    ):
        if executor is not None and not callable(executor):
            raise TypeError(
                "Model executor must be callable."
            )

        if (
            bounded_executor is not None
            and not callable(bounded_executor)
        ):
            raise TypeError(
                "Bounded model executor must be callable."
            )

        if not isinstance(
            expected_execution_errors,
            tuple,
        ):
            raise TypeError(
                "Expected execution errors must be a tuple."
            )

        for error_type in expected_execution_errors:
            if (
                not isinstance(error_type, type)
                or not issubclass(error_type, Exception)
                or error_type is Exception
            ):
                raise TypeError(
                    "Invalid expected execution exception."
                )

        self.artifact_path = artifact_path
        self.device = device
        self.loader = loader
        self.executor = executor
        self.bounded_executor = bounded_executor

        self.expected_execution_errors = (
            expected_execution_errors
        )

        self.model: Any = None
        self.is_initialized = False

        self.initialization_state: InitializationState = (
            "not_initialized"
        )

    def initialize(self) -> bool:
        """
        Initialize the configured model once.
        """

        if self.is_ready():
            return True

        self.model = None
        self.is_initialized = False
        self.initialization_state = "initializing"

        logger.info(
            "Model initialization started",
            extra={
                "event": "model_initialization_started",
            },
        )

        try:
            if not self.artifact_path:
                self.initialization_state = "missing_artifact"

                logger.warning(
                    "Model artifact is not configured",
                    extra={
                        "event": "model_artifact_missing",
                    },
                )

                return False

            artifact = Path(self.artifact_path)

            if not artifact.is_file():
                self.initialization_state = "missing_artifact"

                logger.warning(
                    "Configured model artifact is unavailable",
                    extra={
                        "event": "model_artifact_missing",
                    },
                )

                return False

            if self.loader is None:
                self.initialization_state = "loader_unavailable"

                logger.warning(
                    "Model loader is not configured",
                    extra={
                        "event": "model_loader_unavailable",
                    },
                )

                return False

            loaded_model = self.loader(
                artifact,
                self.device,
            )

            if loaded_model is None:
                raise RuntimeError(
                    "Model loader returned no model."
                )

            self.model = loaded_model
            self.is_initialized = True
            self.initialization_state = "initialized"

            logger.info(
                "Model initialization completed",
                extra={
                    "event": "model_initialization_completed",
                },
            )

            return True

        except Exception as exc:
            self.model = None
            self.is_initialized = False
            self.initialization_state = "initialization_failed"

            logger.error(
                "Model initialization failed",
                extra={
                    "event": "model_initialization_failed",
                    "error_type": type(exc).__name__,
                },
            )

            return False

    def is_ready(self) -> bool:
        """
        Return whether a model object is initialized.
        """

        return (
            getattr(self, "is_initialized", False) is True
            and getattr(self, "model", None) is not None
        )

    def can_predict(self) -> bool:
        """
        Return whether the initialized adapter has
        a configured legacy prediction executor.
        """

        return (
            self.is_ready()
            and callable(self.executor)
        )

    def predict(
        self,
        model_input: AnalysisRequestSchema,
    ) -> dict[str, Any]:
        """
        Execute prediction through the configured
        legacy executor and controlled exception boundary.

        No automatic mock fallback is permitted.
        """

        if not self.is_ready():
            raise ModelUnavailableError(
                "Model is not ready. Real inference cannot be executed."
            )

        if self.executor is None:
            raise ModelUnavailableError(
                "Model prediction executor is unavailable."
            )

        if not isinstance(
            model_input,
            AnalysisRequestSchema,
        ):
            raise TypeError(
                "Model prediction requires a validated analysis request."
            )

        result = execute_model_prediction(
            executor=self.executor,
            model=self.model,
            request=model_input,
            expected_errors=self.expected_execution_errors,
        )

        if not isinstance(result, dict):
            raise PredictionOutputError(
                "Model executor returned an invalid result."
            )

        return result

    def can_predict_bounded(self) -> bool:
        """
        Return whether the initialized adapter has
        an explicitly configured bounded executor.

        Bounded readiness is independent of legacy
        prediction readiness.
        """

        return (
            self.is_ready()
            and callable(self.bounded_executor)
        )

    def predict_bounded(
        self,
        model_input: AnalysisRequestSchema,
        context: ExecutionContext,
    ) -> dict[str, Any]:
        """
        Execute a context-aware model prediction.

        The bounded executor receives the validated
        analysis request and request-local execution
        context.

        The executor must cooperate with workload
        reservations and execution deadline checks.

        No fallback to the legacy executor or mock
        inference is permitted.
        """

        if not self.can_predict_bounded():
            raise ModelUnavailableError(
                "Bounded model inference is unavailable."
            )

        if not isinstance(
            model_input,
            AnalysisRequestSchema,
        ):
            raise TypeError(
                "A validated analysis request is required."
            )

        if not isinstance(
            context,
            ExecutionContext,
        ):
            raise TypeError(
                "A valid execution context is required."
            )

        result = execute_bounded_model_prediction(
            executor=self.bounded_executor,
            model=self.model,
            request=model_input,
            context=context,
            expected_errors=self.expected_execution_errors,
        )

        if not isinstance(result, dict):
            raise PredictionOutputError(
                "Bounded model executor returned an invalid result."
            )

        return result

    def shutdown(self) -> None:
        """
        Release the model reference and disable readiness.
        """

        self.model = None
        self.is_initialized = False
        self.initialization_state = "shutdown"

        logger.info(
            "Model adapter shutdown completed",
            extra={
                "event": "model_shutdown_completed",
            },
        )


model_adapter = ModelAdapter()
