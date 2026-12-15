
from datetime import datetime, timezone
from math import isfinite
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from backend.app.core.config import settings



class AnalysisRequestSchema(BaseModel):
    """Validation schema for incoming inference requests."""
    model_config = ConfigDict(extra="forbid")

    dataset_id: str | None = Field(
        default=None,
        description="Identifier of a pre-registered dataset",
    )

    sensor_name: str | None = Field(
        default=None,
        description="Target hyperspectral sensor name",
    )

    bounding_box: list[float] | None = Field(
        default=None,
        min_length=4,
        max_length=4,
        description=(
            "Bounding box [min_lon, min_lat, max_lon, max_lat] "
            "in EPSG:4326"
        ),
    )

    include_uncertainty: bool = Field(
        default=True,
        description="Whether uncertainty estimation should be included",
    )

    # Geospatial request fields

    crs: Literal["EPSG:4326"] = Field(
        default="EPSG:4326",
        description="Coordinate reference system of the request",
    )

    scene_id: str | None = Field(
        default=None,
        min_length=1,
        description="Optional source scene identifier",
    )

    tile_id: str | None = Field(
        default=None,
        min_length=1,
        description="Optional source tile identifier",
    )

    max_tiles: int = Field(
        default=settings.DEFAULT_MAX_TILES,
        ge=1,
        le=settings.MAX_ALLOWED_TILES,
        strict=True,
        description="Maximum number of tiles requested for analysis",
    )

    @field_validator(
        "dataset_id",
        "sensor_name",
        "scene_id",
        "tile_id",
    )
    @classmethod
    def validate_optional_identifiers(cls, value):
        if value is None:
            return value

        value = value.strip()

        if not value:
            raise ValueError(
                "Identifier cannot be empty or whitespace"
            )

        return value

    @field_validator("bounding_box")
    @classmethod
    def validate_bounding_box_coordinates(cls, value):
        if value is None:
            return value

        if not all(isfinite(coordinate) for coordinate in value):
            raise ValueError(
                "Bounding box coordinates must be finite numbers"
            )

        min_lon, min_lat, max_lon, max_lat = value

        if not -180 <= min_lon <= 180:
            raise ValueError(
                "Longitude must be between -180 and 180"
            )

        if not -180 <= max_lon <= 180:
            raise ValueError(
                "Longitude must be between -180 and 180"
            )

        if not -90 <= min_lat <= 90:
            raise ValueError(
                "Latitude must be between -90 and 90"
            )

        if not -90 <= max_lat <= 90:
            raise ValueError(
                "Latitude must be between -90 and 90"
            )

        if min_lon >= max_lon:
            raise ValueError(
                "min_lon must be less than max_lon"
            )

        if min_lat >= max_lat:
            raise ValueError(
                "min_lat must be less than max_lat"
            )

        return value


class PredictionMetricsSchema(BaseModel):
    """Validation schema for prediction summary metrics."""

    dominant_class: str = Field(
        ...,
        min_length=1,
        description="Dominant predicted category; classification taxonomy TBD",
    )

    class_distribution: dict[str, float] = Field(
        ...,
        description="Coverage distribution across predicted classes",
    )

    mean_confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
    )

    mean_uncertainty: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
    )

    @field_validator("dominant_class")
    @classmethod
    def validate_dominant_class(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Dominant class cannot be empty")

        return value

    @field_validator("class_distribution")
    @classmethod
    def validate_class_distribution(cls, value):
        for class_name, score in value.items():
            if not class_name.strip():
                raise ValueError("Class names cannot be empty")

            if not isfinite(score) or not 0.0 <= score <= 1.0:
                raise ValueError(
                    "Class distribution values must be finite numbers between 0 and 1"
                )

        return value

    @field_validator("mean_confidence", "mean_uncertainty")
    @classmethod
    def validate_finite_metrics(cls, value):
        if value is not None and not isfinite(value):
            raise ValueError("Prediction metrics must be finite numbers")

        return value


class StandardResponseEnvelope(BaseModel):
    """Standard envelope for successful API responses."""

    status: str = Field(
        default="success",
        min_length=1,
        description="Response status",
    )

    timestamp: datetime = Field(
        ...,
        description="ISO 8601 timestamp in UTC",
    )

    job_id: str = Field(
        ...,
        min_length=1,
        description="Unique analysis task identifier",
    )

    data: dict[str, Any] = Field(
        ...,
        description="Validated response payload",
    )

    @field_validator("status", "job_id")
    @classmethod
    def validate_non_empty_strings(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Value cannot be empty or whitespace")

        return value

    @field_validator("timestamp")
    @classmethod
    def validate_timestamp_timezone(cls, value):
        if (
            value.tzinfo is None
            or value.utcoffset() != timezone.utc.utcoffset(value)
        ):
            raise ValueError("Timestamp must include a UTC timezone")

        return value
