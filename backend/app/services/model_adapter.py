from pathlib import Path
from typing import Any

from backend.app.core.config import settings


class ModelAdapter:
    """
    Provides an interface for loading and executing a real ML model.

    This adapter does not implement mock predictions.
    A real model must be configured and successfully loaded
    before the adapter reports itself as ready.
    """

    def __init__(
        self,
        artifact_path: str | None = settings.MODEL_ARTIFACT_PATH,
        device: str = settings.MODEL_DEVICE,
    ):
        self.artifact_path = artifact_path
        self.device = device
        self.model: Any = None
        self.is_initialized = False

    def initialize(self) -> bool:
        """
        Check whether the configured model artifact is available.

        Actual model loading will be implemented after the ML
        team confirms the model framework and loading interface.
        """
        self.is_initialized = False
        self.model = None

        if not self.artifact_path:
            return False

        artifact = Path(self.artifact_path)

        if not artifact.exists() or not artifact.is_file():
            return False

        # Artifact exists, but loading is not implemented yet.
        # Do not mark the model as ready without actual loading.
        return False

    def is_ready(self) -> bool:
        """Return True only when a real model is initialized."""
        return self.is_initialized and self.model is not None

    def predict(self, model_input: Any) -> Any:
        """
        Execute inference using the initialized real model.

        Raises:
            RuntimeError: If the model is not ready.
        """
        if not self.is_ready():
            raise RuntimeError(
                "Model is not ready. Real inference cannot be executed."
            )

        raise NotImplementedError(
            "Model prediction interface is pending ML team confirmation."
        )
model_adapter = ModelAdapter()