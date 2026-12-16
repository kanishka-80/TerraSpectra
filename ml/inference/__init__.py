"""TerraSpectra stabilized model-loading, checkpoint pairing, prediction, and backend adapter package."""

from .backend_adapter import BackendIntegrationError, TerraSpectraBackendPredictor
from .load_model import (
    CheckpointCompatibilityError,
    LoadedModelBundle,
    ModelConfigurationError,
    load_final_model_bundle,
    save_verified_checkpoint,
)
from .predict import PredictionError, predict_batch, predict_single
from .schemas import BatchPredictionResponse, SamplePrediction

__all__ = [
    "BackendIntegrationError",
    "BatchPredictionResponse",
    "CheckpointCompatibilityError",
    "LoadedModelBundle",
    "ModelConfigurationError",
    "PredictionError",
    "SamplePrediction",
    "TerraSpectraBackendPredictor",
    "load_final_model_bundle",
    "predict_batch",
    "predict_single",
    "save_verified_checkpoint",
]
