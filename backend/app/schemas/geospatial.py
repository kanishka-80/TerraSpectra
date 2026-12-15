
from math import isfinite
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class GeospatialMetadataSchema(BaseModel):
    """
    Provisional metadata contract for source scenes,
    tiles and pixel-centered patches.

    Source CRS is preserved separately from frontend CRS.
    """

    model_config = ConfigDict(extra="forbid")

    scene_id: str | None = Field(default=None, min_length=1)

    tile_id: str | None = Field(default=None, min_length=1)

    patch_id: str | None = Field(default=None, min_length=1)

    source_id: str | None = Field(default=None, min_length=1)

    source_crs: str | None = Field(
        default=None,
        description="Original CRS of the source raster",
    )

    crs: Literal["EPSG:4326"] = Field(
        default="EPSG:4326",
        description="CRS used for frontend visualization",
    )

    spatial_resolution_m: float | None = Field(
        default=None,
        gt=0,
        allow_inf_nan=False,
    )

    center_coords: list[float] | None = Field(
        default=None,
        min_length=2,
        max_length=2,
        description="Verified WGS84 coordinates [longitude, latitude]",
    )

    row: int | None = Field(
        default=None,
        ge=0,
        strict=True,
    )

    column: int | None = Field(
        default=None,
        ge=0,
        strict=True,
    )

    dataset_index: int | None = Field(
        default=None,
        ge=0,
        strict=True,
    )

    @field_validator(
        "scene_id",
        "tile_id",
        "patch_id",
        "source_id",
        "source_crs",
    )
    @classmethod
    def validate_identifiers(cls, value):
        if value is None:
            return value

        value = value.strip()

        if not value:
            raise ValueError(
                "Metadata identifiers cannot be empty or whitespace"
            )

        return value

    @field_validator("center_coords")
    @classmethod
    def validate_center_coordinates(cls, value):
        if value is None:
            return value

        if not all(isfinite(coordinate) for coordinate in value):
            raise ValueError(
                "Center coordinates must be finite numbers"
            )

        longitude, latitude = value

        if not -180 <= longitude <= 180:
            raise ValueError(
                "Longitude must be between -180 and 180"
            )

        if not -90 <= latitude <= 90:
            raise ValueError(
                "Latitude must be between -90 and 90"
            )

        return value
