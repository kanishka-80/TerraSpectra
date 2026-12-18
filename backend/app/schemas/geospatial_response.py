
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
)

from backend.app.schemas.geospatial import (
    GeospatialMetadataSchema,
)

from backend.app.schemas.prediction import (
    NonEmptyString,
    NonNegativeInteger,
    Probability,
)


Longitude = Annotated[
    float,
    Field(
        strict=True,
        ge=-180,
        le=180,
        allow_inf_nan=False,
    ),
]

Latitude = Annotated[
    float,
    Field(
        strict=True,
        ge=-90,
        le=90,
        allow_inf_nan=False,
    ),
]


class PointGeometrySchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["Point"] = "Point"

    coordinates: tuple[Longitude, Latitude]


class SpatialFeaturePropertiesSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sample_index: NonNegativeInteger

    class_id: NonNegativeInteger

    label: NonEmptyString

    score: Probability

    score_type: Literal["softmax_probability"] = (
        "softmax_probability"
    )

    scores: dict[NonEmptyString, Probability]

    uncertainty: Probability | None = None

    scene_id: NonEmptyString | None = None

    tile_id: NonEmptyString | None = None

    patch_id: NonEmptyString | None = None

    metadata: GeospatialMetadataSchema

    is_mock: StrictBool

    coordinate_status: Literal[
        "verified",
        "unverified",
        "unavailable",
    ]


class SpatialFeatureSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["Feature"] = "Feature"

    id: NonEmptyString

    geometry: PointGeometrySchema | None = None

    properties: SpatialFeaturePropertiesSchema


class SpatialMetricsSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dominant_class: NonEmptyString

    class_distribution: dict[
        NonEmptyString,
        Probability,
    ]

    mean_score: Probability

    score_type: Literal["softmax_probability"] = (
        "softmax_probability"
    )

    mean_uncertainty: Probability | None = None


class SpatialResponseMetadataSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: NonEmptyString | None = None

    sensor_name: NonEmptyString | None = None

    scene_id: NonEmptyString | None = None

    tile_id: NonEmptyString | None = None

    scene_ids: list[NonEmptyString] = Field(
        default_factory=list
    )

    tile_ids: list[NonEmptyString] = Field(
        default_factory=list
    )

    bounding_box: list[float] | None = None

    crs: Literal["EPSG:4326"] = "EPSG:4326"

    model_name: NonEmptyString

    model_version: NonEmptyString

    execution_device: NonEmptyString | None = None

    labels_confirmed: StrictBool = False

    is_mock: StrictBool

    patch_count: NonNegativeInteger

    mapped_feature_count: NonNegativeInteger

    unmapped_feature_count: NonNegativeInteger


class SpatialPredictionResponseSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    metadata: SpatialResponseMetadataSchema

    metrics: SpatialMetricsSchema

    features: list[SpatialFeatureSchema]
