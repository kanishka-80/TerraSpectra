from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StringConstraints,
    model_validator,
)


NonEmptyString = Annotated[
    str,
    StringConstraints(
        strict=True,
        strip_whitespace=True,
        min_length=1,
    ),
]

Probability = Annotated[
    float,
    Field(
        strict=True,
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
    ),
]

FiniteNumber = Annotated[
    float,
    Field(
        strict=True,
        allow_inf_nan=False,
    ),
]

NonNegativeInteger = Annotated[
    int,
    Field(
        strict=True,
        ge=0,
    ),
]


class PredictionIdentitySchema(BaseModel):
    """
    Validate prediction identity and execution provenance.

    Synthetic test results must remain explicitly
    distinguishable from model inference results.
    """

    model_config = ConfigDict(extra="allow")

    job_id: NonEmptyString

    prediction_type: Literal[
        "MOCK_ONLY",
        "SYNTHETIC_TEST_ONLY",
        "MODEL_INFERENCE",
    ]

    is_mock: StrictBool

    inference_status: Literal[
        "simulated",
        "completed",
    ]

    @model_validator(mode="after")
    def validate_provenance(self):
        if self.prediction_type == "MODEL_INFERENCE":
            if self.is_mock:
                raise ValueError(
                    "Model inference provenance is inconsistent."
                )

            if self.inference_status != "completed":
                raise ValueError(
                    "Model inference must be completed."
                )

        else:
            if not self.is_mock:
                raise ValueError(
                    "Simulated output must be marked as mock."
                )

            if self.inference_status != "simulated":
                raise ValueError(
                    "Simulated output status is inconsistent."
                )

        return self


class SamplePredictionSchema(BaseModel):
    """
    Validate one model prediction without assuming
    a confirmed production class taxonomy.
    """

    model_config = ConfigDict(extra="allow")

    sample_index: NonNegativeInteger

    predicted_class_id: NonNegativeInteger

    predicted_class_name: NonEmptyString

    logits: Annotated[
        list[FiniteNumber],
        Field(min_length=1),
    ]

    probabilities: Annotated[
        dict[NonEmptyString, Probability],
        Field(min_length=1),
    ]

    confidence: Probability

    uncertainty: Probability | None = None

    @model_validator(mode="after")
    def validate_prediction_consistency(self):
        if len(self.logits) != len(self.probabilities):
            raise ValueError(
                "Logit and probability dimensions differ."
            )

        probability_sum = sum(
            self.probabilities.values()
        )

        if abs(probability_sum - 1.0) > 1e-5:
            raise ValueError(
                "Probabilities must sum to one."
            )

        if self.predicted_class_id >= len(self.logits):
            raise ValueError(
                "Predicted class ID is outside output dimensions."
            )

        if self.predicted_class_name not in self.probabilities:
            raise ValueError(
                "Predicted class is missing from probabilities."
            )

        predicted_probability = self.probabilities[
            self.predicted_class_name
        ]

        if abs(
            self.confidence - predicted_probability
        ) > 1e-5:
            raise ValueError(
                "Confidence does not match predicted probability."
            )

        if abs(
            predicted_probability
            - max(self.probabilities.values())
        ) > 1e-5:
            raise ValueError(
                "Predicted class is not a maximum-probability class."
            )

        return self


class ModelPredictionOutputSchema(
    PredictionIdentitySchema
):
    """
    Validate model prediction output structure.

    Successful schema validation does not prove
    checkpoint authenticity or scientific accuracy.
    """

    prediction_type: Literal["MODEL_INFERENCE"]

    is_mock: Literal[False]

    inference_status: Literal["completed"]

    model_name: NonEmptyString

    model_version: NonEmptyString

    dominant_predicted_class: NonEmptyString

    class_distribution: Annotated[
        dict[NonEmptyString, Probability],
        Field(min_length=1),
    ]

    mean_confidence: Probability

    mean_uncertainty: Probability | None = None

    predictions: Annotated[
        list[SamplePredictionSchema],
        Field(min_length=1),
    ]

    @model_validator(mode="after")
    def validate_summary(self):
        sample_indices = [
            prediction.sample_index
            for prediction in self.predictions
        ]

        if len(sample_indices) != len(set(sample_indices)):
            raise ValueError(
                "Duplicate sample indices are not permitted."
            )

        distribution_sum = sum(
            self.class_distribution.values()
        )

        if abs(distribution_sum - 1.0) > 1e-5:
            raise ValueError(
                "Class distribution must sum to one."
            )

        if (
            self.dominant_predicted_class
            not in self.class_distribution
        ):
            raise ValueError(
                "Dominant class is missing from distribution."
            )

        return self