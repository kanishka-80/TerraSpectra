# TerraSpectra – Backend Inference Contract

**Module:** Backend Engineering  
**Owner:** Kanishka  
**Stakeholders:** Harsh (ML Lead), Khushi (ML & Data Engineering), Ritik (Frontend Lead)  
**Status:** Draft – Pending ML/Data Team Confirmation  
**Version:** 0.1.0  
**Updated:** 22 November 2026

---

## 1. Purpose

This document defines the interface between the TerraSpectra FastAPI backend and the machine learning inference module.

The objective is to maintain a stable API contract while separating API request handling from actual model execution.

The current backend uses a mock prediction service. Real ML inference has not yet been integrated.

Unconfirmed model parameters must remain TBD until confirmed by the responsible team members.

## 2. Current Backend API Contract

### 2.1 Prediction Endpoint

| Property | Current Specification |
|---|---|
| Method | POST |
| Endpoint | `/api/v1/predictions` |
| Content-Type | `application/json` |
| Framework | FastAPI |
| Request validation | Pydantic |
| Current execution | Mock prediction only |
| HTTP success status | 200 |

### 2.2 Request Schema

Current request fields:

| Field | Type | Required | Current behavior |
|---|---|---|---|
| dataset_id | string or null | No | Identifies a registered dataset |
| sensor_name | string or null | No | Identifies the hyperspectral sensor |
| bounding_box | array of 4 numbers or null | No | Geographic area of interest |
| include_uncertainty | boolean | No | Defaults to true |

Bounding box convention:

`[min_lon, min_lat, max_lon, max_lat]`

Coordinate reference system: EPSG:4326.

Validation rules:
- Exactly four coordinates must be provided when bounding_box is present.
- Longitude must be between -180 and 180.
- Latitude must be between -90 and 90.
- Minimum longitude must be less than maximum longitude.
- Minimum latitude must be less than maximum latitude.

Note: The current request schema permits optional fields to be omitted. The actual ML input requirements are not yet finalized.

### 2.3 Current Request Example

```json
{
  "dataset_id": "demo_dataset_001",
  "sensor_name": "Demo Sensor",
  "bounding_box": [75.8, 22.6, 75.9, 22.7],
  "include_uncertainty": true
}
```

## 3. Current Response Contract

### 3.1 Successful Response

The response envelope currently contains exactly four top-level fields:

- status
- timestamp
- job_id
- data

The timestamp uses UTC.

The current mock data object contains:

- job_id
- prediction_type
- is_mock
- message
- input_summary
- inference_status

### 3.2 Current Mock Response Example

```json
{
  "status": "success",
  "timestamp": "2026-11-22T09:00:00Z",
  "job_id": "example-job-id",
  "data": {
    "job_id": "example-job-id",
    "prediction_type": "MOCK_ONLY",
    "is_mock": true,
    "message": "This is a simulated response. No ML model was executed.",
    "input_summary": {
      "dataset_id": "demo_dataset_001",
      "sensor_name": "Demo Sensor",
      "bounding_box": [75.8, 22.6, 75.9, 22.7],
      "include_uncertainty": true
    },
    "inference_status": "simulated"
  }
}
```

This is an illustrative response. It does not represent actual model predictions.

### 3.3 Validation Error Response

Invalid requests currently return HTTP 422.

The standard error response contains:

- status: error
- code: VALIDATION_ERROR
- message: Request validation failed.
- details: validation error information

Example:

```json
{
  "status": "error",
  "message": "Request validation failed.",
  "code": "VALIDATION_ERROR",
  "details": []
}
```

The details array above is illustrative; actual validation details depend on the invalid request.

## 4. Current Backend Architecture

Current execution flow:

```text
Frontend Client
      |
      v
FastAPI Prediction Route
      |
      v
AnalysisRequestSchema
      |
      v
Mock Predictor Service
      |
      v
Standard Response Envelope
      |
      v
Frontend Client
```

Current implementation:

- `backend/app/api/v1/predictions.py`
- `backend/app/schemas/analysis.py`
- `backend/app/services/mock_predictor.py`

The prediction route currently calls `generate_mock_prediction()` directly.

The inference service abstraction is a Week 2 implementation task.

## 5. Target Week 2 Architecture

Expected architecture after the service-layer refactor:

```text
Frontend Client
      |
      v
FastAPI Prediction Route
      |
      v
Request Validation
      |
      v
Inference Service Interface
      |
      +---------------------+
      |                     |
      v                     v
Mock Adapter          Real Model Adapter
      |                     |
      v                     v
Mock Result           ML Model Execution
      |                     |
      +----------+----------+
                 |
                 v
       Response Formatting
                 |
                 v
       Standard API Response
```

The mock adapter and real model adapter must be distinguishable.

The backend must never report successful real model inference when only the mock adapter has executed.

## 6. Proposed ML Integration Interface

The backend will expose a replaceable inference-service boundary.

The following responsibilities are expected:

1. Initialize or load the inference component.
2. Report model readiness separately from API health.
3. Accept validated inference input.
4. Execute the selected inference adapter.
5. Return a structured result or a controlled error.
6. Identify whether execution used a mock or real model.

The exact Python function signature and input/output data structures are TBD.

No tensor dimensions, spectral band counts, class labels or model-specific assumptions are finalized in this document.

## 7. Prediction Result Requirements – Pending Confirmation

The final real-model response may require:

| Field | Status |
|---|---|
| Prediction job ID | Existing |
| Prediction classes | TBD |
| Class probabilities or scores | TBD |
| Dominant predicted class | TBD |
| Confidence metric | TBD |
| Uncertainty metric | TBD |
| Model version | TBD |
| Processing status | TBD |
| Spatial prediction output | TBD |
| Scene/tile reference | TBD |

`PredictionMetricsSchema` already exists in the backend, but it is not currently used as the prediction response data schema.

Its final integration depends on agreement about model outputs and frontend requirements.

## 8. Existing Supporting Endpoints

| Method | Endpoint | Current purpose |
|---|---|---|
| GET | `/` | Root API information |
| GET | `/health` | API health check |
| GET | `/api/v1/status` | API operational status |
| POST | `/api/v1/predictions` | Mock prediction request |

API health must not be treated as proof that the real ML model is loaded and ready.

A separate inference readiness status will be addressed during Week 2.

## 9. Integration Responsibilities

| Team Member | Responsibility | Confirmation Required |
|---|---|---|
| Harsh | 3D-CNN model interface, input and output specifications | Yes |
| Khushi | Prepared dataset, preprocessing and geospatial metadata | Yes |
| Ritik | Frontend request and response requirements | Yes |
| Kanishka | Backend API, inference service abstraction, validation and integration | Ongoing |

## 10. Pending Technical Decisions

The following details must be confirmed before real model integration:

- Model input representation and Python interface.
- Spectral band count and ordering.
- Spatial patch dimensions.
- Supported raster formats.
- Model output structure.
- Classification taxonomy.
- Confidence and uncertainty definitions.
- Model checkpoint format and storage.
- CPU/GPU execution requirements.
- Tiling and stitching responsibilities.
- Geospatial output format and CRS conventions.

Refer to `docs/backend/open_questions.md` for the detailed integration questions and decision register.

## 11. Testing and Acceptance Criteria

The inference service integration should satisfy the following:

1. Existing API request validation remains functional.
2. Existing successful response envelope remains compatible unless a change is agreed.
3. Mock and real inference execution are clearly distinguishable.
4. Model initialization failures are handled safely.
5. Model readiness is not reported as ready when the real model is unavailable.
6. Invalid input produces controlled validation errors.
7. Service-layer behavior can be tested independently.
8. API integration tests verify the complete route-to-service flow.
9. No fabricated predictions or unconfirmed model parameters are introduced.

## 12. Current Status

**Completed:**
- FastAPI foundation.
- Prediction endpoint.
- Request and response schemas.
- Mock prediction service.
- Standard validation error handling.
- API and schema tests.

**Week 2 implementation:**
- Inference service abstraction.
- Separate mock and real model adapters.
- Model readiness handling.
- Improved validation and response formatting.
- Geospatial request context.
- Integration tests and documentation.

**Overall status:** Backend currently supports mock prediction requests. Real ML inference integration is pending confirmation of the ML/data interface.


---

## Week 2 Day 5 — Geospatial Request Context

The inference service now preserves the effective
geospatial context of each validated analysis request.

Implementation:

backend/app/services/request_context.py

The build_request_context function constructs a
serializable dictionary containing request identifiers,
bounding box, CRS, requested tile limit and uncertainty
preference.

The inference service adds this dictionary to the
predictor result under the request_context key.

### Service Responsibilities

- Preserve the effective validated request configuration.
- Execute the configured predictor once.
- Preserve predictor result fields other than the
  service-owned request_context key.
- Avoid mutating the original predictor result dictionary.
- Maintain explicit mock inference identification.

### Predictor Responsibilities

Future real predictors must return actual inference
results and verified per-patch metadata according to
the finalized ML and data pipeline contracts.

Requested geospatial information must not be represented
as verified source raster metadata.

### Resource Limit Distinction

max_tiles represents the requested tile count limit.

It does not represent:

- Model inference batch size
- Number of generated patches
- Number of classified pixels
- Maximum allocated memory

Actual processing constraints must be enforced during
data retrieval and inference integration.

### Current Readiness

Mock inference: available.

Real inference: not ready.

Request context preservation: implemented and tested.

Real per-patch metadata integration: pending.

See geospatial_contract.md for the complete provisional
geospatial request contract.


---

## Week 2 Day 6: Inference Observability

The inference service records structured lifecycle events
without changing the existing predictor interface.

Supported events:

- inference_started
- inference_completed
- inference_failed

The service records execution duration using a
monotonic performance counter.

When available, successful inference logs preserve:

- job_id
- prediction_type
- is_mock
- inference_status

These fields originate from the configured predictor.

The service does not fabricate missing prediction
metadata or model readiness information.

Request correlation is propagated through ContextVar
during HTTP request execution.

Direct service calls outside an HTTP request may not
contain a request ID.

InferenceError continues to map to HTTP 503.

Unexpected exceptions continue to map to HTTP 500
through the global exception handler.

Exception messages are not included in application
inference lifecycle logs.

The service continues to preserve the effective
geospatial request context introduced during Day 5.

The existing mock predictor remains the default.

Real model execution, checkpoint verification,
model-output validation and resource enforcement
remain separate integration responsibilities.

For the complete logging contract, see:

[Logging Contract](logging_contract.md)


## Week 3 Day 2: Model Lifecycle and Readiness Update

The backend now supports explicit mock and model inference modes
through the INFERENCE_MODE configuration variable.

The FastAPI application lifespan owns model initialization
and shutdown operations.

Model loading is skipped in mock mode.

In model mode, the adapter attempts initialization using the
configured artifact path and loader interface.

Missing artifacts, unavailable loaders, initialization
exceptions, and invalid loader results are handled without
terminating the application.

The system status endpoint now reports:

- startup_completed
- inference.mode
- inference.mock_available
- inference.model_ready
- inference.real_inference_available
- inference.initialization_state

Model readiness and real inference availability are separate.

A successfully initialized synthetic model does not enable
real inference.

The prediction endpoint continues to support explicitly
identified mock responses in mock mode.

Model mode returns HTTP 503 until the real inference pipeline
is connected and verified.

Silent fallback from model mode to mock predictions is
intentionally prevented.

The Day 2 verification run recorded 166 passing backend tests,
including 26 new lifecycle tests.

Actual trained checkpoint loading, preprocessing integration,
real prediction execution, and frontend compatibility remain
pending.

See [Model Lifecycle](model_lifecycle.md) for configuration,
runtime states, API examples, verification results, and
operational limitations.

---

## Week 3 Day 3 - Prediction Execution Integration

### Implementation Status

The backend prediction route now supports explicit
inference mode selection and application-owned
adapter execution.

The current integration has been verified with
synthetic predictors and temporary test artifacts.

Production ML inference remains disabled.

### Prediction Execution Contract

The prediction endpoint remains:

POST /api/v1/predictions

The route delegates prediction execution to
InferenceService.

The model-mode execution path requires:

- Completed application startup.
- Explicit model inference mode.
- Application-owned ModelAdapter.
- Initialized model object.
- Configured prediction executor.
- Explicit execution authorization.

Automatic mock fallback is prohibited.

### Request Propagation

The complete validated AnalysisRequestSchema is
forwarded to the configured predictor.

The response preserves dataset, sensor, scene,
tile, bounding box, CRS, tile limit and uncertainty
request context.

Actual downstream ML provider consumption of
these fields remains pending integration.

### Output Validation

API-bound prediction outputs undergo identity,
provenance, numerical, schema and serialization
validation.

Mock, synthetic and model prediction identities
remain distinguishable.

The existing mock response envelope is preserved.

The provisional model response schema does not
establish scientific accuracy or checkpoint trust.

### Controlled Failure Handling

The backend defines controlled inference exceptions
for unavailable models, execution failures, provider
failures and invalid prediction outputs.

Expected registered execution failures return
HTTP 503.

Unexpected internal failures return sanitized
HTTP 500 responses.

Invalid API requests return HTTP 422.

Request IDs remain available in the tested
success and failure responses.

### Automated Verification

- New Day 3 automated test cases: 95
- Adapter route integration tests: 18 passed
- Combined integration regression: 76 passed
- Complete backend regression: 261 passed
- Failed tests: 0
- Existing warning: 1
- Full regression duration: 2.95 seconds

The verified execution path uses synthetic
executors, not an approved trained ML checkpoint.

### Remaining Dependencies

Actual model execution remains dependent on:

- Approved trained checkpoint.
- Verified model configuration.
- Confirmed preprocessing artifacts.
- Approved bounded data provider.
- Final class mapping.
- Actual ML exception registration.
- Verified geospatial metadata.
- Frontend contract confirmation.
- Execution limits and resource controls.

See [Prediction Execution](prediction_execution.md)
for the detailed Day 3 backend architecture and
verification scope.