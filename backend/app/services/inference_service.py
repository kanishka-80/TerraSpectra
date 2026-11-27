from time import perf_counter
from typing import Callable

from backend.app.core.logging_config import get_logger
from backend.app.schemas.analysis import AnalysisRequestSchema
from backend.app.services.mock_inference import generate_mock_prediction
from backend.app.services.request_context import build_request_context


logger = get_logger("inference")


class InferenceError(Exception):
    """Raised when the inference service cannot complete a prediction."""


class InferenceService:
    """
    Coordinates prediction execution through a replaceable inference adapter.

    The default adapter is mock-only. No real ML model is executed.
    """

    def __init__(
        self,
        predictor: Callable[
            [AnalysisRequestSchema], dict
        ] = generate_mock_prediction,
    ):
        self.predictor = predictor

    def predict(
        self,
        request: AnalysisRequestSchema,
    ) -> dict:
        """
        Execute the configured predictor, preserve geospatial
        request context and record inference lifecycle events.
        """

        start_time = perf_counter()

        logger.info(
            "Inference execution started",
            extra={
                "event": "inference_started",
            },
        )

        try:
            request_context = build_request_context(request)

            result = self.predictor(request)

            response = {
                **result,
                "request_context": request_context,
            }

        except Exception as exc:
            logger.error(
                "Inference execution failed",
                extra={
                    "event": "inference_failed",
                    "error_type": type(exc).__name__,
                    "duration_ms": round(
                        (perf_counter() - start_time) * 1000,
                        2,
                    ),
                },
            )

            raise

        log_context = {
            "event": "inference_completed",
            "duration_ms": round(
                (perf_counter() - start_time) * 1000,
                2,
            ),
        }

        for field in (
            "job_id",
            "prediction_type",
            "is_mock",
            "inference_status",
        ):
            if field in result:
                log_context[field] = result[field]

        logger.info(
            "Inference execution completed",
            extra=log_context,
        )

        return response


inference_service = InferenceService()