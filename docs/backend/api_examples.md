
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
- Historical Week 2 status: /api/v1/analyze was not yet available. It is implemented in Week 4 Day 2.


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

Historical Week 2 status: cross-origin browser access was pending.
Local browser CORS and X-Request-ID exposure were verified in Week 4 Day 2.

---

## Week 4 Day 2: Frontend API Integration

The earlier examples document legacy mock-mode behavior.
The following examples use the new compatibility routes.

### System Readiness

```powershell
$baseUrl = "http://127.0.0.1:8000"

Invoke-RestMethod "$baseUrl/api/v1/system/status"
```

Expected HTTP status: 200.

Verified mock readiness includes:

- startup_completed: true
- model_ready: false
- real_inference_available: false
- analysis_available: true
- active_adapter: mock
- _isMock: true

### Synchronous Analysis

```powershell
$body = @{
    dataset_id = "AVIRIS_CHENNAI_RICE_01"
    sensor_name = "AVIRIS-NG"
    bounding_box = @(80.2, 13.08, 80.215, 13.095)
    crs = "EPSG:4326"
    max_tiles = 50
    include_uncertainty = $true
    async_execution = $false
} | ConvertTo-Json -Depth 10

$analysis = Invoke-RestMethod `
    -Uri "$baseUrl/api/v1/analyze" `
    -Method POST `
    -ContentType "application/json" `
    -Body $body `
    -ErrorAction Stop

$analysis | ConvertTo-Json -Depth 20
```

Expected HTTP status: 200.

The response includes a generated job ID and explicit
mock provenance. Features are empty and metrics are null.

### Retrieve Completed Job

```powershell
$jobId = $analysis.job_id

$job = Invoke-RestMethod `
    -Uri "$baseUrl/api/v1/jobs/$jobId" `
    -ErrorAction Stop

$job | ConvertTo-Json -Depth 20
```

Expected HTTP status: 200 for a retained job.

Expected fields:

- status: completed
- progress: 1.0
- error: null
- result: original successful analysis response

Job retrieval is temporary and synchronous-only.
Unknown, expired, evicted or unretained jobs return 404.

### Unknown Job Error

GET /api/v1/jobs/nonexistent-job

Expected HTTP status: 404.

Illustrative response:

```json
{
  "status": "error",
  "message": "Not Found",
  "code": "HTTP_404",
  "error_code": "HTTP_404",
  "timestamp": "2026-12-18T19:40:13.139241Z"
}
```

The actual timestamp is generated for each response.

### Invalid Bounding Box

POST /api/v1/analyze

```json
{
  "bounding_box": [80.3, 13.08, 80.2, 13.09]
}
```

Expected HTTP status: 422.

Expected error code: VALIDATION_ERROR.

### Unsupported Asynchronous Execution

POST /api/v1/analyze

```json
{
  "async_execution": true
}
```

Expected HTTP status: 422.

### Allowed CORS Preflight

```powershell
Invoke-WebRequest `
    -Uri "$baseUrl/api/v1/analyze" `
    -Method OPTIONS `
    -Headers @{
        Origin = "http://127.0.0.1:5173"
        "Access-Control-Request-Method" = "POST"
        "Access-Control-Request-Headers" = "content-type"
    } `
    -UseBasicParsing
```

Expected HTTP status: 200 when the origin is configured.

An unauthorized origin preflight returns HTTP 400.

Browser clients can read X-Request-ID for allowed origins.

### Integration Guardrails

- Mock results must never be presented as real predictions.
- Job retrieval does not imply asynchronous execution.
- Registry retention is best-effort and process-local.
- CORS is not authentication.
- Actual trained model inference remains unverified.

## Week 4 Day 3 Resource Protection Examples

| HTTP status | Behavior |
| --- | --- |
| 409 | Duplicate retained job ID or identical active workload |
| 413 | Oversized analysis request |
| 422 | Invalid request or malformed job ID |
| 404 | Unknown, expired or evicted job |
| 503 | Execution capacity unavailable |
| 504 | Cooperative execution timeout |
| 500 | Oversized serialized analysis response |

Malformed identifier: GET /api/v1/jobs/invalid%20job

Unknown identifier: GET /api/v1/jobs/unknown-valid-job

Frontend errors preserve error_code and UTC timestamps.
Legacy error envelopes remain unchanged.

## Week 4 Day 4 Deployment Profile Examples

| Configuration | Development | Production |
| --- | --- | --- |
| APP_ENV | development | production |
| DEBUG | Configurable | False required |
| Swagger | Available | Disabled |
| ReDoc | Available | Disabled |
| OpenAPI | Available | Disabled |
| CORS | Explicit HTTP/HTTPS | Explicit HTTPS |
| Credentials | Disabled | Disabled |
| Default inference | Mock | Mock |

In development, GET /docs and GET /openapi.json return HTTP 200.

In the production profile, documentation routes return HTTP 404.

GET /health and GET /api/v1/system/status remain available.

Unapproved checkpoint or source URL fields produce validation errors.

## Week 4 Day 5 Failure Recovery Examples

| Scenario | Verified result |
| --- | --- |
| Unavailable trained model | HTTP 503 |
| Data provider failure fixture | HTTP 503 |
| Model execution failure fixture | HTTP 503 |
| Invalid output fixture | HTTP 503 |
| Cooperative deadline exceeded | HTTP 504 |
| Execution capacity unavailable | HTTP 503 |
| Identical active analysis | HTTP 409 |
| Invalid bounding box | HTTP 422 |
| Subsequent recovered analysis | HTTP 200 |

Fixture-based verification does not represent actual
trained model execution or production data access.

## Final Reproducible Demonstration

Start the backend:

    python backend/scripts/run_demo.py

Verify all local demonstration checks:

    python backend/scripts/run_demo.py --verify

The verified mock response does not contain actual disease
predictions, fabricated geographic features or scientific metrics.

See the [deployment guide](week4_day6_deployment_guide.md)
for the complete manual analysis and job retrieval walkthrough.
