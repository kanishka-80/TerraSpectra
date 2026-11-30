
# Bounded Tile Inference Execution

## 1. Overview

Week 3 Day 4 introduces a bounded synchronous inference
workflow for the TerraSpectra backend.

The implementation provides configurable execution limits,
request-specific workload tracking, job lifecycle management,
capacity control, cooperative deadlines, output validation,
and centralized HTTP failure translation.

## 2. Execution Architecture

Prediction API
    -> Inference Service
    -> Bounded Predictor
    -> Bounded Execution Service
    -> Execution Context
    -> Model Adapter
    -> Output Validation
    -> Standard Response Envelope

Execution resources are initialized during application startup
and released during application shutdown.

## 3. Configuration

Supported execution configuration:

- DEFAULT_MAX_TILES
- MAX_ALLOWED_TILES
- MAX_TOTAL_PATCHES
- MAX_BATCH_SIZE
- MAX_CONCURRENT_EXECUTIONS
- EXECUTION_TIMEOUT_SECONDS

The optional bounded execution settings must be configured
together.

Production resource limits require approval based on actual
dataset characteristics, model requirements, memory usage,
and deployment infrastructure.

## 4. Resource Enforcement

The execution workflow supports:

- Request-specific tile limits.
- Cumulative tile reservations.
- Cumulative patch reservations.
- Maximum patches per batch.
- Sequential batch indexing.
- Remaining resource tracking.
- Rejection of unreserved patch submissions.
- Preservation of counters after failed reservations.
- Rejection of incomplete workload execution.
- Process-local concurrent execution limits.
- Cooperative monotonic execution deadlines.

These controls enforce reservations reported through the
execution context. Actual raster extraction and tensor memory
allocation require integration with the real data provider.

## 5. Job Lifecycle

Supported internal job states:

- queued
- running
- completed
- failed

Each execution receives a server-generated UUID.

Job transitions validate timestamps, progress, and failure
information.

Completed predictions must preserve the canonical job ID.

Job state is currently maintained within synchronous execution.
Persistent job storage and asynchronous job retrieval are
not implemented.

## 6. Synchronous Execution Decision

The current implementation follows a synchronous-first
execution strategy.

POST /api/v1/predictions remains the prediction endpoint.

No Redis, Celery, external task queue, persistent job database,
or asynchronous polling endpoint is introduced.

Asynchronous execution requirements remain subject to
cross-team confirmation and real workload measurements.

## 7. HTTP Error Contract

| Condition | HTTP Status | Error Code |
|---|---:|---|
| Invalid request | 422 | VALIDATION_ERROR |
| Resource limit exceeded | 422 | EXECUTION_LIMIT_EXCEEDED |
| Capacity unavailable | 503 | EXECUTION_CAPACITY_UNAVAILABLE |
| Execution deadline exceeded | 504 | EXECUTION_TIMEOUT |
| Controlled inference failure | 503 | HTTP_503 |
| Unexpected internal failure | 500 | INTERNAL_SERVER_ERROR |

Error responses contain sanitized messages.

Request identifiers are preserved through X-Request-ID.

## 8. Logging

Controlled inference exceptions now use the
inference_exception event.

Expected controlled failure lifecycle:

1. request_started
2. inference_started
3. inference_failed
4. inference_exception
5. request_completed

Ordinary HTTP exceptions retain the http_exception event.

Sensitive exception messages are not returned to clients
under the verified non-debug configuration.

## 9. Readiness

GET /api/v1/status reports execution configuration and
bounded execution availability.

Model readiness alone does not authorize real inference.

Real execution additionally requires application startup,
model mode, configured execution resources, a ready bounded
adapter, and explicit runtime authorization.

Mock mode remains the default.

## 10. Verification

Verified during Week 3 Day 4:

- 343 cumulative smoke checks passed.
- 15 new permanent bounded execution tests passed.
- 276 total backend regression tests passed.
- No broken Python requirements reported.

Verified behaviours include:

- Concurrent capacity exhaustion and recovery.
- Natural cooperative deadline expiry.
- Rejection of late prediction results.
- Cumulative resource enforcement.
- Failed reservation counter preservation.
- Canonical job identity validation.
- Invalid prediction output rejection.
- Request context preservation.
- Execution context cleanup.
- Application shutdown cleanup.

All model execution tests use synthetic fixtures.

## 11. Known Limitations

- No approved trained model checkpoint is integrated.
- No verified real patch provider is connected.
- Actual raster and tensor memory limits remain unverified.
- Cooperative deadlines do not forcibly cancel ML operations.
- Capacity limits are process-local.
- Persistent and asynchronous jobs are not implemented.
- Duplicate tile identity enforcement remains pending.
- Request body size enforcement remains pending.
- Real-model prediction count integration testing remains pending.
- Final readiness matrix verification remains pending.
- Production resource limits require team approval.
- Frontend HTTP error contract confirmation remains pending.
- CORS and browser request ID exposure remain unverified.
- Production debug configuration requires verification.
- Existing Starlette TestClient deprecation warning remains.
- System timestamp discrepancy requires investigation.

## 12. Next Milestone

Week 3 Day 5 will focus on geospatial response formatting,
scene and tile context preservation, verified coordinate
handling, and frontend-compatible result structures.

No unverified geographic coordinates or real model results
will be fabricated.
