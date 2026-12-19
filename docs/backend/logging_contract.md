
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
## Week 3 Day 4 - Bounded Execution Logging

Controlled inference exceptions use the inference_exception
event instead of http_exception.

The controlled failure sequence is:

request_started -> inference_started -> inference_failed
-> inference_exception -> request_completed

The inference_exception event includes status_code,
error_code, error_type, and the correlated request_id.

Ordinary HTTP exceptions continue using http_exception.

Frontend and observability consumers must account for
the new execution limit, capacity, and timeout error codes.

CORS verification and browser exposure of X-Request-ID
remain pending.

## Week 4 Day 4 Observability Update

The application maintains server-generated request IDs.

Inference completion and successful job retrieval events
include validated job identifiers for correlation.

Prediction logging context rejects malformed identifiers,
unsupported prediction types and invalid provenance flags.

Fixed documentation route names may be logged while
unmatched arbitrary request paths are not echoed by the
request middleware.

Live security verification used Uvicorn with access logging
disabled, while application structured logging remained active.

Synthetic private exception values, authorization header
values and client-supplied request identifiers were absent
from the verified application logs.

These tests do not establish general-purpose secret redaction
or guarantee safety of additional third-party loggers.
