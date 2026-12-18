
from typing import Any

from backend.app.schemas.analysis import (
    AnalysisRequestSchema,
)

from backend.app.schemas.geospatial import (
    GeospatialMetadataSchema,
)

from backend.app.schemas.geospatial_response import (
    PointGeometrySchema,
    SpatialFeaturePropertiesSchema,
    SpatialFeatureSchema,
    SpatialMetricsSchema,
    SpatialPredictionResponseSchema,
    SpatialResponseMetadataSchema,
)

from backend.app.schemas.prediction import (
    ModelPredictionOutputSchema,
)

from backend.app.services.inference_exceptions import (
    PredictionOutputError,
)


def _extract_spatial_metadata(
    prediction: dict[str, Any],
) -> tuple[GeospatialMetadataSchema, str]:

    raw = prediction.get("geospatial_metadata")

    if raw is None:
        return GeospatialMetadataSchema(), "unavailable"

    if not isinstance(raw, dict):
        raise ValueError(
            "Geospatial metadata must be a dictionary."
        )

    metadata = {
        key: raw[key]
        for key in GeospatialMetadataSchema.model_fields
        if key in raw
    }

    if "col" in raw:
        if (
            "column" in metadata
            and metadata["column"] != raw["col"]
        ):
            raise ValueError(
                "Conflicting column identifiers."
            )

        metadata["column"] = raw["col"]

    coordinates = raw.get("center_coords")

    if coordinates is None:
        metadata["center_coords"] = None

        return (
            GeospatialMetadataSchema.model_validate(
                metadata
            ),
            "unavailable",
        )

    verified = (
        raw.get("coordinates_verified") is True
        and raw.get("crs") == "EPSG:4326"
    )

    if not verified:
        metadata["center_coords"] = None

        # Preserve source CRS without treating projected
        # coordinates as frontend WGS84 coordinates.
        if (
            raw.get("crs") is not None
            and raw.get("crs") != "EPSG:4326"
        ):
            metadata.setdefault(
                "source_crs",
                raw["crs"],
            )

        metadata["crs"] = "EPSG:4326"

        return (
            GeospatialMetadataSchema.model_validate(
                metadata
            ),
            "unverified",
        )

    geometry = PointGeometrySchema(
        coordinates=coordinates
    )

    metadata["center_coords"] = list(
        geometry.coordinates
    )

    return (
        GeospatialMetadataSchema.model_validate(
            metadata
        ),
        "verified",
    )


def _format_model_prediction(
    result: dict[str, Any],
    request: AnalysisRequestSchema,
) -> dict[str, Any]:

    validated = ModelPredictionOutputSchema.model_validate(
        result
    )

    features = []
    scene_ids = set()
    tile_ids = set()

    for sample, raw_sample in zip(
        validated.predictions,
        result["predictions"],
    ):
        metadata, coordinate_status = (
            _extract_spatial_metadata(raw_sample)
        )

        geometry = None

        if coordinate_status == "verified":
            geometry = PointGeometrySchema(
                coordinates=metadata.center_coords
            )

        if metadata.scene_id is not None:
            scene_ids.add(metadata.scene_id)

        if metadata.tile_id is not None:
            tile_ids.add(metadata.tile_id)

        properties = SpatialFeaturePropertiesSchema(
            sample_index=sample.sample_index,
            class_id=sample.predicted_class_id,
            label=sample.predicted_class_name,
            score=sample.confidence,
            scores=sample.probabilities,
            uncertainty=(
                sample.uncertainty
                if request.include_uncertainty
                else None
            ),
            scene_id=metadata.scene_id,
            tile_id=metadata.tile_id,
            patch_id=metadata.patch_id,
            metadata=metadata,
            is_mock=validated.is_mock,
            coordinate_status=coordinate_status,
        )

        feature = SpatialFeatureSchema(
            id=(
                f"{validated.job_id}:"
                f"{sample.sample_index}"
            ),
            geometry=geometry,
            properties=properties,
        )

        features.append(feature)

    mapped_count = sum(
        feature.geometry is not None
        for feature in features
    )

    response_metadata = SpatialResponseMetadataSchema(
        dataset_id=request.dataset_id,
        sensor_name=request.sensor_name,
        scene_id=request.scene_id,
        tile_id=request.tile_id,
        scene_ids=sorted(scene_ids),
        tile_ids=sorted(tile_ids),
        bounding_box=request.bounding_box,
        model_name=validated.model_name,
        model_version=validated.model_version,
        execution_device=result.get("device"),
        labels_confirmed=(
            result.get("labels_confirmed") is True
        ),
        is_mock=validated.is_mock,
        patch_count=len(features),
        mapped_feature_count=mapped_count,
        unmapped_feature_count=(
            len(features) - mapped_count
        ),
    )

    metrics = SpatialMetricsSchema(
        dominant_class=(
            validated.dominant_predicted_class
        ),
        class_distribution=(
            validated.class_distribution
        ),
        mean_score=validated.mean_confidence,
        mean_uncertainty=(
            validated.mean_uncertainty
            if request.include_uncertainty
            else None
        ),
    )

    response = SpatialPredictionResponseSchema(
        metadata=response_metadata,
        metrics=metrics,
        features=features,
    )

    return response.model_dump(mode="json")


def format_prediction_result(
    result: dict[str, Any],
    request: AnalysisRequestSchema,
) -> dict[str, Any]:
    """
    Add validated geospatial response fields while
    preserving the existing prediction contract.

    Mock and synthetic test outputs remain unchanged.
    """

    if not isinstance(result, dict):
        raise PredictionOutputError(
            "Invalid prediction result."
        )

    if result.get("prediction_type") != "MODEL_INFERENCE":
        return dict(result)

    try:
        spatial_response = _format_model_prediction(
            result,
            request,
        )

        return {
            **result,
            **spatial_response,
        }

    except (
        ValueError,
        TypeError,
        KeyError,
        OverflowError,
    ) as exc:
        raise PredictionOutputError(
            "Geospatial response formatting failed."
        ) from exc
