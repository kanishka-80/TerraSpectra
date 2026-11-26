
from typing import Any

from backend.app.schemas.analysis import AnalysisRequestSchema


def build_request_context(
    request: AnalysisRequestSchema,
) -> dict[str, Any]:
    """
    Build the effective geospatial context for an analysis request.

    Preserves validated request identifiers, spatial extent,
    coordinate reference system and resource limits.

    This function does not resolve datasets, retrieve tiles,
    transform coordinates or execute model inference.
    """

    return {
        "dataset_id": request.dataset_id,
        "sensor_name": request.sensor_name,
        "scene_id": request.scene_id,
        "tile_id": request.tile_id,
        "bounding_box": (
            list(request.bounding_box)
            if request.bounding_box is not None
            else None
        ),
        "crs": request.crs,
        "max_tiles": request.max_tiles,
        "include_uncertainty": request.include_uncertainty,
    }
