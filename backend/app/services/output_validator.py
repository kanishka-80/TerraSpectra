import json
from typing import Any, Literal

from backend.app.schemas.prediction import (
    ModelPredictionOutputSchema,
    PredictionIdentitySchema,
)


def validate_prediction_output(
    result: dict[str, Any],
    mode: Literal["mock", "model"],
) -> None:
    """
    Validate prediction structure, execution provenance
    and JSON serialization safety.

    Validation does not modify the original result.

    Successful validation does not establish trained
    model authenticity or scientific accuracy.
    """

    if not isinstance(result, dict):
        raise TypeError(
            "Prediction output must be a dictionary."
        )

    identity = PredictionIdentitySchema.model_validate(
        result
    )

    prediction_type = identity.prediction_type

    if mode == "mock":
        if prediction_type == "MODEL_INFERENCE":
            raise ValueError(
                "Model output is not permitted in mock mode."
            )

    elif mode == "model":
        if prediction_type == "MOCK_ONLY":
            raise ValueError(
                "Mock fallback is not permitted in model mode."
            )

    else:
        raise ValueError(
            "Unsupported inference mode."
        )

    if prediction_type == "MODEL_INFERENCE":
        ModelPredictionOutputSchema.model_validate(
            result
        )

    # Validate the original output, including additional
    # metadata that is not covered by the Pydantic schema.
    json.dumps(
        result,
        allow_nan=False,
    )