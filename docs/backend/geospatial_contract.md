
# TerraSpectra Backend Geospatial Contract

## Document Information

- Project: TerraSpectra
- Owner: Kanishka — Backend Engineer
- Milestone: Week 2, Day 5
- Status: Implemented and tested — provisional integration contract
- Inference mode: Mock only

## 1. Purpose

This document defines the backend contract for preserving
geospatial request information throughout the analysis
request-response lifecycle.

The implementation supports:

- Dataset and sensor identifiers
- Scene and tile references
- WGS84 bounding boxes
- Configurable requested tile limits
- Geospatial metadata validation
- Effective request context preservation
- Rejection of unsupported request fields

## 2. Supported API Endpoint

POST /api/v1/predictions

The endpoint currently executes mock inference.

The proposed POST /api/v1/analyze endpoint has not yet
been implemented.

## 3. Analysis Request Contract

| Field | Type | Default | Required |
|---|---|---|---|
| dataset_id | string or null | null | No |
| sensor_name | string or null | null | No |
| scene_id | string or null | null | No |
| tile_id | string or null | null | No |
| bounding_box | array or null | null | No |
| crs | string | EPSG:4326 | No |
| max_tiles | integer | 50 | No |
| include_uncertainty | boolean | true | No |

### Bounding Box Format

[min_lon, min_lat, max_lon, max_lat]

Coordinate reference system: EPSG:4326.

Coordinate order: longitude, latitude.

Validation rules:

- Exactly four finite numeric values.
- Longitude must be between -180 and 180.
- Latitude must be between -90 and 90.
- Minimum longitude must be less than maximum longitude.
- Minimum latitude must be less than maximum latitude.
- Unsupported request CRS values are rejected.

Antimeridian-crossing bounding boxes are not supported
by the current validation rules.

## 4. Geospatial Metadata Schema

Implementation:

backend/app/schemas/geospatial.py

Schema: GeospatialMetadataSchema

| Field | Type | Purpose |
|---|---|---|
| scene_id | string | Source scene identifier |
| tile_id | string | Source tile identifier |
| patch_id | string | Individual patch identifier |
| source_id | string | Original source reference |
| source_crs | string | Original raster CRS |
| crs | string | Visualization CRS, EPSG:4326 |
| spatial_resolution_m | float | Positive spatial resolution |
| center_coords | array | WGS84 longitude and latitude |
| row | integer | Source raster row |
| column | integer | Source raster column |
| dataset_index | integer | Dataset sample index |

All metadata fields except the default visualization CRS
may be null or omitted.

Validation rules:

- Identifiers cannot be empty or whitespace-only.
- Spatial resolution must be positive and finite.
- Center coordinates must contain two finite values.
- Longitude and latitude must be within valid ranges.
- Raster indices must be non-negative integers.
- Unsupported metadata fields are rejected.

The source CRS is preserved separately from the
visualization CRS.

Coordinate range validation does not prove that coordinates
were correctly transformed from the source raster CRS.

The schema does not perform coordinate transformation or
validate the source CRS against a CRS registry.

## 5. Request Resource Limits

Configuration:

backend/app/core/config.py

DEFAULT_MAX_TILES = 50
MAX_ALLOWED_TILES = 50

Rules:

- Both configuration values must be positive integers.
- DEFAULT_MAX_TILES cannot exceed MAX_ALLOWED_TILES.
- Requested max_tiles must be a strict integer.
- Requested max_tiles must be between 1 and the configured
  maximum.
- Invalid requests are rejected during schema validation.

These values can be configured through environment
variables before application initialization.

The default maximum of 50 is provisional and requires
team confirmation.

The requested tile limit is not the same as the ML
inference batch size or total patch count.

Actual tile retrieval, patch processing and memory limits
are not yet enforced.

## 6. Unsupported Inline Raster Data

AnalysisRequestSchema rejects unknown request fields.

Examples of unsupported fields:

- raster
- raster_data
- patches
- pixel_values

Large hyperspectral arrays should not be transmitted
through the current analysis request schema.

Dataset and tile references should be used instead.

The final storage reference and URI contract is pending
data pipeline confirmation.

Schema validation does not replace an HTTP request
body size limit.

## 7. Request Context Service

Implementation:

backend/app/services/request_context.py

Function:

build_request_context(request)

The service preserves:

- dataset_id
- sensor_name
- scene_id
- tile_id
- bounding_box
- crs
- max_tiles
- include_uncertainty

The bounding box is copied to avoid accidental mutation
of the original request list.

Missing identifiers remain null.

The backend does not generate scene or tile identifiers
or assume that dataset_id and scene_id are equivalent.

## 8. Inference Service Integration

Implementation:

backend/app/services/inference_service.py

The inference service builds the request context and
executes the configured predictor.

The predictor result is returned with an additional
request_context field.

The original predictor result dictionary is not mutated.

The request_context key is owned by the inference service.

## 9. Input Summary vs Request Context

input_summary:

Contains explicitly submitted, validated, non-null
request fields.

request_context:

Contains effective request settings, including default
values and missing identifiers represented as null.

These fields serve different purposes and should not
be treated as identical.

## 10. Error Handling

Invalid analysis requests return HTTP 422.

Examples:

- Invalid bounding box
- Unsupported CRS
- Invalid max_tiles
- Blank identifiers
- Unsupported inline raster fields

## 11. Testing

Dedicated test file:

backend/tests/test_geospatial_metadata.py

Verification results:

- Existing backend tests: 56 passed
- New geospatial tests: 54 passed
- Total backend tests: 110 passed
- Failed tests: 0

Coverage includes metadata validation, serialization,
resource limit validation, request context preservation,
bounding box mutation protection, API round-trip
verification and invalid request rejection.

One existing Starlette TestClient dependency deprecation
warning remains.

## 12. Current Limitations

The backend does not currently provide:

- Real hyperspectral inference
- Verified source raster metadata retrieval
- CRS transformation
- Actual tile processing enforcement
- Total patch count enforcement
- HTTP request body size enforcement
- Final dataset storage reference resolution
- Per-patch prediction metadata integration
- GeoJSON prediction geometry generation
- Production pesticide recommendations

The GeospatialMetadataSchema is currently a standalone
validated schema and is not connected to a real
data provider.

Mock responses must not be presented as actual crop
disease predictions.

## 13. Team Dependencies

### Frontend — Ritvik

Confirm:

- Final analysis endpoint
- Request field compatibility
- request_context response field
- Maximum requested tile count
- GeoJSON point feature representation

### ML Model — Harsh

Confirm:

- Final model input contract
- Patch metadata output structure
- Coordinate CRS consistency
- Confirmed class labels
- Trained checkpoint availability
- Total patch processing constraints

### Data Pipeline — Khushi

Confirm:

- Scene, tile and patch identifier conventions
- Dataset storage and reference format
- Source raster CRS
- Affine transformation representation
- Native raster coordinates
- Verified WGS84 center coordinates
- Tile dimensions and patch generation limits

## 14. Implementation Status

Backend request validation and mock request-response
geospatial context preservation are implemented and tested.

Real data and ML integration remain pending.

This contract is provisional until confirmed by the
frontend and ML team members.

## Week 3 Day 5 - Geospatial Response Formatting

The backend now provides structured metadata, prediction
metrics and GeoJSON Point features for validated model-shaped
prediction responses.

Geometry requires explicitly verified EPSG:4326 coordinates.
Missing or unverified coordinates produce null geometry.

Existing prediction fields and simulated responses remain
backward compatible.

See geospatial_response.md for the response contract,
verification results and remaining integration limitations.

Verification: 32 new tests and 308 total backend tests passed.
