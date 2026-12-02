from copy import deepcopy
from typing import Any

from backend.app.schemas.analysis import (
    AnalysisRequestSchema,
)

from backend.app.schemas.geospatial_response import (
    SpatialPredictionResponseSchema,
)

from backend.app.schemas.prediction import (
    PredictionIdentitySchema,
)

from backend.app.services.inference_exceptions import (
    PredictionOutputError,
)


def format_frontend_result(
    result: dict[str, Any],
    request: AnalysisRequestSchema,
) -> dict[str, Any]:
    """
    Adapt backend prediction results to the frontend
    contract without modifying the original result.

    Mock and synthetic results never generate fake
    geospatial features or scientific metrics.
    """

    try:
        return _format_result(
            result,
            request,
        )

    except (
        ValueError,
        TypeError,
        KeyError,
        OverflowError,
    ) as exc:
        raise PredictionOutputError(
            "Frontend response formatting failed."
        ) from exc


def _format_result(
    result: dict[str, Any],
    request: AnalysisRequestSchema,
) -> dict[str, Any]:

    identity = (
        PredictionIdentitySchema.model_validate(
            result
        )
    )

    payload = {
        "job_id": identity.job_id,
        "prediction_type": (
            identity.prediction_type
        ),
        "is_mock": identity.is_mock,
        "inference_status": (
            identity.inference_status
        ),
        "request_context": deepcopy(
            result.get("request_context", {})
        ),
        "artifacts": {},
    }

    if identity.prediction_type in (
        "MOCK_ONLY",
        "SYNTHETIC_TEST_ONLY",
    ):

        payload.update({
            "message": (
                "Simulated result. No verified trained "
                "model prediction is available."
            ),
            "metadata": {
                "dataset_id": request.dataset_id,
                "sensor_name": request.sensor_name,
                "sensor": request.sensor_name,
                "scene_id": request.scene_id,
                "tile_id": request.tile_id,
                "bounding_box": request.bounding_box,
                "crs": request.crs,
                "model_name": None,
                "model_version": None,
                "execution_device": None,
                "labels_confirmed": False,
                "is_mock": True,
                "patch_count": 0,
                "mapped_feature_count": 0,
                "unmapped_feature_count": 0,
            },
            "metrics": None,
            "features": [],
        })

        return payload

    if identity.prediction_type != "MODEL_INFERENCE":
        raise ValueError(
            "Unsupported prediction provenance."
        )

    spatial = (
        SpatialPredictionResponseSchema.model_validate({
            "metadata": result["metadata"],
            "metrics": result["metrics"],
            "features": result["features"],
        }).model_dump(mode="json")
    )

    metadata = spatial["metadata"]

    metadata["sensor"] = metadata["sensor_name"]

    metrics = spatial["metrics"]

    metrics["score_type"] = "softmax_score"

    # This alias is for frontend compatibility.
    # It does not imply calibrated confidence.
    metrics["mean_confidence"] = metrics["mean_score"]

    if not request.include_uncertainty:
        metrics["mean_uncertainty"] = None

    for feature in spatial["features"]:

        properties = feature["properties"]

        properties["class"] = properties["label"]

        properties["score_type"] = "softmax_score"

        properties["_isMock"] = False

        properties["metadata"]["sensor"] = (
            metadata["sensor_name"]
        )

        if not request.include_uncertainty:
            properties["uncertainty"] = None

    payload.update(spatial)

    return payload
