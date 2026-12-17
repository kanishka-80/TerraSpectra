from pathlib import Path
from typing import Any, Callable, Literal

from backend.app.core.config import settings
from backend.app.core.logging_config import get_logger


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


ModelLoader = Callable[[Path, str], Any]


class ModelAdapter:
    """
    Manages model initialization and resource lifecycle.

    Model loading is dependency-injected so that the backend
    does not depend directly on an unconfirmed ML framework
    or checkpoint format.
    """

    def __init__(
        self,
        artifact_path: str | None = settings.MODEL_ARTIFACT_PATH,
        device: str = settings.MODEL_DEVICE,
        loader: ModelLoader | None = None,
    ):
        self.artifact_path = artifact_path
        self.device = device
        self.loader = loader

        self.model: Any = None
        self.is_initialized = False

        self.initialization_state: InitializationState = (
            "not_initialized"
        )

    def initialize(self) -> bool:
        """
        Initialize the configured model once.

        Return False when initialization cannot be completed.
        Never report readiness based only on file existence.
        """

        if self.is_ready():
            return True

        self.model = None
        self.is_initialized = False
        self.initialization_state = "initializing"

        logger.info(
            "Model initialization started",
            extra={"event": "model_initialization_started"},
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
        Return whether the model object is initialized.

        This does not guarantee end-to-end inference readiness.
        """

        return (
            self.is_initialized
            and self.model is not None
        )

    def predict(self, model_input: Any) -> Any:
        """
        Execute prediction through the future approved
        model inference interface.
        """

        if not self.is_ready():
            raise RuntimeError(
                "Model is not ready. Real inference cannot be executed."
            )

        raise NotImplementedError(
            "Model prediction interface is pending ML team confirmation."
        )

    def shutdown(self) -> None:
        """
        Release the adapter's reference to the loaded model.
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
