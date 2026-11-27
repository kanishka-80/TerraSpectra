
# TerraSpectra - Week 2 Backend Final Handoff

## Document Information

- Project: TerraSpectra
- Team: Team Strangers
- Module: Backend Engineering
- Owner: Kanishka
- Milestone: Week 2 Final Handoff
- Branch: Kanishka
- Verified implementation commit: 1b30f32
- Version: 1.0.0
- Implementation status: Backend foundation completed
- Inference mode: Mock only
- Real model integration: Pending
- Production readiness: Not established

---

## 1. Executive Summary

Week 2 focused on strengthening the TerraSpectra backend
architecture and preparing the platform for future integration
with the frontend, machine learning model and data pipeline.

The backend now provides a decoupled inference service,
a replaceable predictor interface, model readiness foundations,
strict request validation, geospatial context preservation,
structured logging, request correlation and standardized
error handling.

The backend is verified for local mock inference and API
integration testing.

Real hyperspectral inference, trained model execution,
verified raster processing and production deployment
remain pending.

---

## 2. Week 2 Daily Implementation Summary

| Day | Objective | Outcome | Status |
|---|---|---|---|
| Day 1 | API and integration contract review | Existing architecture and integration requirements documented | Completed |
| Day 2 | Inference service separation | Replaceable inference service and separate mock predictor | Completed |
| Day 3 | Model adapter and readiness | Model adapter foundation and readiness reporting | Completed |
| Day 4 | Validation hardening | Improved request and response schema validation | Completed |
| Day 5 | Geospatial context | Metadata schema, requested tile limits and request context preservation | Completed |
| Day 6 | Reliability and observability | Structured logging, request correlation, error handling and integration tests | Completed |
| Day 7 | Final verification and handoff | API verification, live HTTP testing, cross-team review and readiness audit | Documentation finalization |

Completion refers to the Week 2 backend implementation
scope. It does not imply that real ML or data integration
has been completed.

---

## 3. Current Backend Architecture

```mermaid
flowchart TD
    A[Frontend or API Client] --> B[FastAPI Application]
    B --> C[Request Logging Middleware]
    C --> D[Request Validation]
    D --> E[Prediction Route]
    E --> F[Inference Service]
    F --> G[Mock Predictor]
    F --> H[Request Context Service]
    G --> I[Response Envelope]
    H --> I
    I --> J[HTTP Response]
    D --> K[Exception Handlers]
    F --> K
    K --> J
    F -. Future integration .-> L[Real Model Adapter]
    L -. Pending .-> M[ML Model and Data Provider]
```

The prediction route delegates execution to the inference
service rather than directly executing model logic.

The default predictor remains mock-only.

The real model adapter is a foundation for future
integration and does not currently load or execute a
trained model.

---

## 4. Implemented Backend Components

### 4.1 API Layer

- FastAPI application.
- Versioned API routes.
- Health and system status endpoints.
- Prediction endpoint.
- Dependency injection for inference service testing.
- Standardized response envelopes.

### 4.2 Service Layer

- InferenceService.
- Replaceable predictor interface.
- Separate mock inference implementation.
- ModelAdapter foundation.
- Request context construction.
- Inference lifecycle logging.

### 4.3 Validation Layer

- AnalysisRequestSchema.
- PredictionMetricsSchema.
- StandardResponseEnvelope.
- GeospatialMetadataSchema.
- ErrorResponse.
- Bounding box validation.
- Identifier validation.
- Requested tile count validation.
- Unsupported request field rejection.

PredictionMetricsSchema and GeospatialMetadataSchema
exist as validated schemas but are not yet integrated
into real model output processing.

### 4.4 Reliability Layer

- Centralized configuration.
- Structured JSON logging.
- Configurable logging levels.
- Server-generated request IDs.
- ContextVar-based request correlation.
- HTTP request lifecycle logging.
- Inference lifecycle logging.
- Sanitized validation errors.
- Controlled inference error handling.
- Generic internal server error responses.

---

## 5. Implemented API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | / | Root API information |
| GET | /health | API health check |
| GET | /api/v1/status | Operational and inference readiness status |
| POST | /api/v1/predictions | Mock prediction execution |
| GET | /docs | Swagger UI |
| GET | /redoc | ReDoc documentation |
| GET | /openapi.json | OpenAPI specification |

The proposed analysis endpoint, asynchronous job
endpoints, dataset discovery endpoints and raster
download endpoints are not currently implemented.

---

## 6. Analysis Request Contract

| Field | Type | Default |
|---|---|---|
| dataset_id | string or null | null |
| sensor_name | string or null | null |
| scene_id | string or null | null |
| tile_id | string or null | null |
| bounding_box | array or null | null |
| crs | string | EPSG:4326 |
| max_tiles | integer | 50 |
| include_uncertainty | boolean | true |

Bounding box convention:

[min_lon, min_lat, max_lon, max_lat]

The current request CRS is EPSG:4326.

Bounding boxes must contain exactly four finite numeric
values with valid longitude and latitude ranges and
correct minimum-to-maximum ordering.

The requested tile count must be a strict positive
integer within the configured maximum.

Unknown request fields are rejected.

Inline hyperspectral raster arrays are not supported
by the current analysis request schema.

---

## 7. Prediction Response Contract

The successful response envelope contains:

- status
- timestamp
- job_id
- data

The default mock prediction data contains:

- job_id
- prediction_type
- is_mock
- message
- input_summary
- inference_status
- request_context

The mock prediction type is MOCK_ONLY.

The is_mock field is true.

The inference status is simulated.

The response does not contain actual crop disease
predictions, trained model probabilities or verified
spatial prediction features.

### Request Context

The request_context field preserves the effective
validated request configuration, including default
values and missing identifiers.

The input_summary field contains explicitly submitted,
validated, non-null request fields.

These fields have different purposes.

---

## 8. Geospatial Context Preservation

The backend preserves:

- Dataset identifiers.
- Sensor identifiers.
- Scene identifiers.
- Tile identifiers.
- Geographic bounding boxes.
- Request coordinate reference system.
- Requested tile count.
- Uncertainty preference.

A standalone GeospatialMetadataSchema supports:

- Scene ID.
- Tile ID.
- Patch ID.
- Source ID.
- Source CRS.
- Visualization CRS.
- Spatial resolution.
- WGS84 center coordinates.
- Raster row and column.
- Dataset index.

Missing identifiers are not fabricated.

Request coordinates are not treated as verified source
raster metadata.

Actual CRS transformation, affine transformation
processing, raster retrieval and per-patch metadata
integration remain pending.

---

## 9. Resource Validation

Current configuration defaults:

DEFAULT_MAX_TILES = 50

MAX_ALLOWED_TILES = 50

The backend validates requested tile limits before
predictor execution.

The default maximum of 50 remains provisional.

Requested tile limits are not equivalent to:

- Actual retrieved tile counts.
- Total generated patches.
- Model batch size.
- Classified pixel counts.
- Allocated memory.

Actual resource enforcement and HTTP request body-size
protection remain pending.

---

## 10. Model Readiness

Current default system status:

- API status: operational
- Inference mode: mock
- Mock available: true
- Model ready: false
- Real inference available: false

The model adapter does not report readiness merely
because an artifact file exists.

Actual model loading and execution are not implemented
in the current backend adapter.

Future readiness reporting must also verify that the
real predictor is connected to the active inference
service.

API health is not evidence of trained model readiness.

---

## 11. Structured Logging and Request Correlation

The backend uses Python standard-library logging.

Application logger namespace:

terraspectra

Default logging level:

INFO

Application logs are formatted as JSON and include
UTC timestamps.

Supported lifecycle events include:

- request_started
- request_completed
- request_failed
- inference_started
- inference_completed
- inference_failed
- validation_failed
- http_exception
- internal_server_error

Each HTTP request receives a server-generated UUID.

The request identifier is returned through:

X-Request-ID

Client-supplied request identifiers are not reused.

Request IDs and prediction job IDs represent different
identifiers.

Execution duration is measured using a monotonic
performance counter.

Application lifecycle logs avoid raw request bodies
and raw exception messages in the current tested flows.

The context field allowlist is not a complete
secret-redaction mechanism.

External server logging and production log retention
require separate verification.

---

## 12. Error Handling

| HTTP Status | Error Code | Purpose |
|---|---|---|
| 404 | HTTP_404 | Resource or route not found |
| 422 | VALIDATION_ERROR | Invalid request |
| 503 | HTTP_503 | Controlled inference failure |
| 500 | INTERNAL_SERVER_ERROR | Unexpected server failure |

Validation error details contain:

- type
- loc
- msg

Raw submitted input values and validation context
are excluded.

Unknown field names may be masked.

Controlled inference errors return a generic service
unavailable response.

Unexpected errors return a generic internal server
error response.

Request correlation headers are preserved in the
tested error response flows.

---

## 13. Automated Testing Summary

| Milestone | Passing Tests |
|---|---:|
| Week 1 completion | 24 |
| Week 2 Day 4 baseline | 56 |
| Week 2 Day 5 completion | 110 |
| Week 2 Day 6 completion | 140 |
| Week 2 Day 7 verified baseline | 140 |

Latest reported verification:

- Passed: 140
- Failed: 0
- Warnings: 1

Test coverage includes:

- API endpoints.
- Request schemas.
- Response schemas.
- Mock inference.
- Predictor dependency injection.
- Model adapter readiness.
- Geospatial metadata.
- Requested tile count validation.
- Request context preservation.
- Logging configuration.
- Request correlation.
- Sanitized error responses.
- Controlled inference failures.
- Unexpected server failures.
- Concurrent request isolation.

The existing dependency deprecation warning remains
an open maintenance item.

These results verify the current backend test suite.
They do not establish production performance or
real-model accuracy.

---

## 14. Live HTTP Workflow Verification

The backend was tested using a locally running
Uvicorn server.

Verified workflow stages:

1. API health verification.
2. System status verification.
3. Frontend-style prediction request.
4. Invalid request rejection.
5. Successful request after validation failure.
6. Request and job identifier uniqueness.

Reported results:

- All six client-side verification stages passed.
- Five unique HTTP request identifiers.
- Two unique prediction job identifiers.
- Mock inference identification preserved.
- Effective request context preserved.
- Invalid requests rejected with HTTP 422.
- Successful recovery request returned HTTP 200.

Manual inspection of the complete live server logs
remains outstanding.

No real frontend browser integration or trained model
execution is claimed by this verification.

---

## 15. Cross-Team Integration Status

### 15.1 Frontend - Ritvik

The current backend supports validated request fields,
a standard response envelope, prediction job IDs and
request correlation headers.

Remaining integration work includes:

- Final endpoint naming.
- Mock identification compatibility.
- Error code field compatibility.
- Request context consumption.
- GeoJSON feature mapping.
- Browser CORS configuration.
- Asynchronous job workflow decisions.

### 15.2 ML Model - Harsh

The backend provides a replaceable inference service
and a model adapter foundation.

Remaining integration work includes:

- Final executable predictor interface.
- Trained checkpoint availability.
- Model tensor compatibility.
- Verified preprocessing requirements.
- Confirmed class labels and ordering.
- Prediction output validation.
- Confidence and uncertainty semantics.
- Per-patch metadata mapping.

### 15.3 Data Pipeline - Khushi

The backend supports dataset, scene and tile references
and validated geospatial metadata structures.

The data branch reports preprocessing persistence
and metadata-preserving batch preparation.

Remaining integration work includes:

- Verified dataset availability.
- Real raster inspection.
- Final patch dimensions.
- Exact wavelength mapping.
- PCA and normalization compatibility.
- Dataset storage reference resolution.
- Patch provider integration.
- Scene, tile and patch identifier conventions.
- Verified CRS transformation.

The reviewed data pipeline configuration and model
requirements are not yet fully aligned.

---

## 16. Known Integration Blockers

| ID | Blocker | Owner |
|---|---|---|
| INT-01 | Verified hyperspectral dataset availability | Khushi |
| INT-02 | Final tensor shape and spectral depth agreement | Harsh / Khushi |
| INT-03 | Preprocessing and PCA compatibility | Harsh / Khushi |
| INT-04 | Trained checkpoint availability | Harsh |
| INT-05 | Confirmed class labels and semantics | Harsh / Khushi |
| INT-06 | Request-to-patch provider implementation | Kanishka / Khushi |
| INT-07 | Real predictor integration | Kanishka / Harsh |
| INT-08 | Verified geospatial output mapping | All teams |
| INT-09 | Final frontend API contract | Kanishka / Ritvik |
| INT-10 | Actual processing resource limits | Kanishka / Harsh / Khushi |

No unverified dataset paths, wavelengths, disease labels
or model outputs should be introduced to bypass these
blockers.

---

## 17. Current Readiness Assessment

| Capability | Status |
|---|---|
| API foundation | Verified |
| Mock inference | Verified |
| Request validation | Verified |
| Geospatial request preservation | Verified |
| Structured application logging | Verified |
| Request correlation | Verified |
| Local HTTP workflow | Verified |
| Frontend request compatibility | Partial |
| Frontend response compatibility | Partial |
| Real dataset retrieval | Pending |
| Real model loading | Pending |
| Trained model inference | Pending |
| Verified spatial predictions | Pending |
| Disease-risk validation | Pending |
| Pesticide recommendations | Not implemented |
| Production deployment | Not established |

The backend is ready for continued development and
controlled mock-based integration testing.

It is not ready for validated real-world crop disease
diagnosis or production deployment.

---

## 18. Repository and Version Control

Verified implementation commits:

| Commit | Description |
|---|---|
| 7b6286a | Align inference contract with ML and data teams |
| afb6c3e | Separate inference service from API routes |
| bc6cfc2 | Add model adapter and inference readiness |
| 8f8181b | Harden prediction validation and response schema |
| 9f8532f | Preserve geospatial context for tile requests |
| 1b30f32 | Add structured logging and request correlation |

The Kanishka branch was reported synchronized with
origin/Kanishka at the verified implementation baseline.

Final Day 7 documentation commit and push are pending
until the handoff documentation is completed and
regression tests are rerun.

Pull request review and merge status must be verified
separately.

---

## 19. Recommended Next Phase

The proposed next-phase sequence is:

1. Finalize cross-team integration contracts.
2. Resolve model and data tensor compatibility.
3. Obtain and verify the required dataset.
4. Implement a bounded patch provider.
5. Integrate the executable ML predictor.
6. Validate model outputs and provenance.
7. Implement verified geospatial response mapping.
8. Complete frontend API integration.
9. Enforce actual processing resource limits.
10. Execute real-data end-to-end integration tests.

This sequence is a recommendation and does not replace
the approved project roadmap.

---

## 20. Supporting Documentation

- [Backend Scope](backend_scope.md)
- [Week 1 Handoff](week1_handoff.md)
- [Inference Contract](inference_contract.md)
- [Geospatial Contract](geospatial_contract.md)
- [Logging Contract](logging_contract.md)
- [API Examples](api_examples.md)
- [Open Questions](open_questions.md)
- [Week 2 Open Questions](week2_open_questions.md)

Historical documents may contain earlier planned
architectures and milestone-specific test counts.

Use this final handoff together with the latest
implementation code to determine the current
Week 2 backend status.

---

## 21. Final Handoff Statement

The TerraSpectra Week 2 backend foundation has been
implemented and verified through automated tests
and local mock-based HTTP workflows.

The implementation maintains separation between
API handling, inference orchestration, mock execution,
request validation and operational observability.

Real hyperspectral inference remains dependent on
verified data, finalized ML contracts, trained model
availability and cross-team integration.

No real model readiness, crop disease prediction
accuracy or production readiness is claimed.
