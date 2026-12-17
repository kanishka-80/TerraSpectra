
# TerraSpectra Backend Model Lifecycle

## 1. Overview

This document describes the backend model initialization,
application lifecycle, inference mode configuration, readiness
reporting, and controlled initialization failure handling
implemented during Week 3 Day 2.

The implementation establishes the infrastructure required for
future real ML inference integration.

Actual trained model inference is not enabled.

## 2. Implementation Objectives

- Introduce explicit inference mode configuration.
- Initialize models during application startup.
- Avoid repeated model loading during API requests.
- Maintain application availability during model loading failures.
- Separate model initialization from real inference availability.
- Prevent silent fallback from model mode to mock predictions.
- Clear model references during application shutdown.
- Preserve existing mock prediction functionality.
- Maintain structured logging and request correlation.

## 3. Configuration

The following environment variables control inference behavior.

| Variable | Default | Description |
|---|---|---|
| INFERENCE_MODE | mock | Supported values are mock and model |
| MODEL_ARTIFACT_PATH | None | Configured path to a trusted model artifact |
| MODEL_DEVICE | cpu | Requested model execution device |
| DEFAULT_MAX_TILES | 50 | Default requested tile limit |
| MAX_ALLOWED_TILES | 50 | Maximum permitted requested tile limit |
| LOG_LEVEL | INFO | Backend structured logging level |

The environment configuration template is available in
`.env.example`.

Mock mode remains the default configuration until the
required ML and data integration dependencies are verified.

The configured execution device is passed to the model loader.
Actual device compatibility and GPU execution are not yet verified.

## 4. Supported Inference Modes

### 4.1 Mock Mode

Mock mode is intended for backend and frontend integration testing.

Behavior:

- Model loading is skipped.
- Application startup completes normally.
- Mock prediction requests remain available.
- Prediction responses explicitly identify simulated results.
- Model readiness remains false.
- Real inference availability remains false.

### 4.2 Model Mode

Model mode enables the application startup initialization attempt.

Behavior:

- The application creates a dedicated model adapter.
- The adapter checks the configured artifact path.
- A configured loader is required for model initialization.
- Initialization failures are handled without terminating the
  application.
- Prediction requests return HTTP 503 until the complete real
  inference pipeline is connected.
- Mock predictions are not returned as a silent fallback.

## 5. Model Adapter

Implementation:

`backend/app/services/model_adapter.py`

The ModelAdapter is responsible for:

- Model artifact configuration.
- Execution device configuration.
- Loader injection.
- Initialization state tracking.
- Model object reference management.
- Model readiness reporting.
- Controlled initialization failure handling.
- Shutdown cleanup.

The model loader interface accepts:

- A pathlib.Path representing the configured artifact.
- A string representing the requested execution device.

The loader returns a model object.

A None result is treated as an initialization failure.

The production ML loader is not connected yet.

## 6. Initialization States

| State | Meaning |
|---|---|
| not_initialized | Initialization has not been attempted |
| initializing | Initialization is in progress |
| missing_artifact | Artifact configuration or file is unavailable |
| loader_unavailable | No model loader has been configured |
| initialization_failed | Loading raised an exception or returned None |
| initialized | A non-None model object was successfully returned |
| shutdown | Model reference has been cleared |

The initialized state indicates successful adapter-level object
initialization. It does not establish trained model validity,
checkpoint compatibility, or production inference readiness.

## 7. Application Lifespan

Implementation:

`backend/app/core/lifespan.py`

The lifespan function is registered with FastAPI in:

`backend/app/main.py`

### Startup

1. Record the application startup event.
2. Create an application-owned ModelAdapter.
3. Store runtime state in app.state.
4. Read the configured inference mode.
5. Skip model initialization in mock mode.
6. Attempt initialization in model mode.
7. Record initialization availability.
8. Mark application startup as completed.
9. Allow the application to serve requests.

### Shutdown

1. Record the application shutdown event.
2. Mark startup_completed as false.
3. Mark real_inference_available as false.
4. Clear the adapter model reference.
5. Mark the adapter initialization state as shutdown.
6. Record the completed shutdown event.

Model loading is attempted during startup rather than during
individual prediction requests.

The lifecycle is scoped to an application instance and process.
Multiple server worker processes may each own a model instance.

## 8. Application Runtime State

The application stores the following runtime attributes:

| Attribute | Purpose |
|---|---|
| model_adapter | Application-owned model adapter |
| inference_mode | Configured runtime inference mode |
| startup_completed | Application startup completion indicator |
| real_inference_available | Complete real inference availability indicator |

When no active lifespan is available, status reporting and
prediction routing use the configured inference mode.

This preserves compatibility with existing TestClient tests
that do not execute the application lifespan.

Model mode remains unavailable for prediction in this case.

## 9. Readiness Semantics

Application startup, model initialization, and real inference
availability are separate concepts.

### Application Startup

startup_completed indicates whether the application lifespan
startup sequence has completed.

### Model Readiness

model_ready indicates that the application-owned adapter has
successfully initialized a model object during an active lifespan.

This does not validate the model's training provenance,
architecture, spectral compatibility, or predictive accuracy.

### Real Inference Availability

real_inference_available indicates whether the complete real
inference execution pipeline is available.

Real inference remains disabled in the current implementation.

## 10. System Status Endpoint

Endpoint:

GET /api/v1/status

Implementation:

`backend/app/api/v1/system.py`

### Mock Mode Response

```json
{
    "status": "operational",
    "service": "TerraSpectra API",
    "version": "v1",
    "startup_completed": true,
    "inference": {
        "mode": "mock",
        "mock_available": true,
        "model_ready": false,
        "real_inference_available": false,
        "initialization_state": "not_initialized"
    }
}
```

### Model Mode Without Checkpoint

```json
{
    "status": "operational",
    "service": "TerraSpectra API",
    "version": "v1",
    "startup_completed": true,
    "inference": {
        "mode": "model",
        "mock_available": false,
        "model_ready": false,
        "real_inference_available": false,
        "initialization_state": "missing_artifact"
    }
}
```

The operational status indicates that the application can
respond to requests. It does not guarantee ML inference readiness.

The status response contains additive lifecycle fields.
Frontend compatibility requires cross-team verification.

## 11. Prediction Endpoint Behavior

Endpoint:

POST /api/v1/predictions

Implementation:

`backend/app/api/v1/predictions.py`

| Runtime Scenario | HTTP Status |
|---|---|
| Valid mock prediction request | 200 |
| Model mode without checkpoint | 503 |
| Model mode without loader | 503 |
| Model initialization failure | 503 |
| Synthetic model initialized | 503 |
| Invalid request in mock mode | 422 |

The current model mode intentionally blocks prediction execution.

The existing mock response envelope remains unchanged.

Unavailable model requests return a sanitized error response
with code HTTP_503 and a request correlation header.

## 12. Controlled Initialization Failures

The model adapter handles the following failure scenarios:

- Missing artifact configuration.
- Missing artifact file.
- Directory supplied instead of an artifact file.
- Missing model loader.
- Loader execution exception.
- Loader returning None.

These failures do not prevent the application health endpoint
from operating.

Initialization errors are recorded through structured logging.

Raw loader exception messages and artifact paths are not
included in the adapter's initialization failure log messages.

## 13. Structured Logging

Lifecycle logging includes events for:

- Application startup started.
- Mock mode initialization skipped.
- Model initialization started.
- Model artifact unavailable.
- Model loader unavailable.
- Model initialization failed.
- Model initialization completed.
- Startup model availability.
- Application startup completed.
- Application shutdown started.
- Model adapter shutdown completed.
- Application shutdown completed.

Existing request correlation and prediction logging remain active.

## 14. Automated Testing

Adapter-level lifecycle tests:

`backend/tests/test_model_lifecycle.py`

Application-level lifecycle tests:

`backend/tests/test_application_lifecycle.py`

### Adapter-Level Coverage

- Initial adapter state.
- Missing artifact configuration.
- Missing artifact file.
- Invalid artifact directory.
- Missing loader.
- Successful synthetic initialization.
- Artifact path and device propagation.
- Repeated initialization protection.
- Loader exception handling.
- Invalid loader result handling.
- Shutdown cleanup.
- Repeated shutdown.
- Reinitialization after shutdown.
- Prevention of unimplemented real prediction.
- Prevention of loader execution without an artifact.

### Application-Level Coverage

- Mock mode skips model initialization.
- Model mode without checkpoint configuration.
- Model mode with missing checkpoint file.
- Model mode without loader.
- Loader exception does not stop the application.
- Loader returning None keeps the model unavailable.
- Initialized synthetic model does not enable real inference.
- Loader executes once per application lifespan.
- Application shutdown clears the model reference.
- Model mode without lifespan fails closed.
- Application restart creates a fresh adapter.

### Verification Results

| Verification | Result |
|---|---|
| Existing backend baseline | 140 passed |
| New adapter lifecycle tests | 15 passed |
| New application lifecycle tests | 11 passed |
| Combined model-related tests | 31 passed |
| Complete backend regression suite | 166 passed |
| Failed tests | 0 |
| Existing warnings | 1 |
| Full regression execution time | 2.33 seconds |
| Pytest exit code | 0 |
| Dependency verification | No broken requirements |

Verification environment:

- Windows
- Python 3.12.10
- pytest 9.2.0
- Local Python virtual environment

The lifecycle tests use synthetic artifacts and injected model
objects. They do not verify trained model inference.

## 15. Security and Operational Boundaries

- Mock mode is explicitly identified.
- Model mode does not silently return mock predictions.
- Production model loading must use trusted artifacts.
- Artifact existence alone does not establish checkpoint validity.
- The current adapter does not verify artifact checksums,
  architecture compatibility, or training provenance.
- The production loader must enforce appropriate deserialization
  and checkpoint compatibility safeguards.
- Model references are cleared during shutdown.
- Framework-specific GPU resource cleanup remains pending.
- Actual inference batch and execution limits remain pending.

## 16. Outstanding Integration Dependencies

The following items are required before real inference can
be enabled:

- Verified trained model checkpoint.
- Approved production ML loader.
- Confirmed model architecture and checkpoint compatibility.
- Exact spectral band selection and wavelength ordering.
- Approved preprocessing and normalization artifacts.
- Confirmed class mapping and label semantics.
- Concrete dataset and patch batch provider.
- Validated geospatial metadata contract.
- Real prediction service integration.
- Output validation and exception translation.
- CPU and GPU compatibility verification.
- Frontend status and prediction contract verification.

## 17. Next Milestone

Week 3 Day 3 will focus on connecting the prediction service
to the approved model adapter interface.

Synthetic adapters may be used to verify integration boundaries
while real ML dependencies remain unavailable.

Real inference must not be enabled until the required model,
data, preprocessing, and output contracts are verified.

## 18. Completion Summary

Week 3 Day 2 establishes the backend model lifecycle foundation,
explicit inference modes, controlled initialization handling,
application startup and shutdown management, and dynamic
readiness reporting.

All 166 backend tests passed in the recorded verification run.

Production ML inference remains unavailable.
