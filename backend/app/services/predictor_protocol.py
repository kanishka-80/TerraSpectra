from typing import Any, Protocol

from backend.app.schemas.analysis import AnalysisRequestSchema


class ModelPredictor(Protocol):
    """
    Standard callable interface for model prediction adapters.

    Implementations receive the complete validated analysis request
    and return a prediction result dictionary.

    Dataset retrieval, preprocessing, tensor preparation and model
    execution remain responsibilities of the injected predictor
    and its approved upstream dependencies.

    This protocol does not establish production model readiness.
    """

    def __call__(
        self,
        request: AnalysisRequestSchema,
        /,
    ) -> dict[str, Any]:
        """
        Execute prediction for a validated analysis request.
        """
        ...