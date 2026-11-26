
import pytest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app.core.config import settings
from backend.app.main import app
from backend.app.schemas.analysis import AnalysisRequestSchema
from backend.app.schemas.geospatial import GeospatialMetadataSchema
from backend.app.services.request_context import build_request_context


client = TestClient(app)


# --------------------------------------------------
# 1. Geospatial metadata validation
# --------------------------------------------------


def test_valid_geospatial_metadata():
    metadata = GeospatialMetadataSchema(
        scene_id="SCENE_01",
        tile_id="TILE_001",
        patch_id="PATCH_001",
        source_id="SOURCE_01",
        source_crs="EPSG:32643",
        center_coords=[73.854, 18.520],
        spatial_resolution_m=10.0,
        row=10,
        column=20,
        dataset_index=0,
    )

    assert metadata.scene_id == "SCENE_01"
    assert metadata.tile_id == "TILE_001"
    assert metadata.patch_id == "PATCH_001"
    assert metadata.source_id == "SOURCE_01"
    assert metadata.source_crs == "EPSG:32643"
    assert metadata.crs == "EPSG:4326"
    assert metadata.center_coords == [73.854, 18.520]
    assert metadata.spatial_resolution_m == 10.0
    assert metadata.row == 10
    assert metadata.column == 20
    assert metadata.dataset_index == 0


def test_geospatial_metadata_serialization_round_trip():
    metadata = GeospatialMetadataSchema(
        scene_id="SCENE_01",
        tile_id="TILE_001",
        source_crs="EPSG:32643",
        center_coords=[73.854, 18.520],
    )

    serialized = metadata.model_dump_json()

    restored = GeospatialMetadataSchema.model_validate_json(
        serialized
    )

    assert restored == metadata


@pytest.mark.parametrize(
    "coordinates",
    [
        [181, 20],
        [-181, 20],
        [75, 91],
        [75, -91],
        [float("nan"), 20],
        [75, float("inf")],
        [75],
        [75, 20, 10],
    ],
)
def test_invalid_center_coordinates(coordinates):
    with pytest.raises(ValidationError):
        GeospatialMetadataSchema(
            center_coords=coordinates
        )


@pytest.mark.parametrize(
    "resolution",
    [
        0,
        -10,
        float("inf"),
        float("nan"),
    ],
)
def test_invalid_spatial_resolution(resolution):
    with pytest.raises(ValidationError):
        GeospatialMetadataSchema(
            spatial_resolution_m=resolution
        )


@pytest.mark.parametrize(
    "field",
    [
        "scene_id",
        "tile_id",
        "patch_id",
        "source_id",
        "source_crs",
    ],
)
def test_blank_metadata_identifiers(field):
    with pytest.raises(ValidationError):
        GeospatialMetadataSchema(
            **{field: "   "}
        )


@pytest.mark.parametrize(
    "field",
    [
        "row",
        "column",
        "dataset_index",
    ],
)
def test_negative_metadata_indices(field):
    with pytest.raises(ValidationError):
        GeospatialMetadataSchema(
            **{field: -1}
        )


def test_unsupported_metadata_crs():
    with pytest.raises(ValidationError):
        GeospatialMetadataSchema(
            crs="EPSG:32643"
        )


# --------------------------------------------------
# 2. Request validation and resource limits
# --------------------------------------------------


def test_default_request_tile_limit():
    request = AnalysisRequestSchema()

    assert request.max_tiles == settings.DEFAULT_MAX_TILES
    assert request.crs == "EPSG:4326"


@pytest.mark.parametrize(
    "max_tiles",
    [
        0,
        -1,
        settings.MAX_ALLOWED_TILES + 1,
        1.5,
        True,
        "10",
    ],
)
def test_invalid_request_tile_limits(max_tiles):
    with pytest.raises(ValidationError):
        AnalysisRequestSchema(
            max_tiles=max_tiles
        )


@pytest.mark.parametrize(
    "max_tiles",
    [
        1,
        settings.MAX_ALLOWED_TILES,
    ],
)
def test_valid_request_tile_limits(max_tiles):
    request = AnalysisRequestSchema(
        max_tiles=max_tiles
    )

    assert request.max_tiles == max_tiles


def test_unsupported_request_crs():
    with pytest.raises(ValidationError):
        AnalysisRequestSchema(
            crs="EPSG:32643"
        )


@pytest.mark.parametrize(
    "field",
    [
        "scene_id",
        "tile_id",
    ],
)
def test_blank_request_identifiers(field):
    with pytest.raises(ValidationError):
        AnalysisRequestSchema(
            **{field: "   "}
        )


@pytest.mark.parametrize(
    "field",
    [
        "raster",
        "raster_data",
        "patches",
        "pixel_values",
    ],
)
def test_inline_raster_fields_rejected(field):
    with pytest.raises(ValidationError):
        AnalysisRequestSchema(
            **{field: [[[0.1, 0.2]]]}
        )


# --------------------------------------------------
# 3. Request context preservation
# --------------------------------------------------


def test_default_request_context():
    request = AnalysisRequestSchema()

    context = build_request_context(request)

    assert context == {
        "dataset_id": None,
        "sensor_name": None,
        "scene_id": None,
        "tile_id": None,
        "bounding_box": None,
        "crs": "EPSG:4326",
        "max_tiles": settings.DEFAULT_MAX_TILES,
        "include_uncertainty": True,
    }


def test_request_context_preserves_identifiers():
    request = AnalysisRequestSchema(
        dataset_id="DATASET_01",
        sensor_name="AVIRIS-NG",
        scene_id="SCENE_01",
        tile_id="TILE_001",
        bounding_box=[73.85, 18.51, 73.86, 18.53],
        max_tiles=1,
        include_uncertainty=False,
    )

    context = build_request_context(request)

    assert context["dataset_id"] == "DATASET_01"
    assert context["sensor_name"] == "AVIRIS-NG"
    assert context["scene_id"] == "SCENE_01"
    assert context["tile_id"] == "TILE_001"
    assert context["bounding_box"] == request.bounding_box
    assert context["max_tiles"] == 1
    assert context["include_uncertainty"] is False


def test_request_context_bounding_box_is_independent():
    request = AnalysisRequestSchema(
        bounding_box=[73.85, 18.51, 73.86, 18.53]
    )

    context = build_request_context(request)

    context["bounding_box"][0] = 0

    assert request.bounding_box[0] == 73.85


# --------------------------------------------------
# 4. API geospatial integration
# --------------------------------------------------


def test_api_geospatial_round_trip():
    payload = {
        "dataset_id": "DATASET_01",
        "sensor_name": "AVIRIS-NG",
        "scene_id": "SCENE_01",
        "tile_id": "TILE_001",
        "bounding_box": [73.85, 18.51, 73.86, 18.53],
        "max_tiles": 1,
        "include_uncertainty": False,
    }

    response = client.post(
        "/api/v1/predictions",
        json=payload,
    )

    assert response.status_code == 200

    result = response.json()
    data = result["data"]
    context = data["request_context"]

    assert result["status"] == "success"
    assert result["job_id"] == data["job_id"]

    assert data["input_summary"] == payload

    assert context == {
        **payload,
        "crs": "EPSG:4326",
    }

    assert data["prediction_type"] == "MOCK_ONLY"
    assert data["is_mock"] is True
    assert data["inference_status"] == "simulated"


def test_api_preserves_explicit_default_fields():
    payload = {
        "crs": "EPSG:4326",
        "max_tiles": settings.DEFAULT_MAX_TILES,
    }

    response = client.post(
        "/api/v1/predictions",
        json=payload,
    )

    assert response.status_code == 200

    data = response.json()["data"]

    assert data["input_summary"] == payload
    assert data["request_context"]["crs"] == "EPSG:4326"
    assert (
        data["request_context"]["max_tiles"]
        == settings.DEFAULT_MAX_TILES
    )


@pytest.mark.parametrize(
    "payload",
    [
        {"max_tiles": 0},
        {"max_tiles": settings.MAX_ALLOWED_TILES + 1},
        {"max_tiles": 1.5},
        {"max_tiles": True},
        {"max_tiles": "10"},
        {"crs": "EPSG:32643"},
        {"scene_id": "   "},
        {"tile_id": "   "},
        {"bounding_box": [190, 20, 195, 25]},
        {"raster_data": [[[0.1, 0.2]]]},
    ],
)
def test_api_rejects_invalid_geospatial_requests(payload):
    response = client.post(
        "/api/v1/predictions",
        json=payload,
    )

    assert response.status_code == 422
