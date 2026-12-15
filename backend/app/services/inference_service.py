
from typing import Callable

from backend.app.schemas.analysis import AnalysisRequestSchema
from backend.app.services.mock_inference import generate_mock_prediction

from backend.app.services.request_context import build_request_context

class InferenceError(Exception):
    """Raised when the inference service cannot complete a prediction."""


class InferenceService:
    """
    Coordinates prediction execution through a replaceable inference adapter.

    The default adapter is mock-only. No real ML model is executed.
    """

    def __init__(
        self,
        predictor: Callable[[AnalysisRequestSchema], dict] = generate_mock_prediction,
    ):
        self.predictor = predictor


    def predict(self, request: AnalysisRequestSchema) -> dict:
      """ Execute the configured predictor and preserve the effective geospatial request context."""

      request_context = build_request_context(request)

      result = self.predictor(request)

      return {
        **result,
        "request_context": request_context,
      }



inference_service = InferenceService()
