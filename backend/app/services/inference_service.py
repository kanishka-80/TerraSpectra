
from time import perf_counter
from typing import Literal

from backend.app.core.logging_config import get_logger
from backend.app.schemas.analysis import AnalysisRequestSchema
from backend.app.services.inference_exceptions import (
    InferenceError,
    PredictionOutputError,
)
from backend.app.services.mock_inference import (
    generate_mock_prediction,
)
from backend.app.services.output_validator import (
    validate_prediction_output,
)
from backend.app.services.predictor_protocol import (
    ModelPredictor,
)
from backend.app.services.request_context import (
    build_request_context,
)
from backend.app.services.result_formatter import (
    format_prediction_result,
)


logger = get_logger("inference")

InferenceMode = Literal["mock", "model"]


class InferenceService:
    """
    Coordinate prediction execution through an explicitly
    configured inference mode and replaceable predictor.

    Model mode never falls back automatically to mock
    inference.
    """

    def __init__(
        self,
        predictor: ModelPredictor | None = None,
        *,
        mode: InferenceMode = "mock",
        validate_output: bool = False,
    ):
        if mode not in ("mock", "model"):
            raise ValueError(
                "Unsupported inference mode."
            )

        if predictor is not None and not callable(predictor):
            raise TypeError(
                "Predictor must be callable."
            )

        if mode == "model" and predictor is None:
            raise InferenceError(
                "Model mode requires a configured predictor."
            )

        if (
            mode == "model"
            and predictor is generate_mock_prediction
        ):
            raise InferenceError(
                "Mock predictor cannot be used in model mode."
            )

        self.mode = mode
        self.validate_output = validate_output

        self.predictor = (
            predictor
            if predictor is not None
            else generate_mock_prediction
        )

    def predict(
        self,
        request: AnalysisRequestSchema,
    ) -> dict:
        """
        Execute inference, validate output, preserve request
        context, format geospatial results and record
        lifecycle events.
        """

        start_time = perf_counter()

        logger.info(
            "Inference execution started",
            extra={
                "event": "inference_started",
            },
        )

        try:
            request_context = build_request_context(
                request
            )

            result = self.predictor(request)

            if not isinstance(result, dict):
                raise PredictionOutputError(
                    "Predictor returned an invalid result."
                )

            response = {
                **result,
                "request_context": request_context,
            }

            if self.validate_output:
                try:
                    validate_prediction_output(
                        response,
                        self.mode,
                    )

                    response = format_prediction_result(
                        response,
                        request,
                    )

                    validate_prediction_output(
                        response,
                        self.mode,
                    )

                except (
                    ValueError,
                    TypeError,
                    OverflowError,
                    RecursionError,
                ) as exc:
                    raise PredictionOutputError(
                        "Prediction output validation failed."
                    ) from exc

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


inference_service = InferenceService(
    validate_output=True,
)
