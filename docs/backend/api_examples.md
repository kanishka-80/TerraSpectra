
# TerraSpectra API Examples

## 1. Create Prediction

**Endpoint:** `POST /api/v1/predictions`

**Description:** Accepts analysis input and returns a simulated prediction response. This endpoint does not execute an actual machine learning model.

### Request Body

```json
{
  "dataset_id": "demo_dataset_001",
  "sensor_name": "Demo Sensor",
  "bounding_box": [
    75.8,
    22.6,
    75.9,
    22.7
  ],
  "include_uncertainty": true
}
```

### Request Field Details

| Field | Type | Description |
|---|---|---|
| dataset_id | string or null | Identifier of a registered dataset |
| sensor_name | string or null | Target hyperspectral sensor |
| bounding_box | array of 4 numbers or null | [min_lon, min_lat, max_lon, max_lat] |
| include_uncertainty | boolean | Whether uncertainty estimation is requested |

### Successful Response

**HTTP Status:** `200 OK`

```json
{
  "status": "success",
  "timestamp": "2026-11-18T08:16:23.249954Z",
  "job_id": "a90e0b20-7551-4505-bb7e-2ac9a1417f4f",
  "data": {
    "job_id": "a90e0b20-7551-4505-bb7e-2ac9a1417f4f",
    "prediction_type": "MOCK_ONLY",
    "is_mock": true,
    "message": "This is a simulated response. No ML model was executed.",
    "input_summary": {
      "dataset_id": "demo_dataset_001",
      "sensor_name": "Demo Sensor",
      "bounding_box": [
        75.8,
        22.6,
        75.9,
        22.7
      ],
      "include_uncertainty": true
    },
    "inference_status": "simulated"
  }
}
```

*Note: The timestamp and job ID above are from a sample API response. Actual values are generated for each request.*

### Response Field Details

| Field | Description |
|---|---|
| status | Overall API response status |
| timestamp | UTC response timestamp |
| job_id | Unique identifier for the request |
| data.prediction_type | Indicates the response is mock-only |
| data.is_mock | Confirms that the response is simulated |
| data.message | Explains that no ML model was executed |
| data.input_summary | Summary of the submitted input |
| data.inference_status | Current simulated inference status |

## 2. Validation Rules

- Bounding box must contain exactly four numeric coordinates.
- Longitude values must be between -180 and 180.
- Latitude values must be between -90 and 90.
- Minimum longitude must be less than maximum longitude.
- Minimum latitude must be less than maximum latitude.
- Invalid request data returns HTTP `422 Unprocessable Entity`.

## 3. Important Integration Note

This endpoint currently uses a mock prediction service.

The frontend must not interpret this response as a real crop-stress prediction or display it as an actual ML result.

Actual inference functionality will be integrated separately when the ML service becomes available.


---

## Week 2 Day 5 — Geospatial Analysis Example

### Endpoint

POST /api/v1/predictions

### Request

```json
{
  "dataset_id": "DATASET_01",
  "sensor_name": "AVIRIS-NG",
  "scene_id": "SCENE_01",
  "tile_id": "TILE_001",
  "bounding_box": [73.85, 18.51, 73.86, 18.53],
  "max_tiles": 1,
  "include_uncertainty": false
}
```

### Example Successful Response

HTTP 200

```json
{
  "status": "success",
  "timestamp": "2026-11-30T12:24:03.927710Z",
  "job_id": "example-job-id",
  "data": {
    "job_id": "example-job-id",
    "prediction_type": "MOCK_ONLY",
    "is_mock": true,
    "message": "This is a simulated response. No ML model was executed.",
    "input_summary": {
      "dataset_id": "DATASET_01",
      "sensor_name": "AVIRIS-NG",
      "scene_id": "SCENE_01",
      "tile_id": "TILE_001",
      "bounding_box": [73.85, 18.51, 73.86, 18.53],
      "max_tiles": 1,
      "include_uncertainty": false
    },
    "inference_status": "simulated",
    "request_context": {
      "dataset_id": "DATASET_01",
      "sensor_name": "AVIRIS-NG",
      "scene_id": "SCENE_01",
      "tile_id": "TILE_001",
      "bounding_box": [73.85, 18.51, 73.86, 18.53],
      "crs": "EPSG:4326",
      "max_tiles": 1,
      "include_uncertainty": false
    }
  }
}
```

The timestamp and job identifier are illustrative.
The dataset and spatial references are synthetic examples.

### Invalid Tile Limit

```json
{
  "max_tiles": 51
}
```

Expected status: HTTP 422 with the default maximum of 50.

### Unsupported CRS

```json
{
  "crs": "EPSG:32643"
}
```

Expected status: HTTP 422.

### Unsupported Inline Raster Payload

```json
{
  "raster_data": [[[0.1, 0.2]]]
}
```

Expected status: HTTP 422.

### Notes

- Bounding boxes use EPSG:4326 longitude-latitude order.
- The default requested tile limit is 50.
- Unknown request fields are rejected.
- Responses preserve effective request settings.
- Mock responses do not contain actual disease predictions.
- The proposed /api/v1/analyze endpoint is not yet available.


---

## Week 2 Day 6: Request Correlation and Error Responses

### Request Correlation Header

HTTP responses include a server-generated request ID.

Example response header:

```http
X-Request-ID: 1f3fc17d-0cff-4756-9259-dc6154be8aed
```

The identifier can be used to locate related backend
application logs.

Client-supplied request IDs are not reused.

### Successful Prediction

Endpoint:

    POST /api/v1/predictions

Example request:

```json
{
  "dataset_id": "DEMO_DATASET_01",
  "scene_id": "SCENE_01",
  "tile_id": "TILE_001",
  "max_tiles": 1
}
```

Expected HTTP status:

    200 OK

The existing prediction response envelope is preserved.

The response includes an X-Request-ID header.

The current default inference mode remains MOCK_ONLY.

### Sanitized Validation Error

Example request:

```json
{
  "max_tiles": 0
}
```

Expected HTTP status:

    422 Unprocessable Entity

Example response:

```json
{
  "status": "error",
  "message": "Request validation failed.",
  "code": "VALIDATION_ERROR",
  "details": [
    {
      "type": "greater_than_equal",
      "loc": ["body", "max_tiles"],
      "msg": "Value is below the permitted minimum."
    }
  ]
}
```

Raw input values and validation context are excluded.

Unknown field names may be replaced with unknown_field.

### Controlled Inference Failure

Expected HTTP status:

    503 Service Unavailable

```json
{
  "status": "error",
  "message": "Inference service is temporarily unavailable.",
  "code": "HTTP_503"
}
```

### Unexpected Server Error

Expected HTTP status:

    500 Internal Server Error

```json
{
  "status": "error",
  "message": "An unexpected server error occurred.",
  "code": "INTERNAL_SERVER_ERROR"
}
```

The tested HTTP 500 response includes X-Request-ID
for backend error correlation.

### Unknown Route

Expected HTTP status:

    404 Not Found

```json
{
  "status": "error",
  "message": "Not Found",
  "code": "HTTP_404"
}
```

### Frontend Error Reporting

When reporting an API failure, include:

- HTTP status code
- Public error code
- X-Request-ID
- Prediction job ID, when available

Do not include authentication tokens or private
request payloads in support messages.

Cross-origin browser access to X-Request-ID remains
pending CORS verification.