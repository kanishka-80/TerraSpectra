# TerraSpectra Backend Prediction Execution

## 1. Document Information

- Project: TerraSpectra
- Team: Strangers
- Component: Backend Engineering
- Backend Engineer: Kanishka Gupta
- Milestone: Week 3 Day 3
- Status: Backend execution architecture verified
- Production ML inference: Disabled

## 2. Purpose

This document describes the backend prediction execution
architecture, inference mode selection, application-owned
model adapter, output validation, controlled exception
handling and automated integration verification.

The implementation prepares the backend for future
integration with an approved trained ML model and
verified data provider.

Synthetic integration results do not establish actual
model accuracy or production inference readiness.

## 3. Prediction Endpoint

POST /api/v1/predictions

The endpoint accepts a validated AnalysisRequestSchema
and returns a StandardResponseEnvelope.

The prediction route remains responsible for HTTP
request handling and response construction.

Prediction execution is delegated to InferenceService.

## 4. Execution Architecture

FastAPI Prediction Route
    -> Request Validation
    -> Inference Mode Selection
    -> Application Readiness Gate
    -> InferenceService
    -> Configured Predictor
    -> ModelAdapter (model mode)
    -> Prediction Executor
    -> Output Validation
    -> Response Envelope

Mock mode uses the configured mock predictor.

Model mode requires an initialized and authorized
application-owned adapter.

## 5. Predictor Interface

File:

backend/app/services/predictor_protocol.py

ModelPredictor defines a callable interface accepting
a validated AnalysisRequestSchema and returning a
prediction dictionary.

The interface does not require direct imports from
PyTorch or other ML frameworks.

Implementing the interface does not establish
production model readiness.

## 6. Inference Modes

### 6.1 Mock Mode

Mock mode remains the default inference mode.

Mock predictions explicitly include:

- prediction_type: MOCK_ONLY
- is_mock: true
- inference_status: simulated

No trained ML model is executed.

### 6.2 Model Mode

Model mode requires an explicitly configured predictor.

The default mock predictor cannot be used as the
model-mode predictor.

Automatic mock fallback is prohibited.

Unavailable model execution returns a controlled
HTTP 503 response.

### 6.3 Synthetic Test Execution

Synthetic executors are used for isolated backend
integration verification.

Synthetic responses explicitly include:

- prediction_type: SYNTHETIC_TEST_ONLY
- is_mock: true
- inference_status: simulated

Synthetic execution is not actual ML inference.

Test-only authorization overrides must not be used
as production readiness mechanisms.

## 7. Application-Owned Model Adapter

File:

backend/app/services/model_adapter.py

ModelAdapter manages:

- Model artifact availability checks.
- Configured model loading.
- Initialization state.
- Model readiness.
- Executor availability.
- Prediction execution.
- Expected exception translation.
- Shutdown and model reference release.

The application-owned adapter is reused across
prediction requests.

The loader and executor are injected through
explicit configuration in trusted application code.

The backend does not currently configure an actual
trained-model loader or approved ML executor.

## 8. Readiness and Authorization

Model initialization and prediction readiness are
separate conditions.

is_ready() indicates that a model object has been
successfully initialized.

can_predict() additionally requires a callable
prediction executor.

The model-mode API execution path also requires:

- Completed application startup.
- Model inference mode.
- Application-owned adapter.
- Adapter prediction capability.
- Explicit real_inference_available authorization.

An initialized object alone does not authorize
production inference.

## 9. Request Context Preservation

The backend preserves the following validated
request context fields:

- dataset_id
- sensor_name
- scene_id
- tile_id
- bounding_box
- crs
- max_tiles
- include_uncertainty

The validated request is forwarded to the configured
predictor without silently dropping these fields.

Request context preservation does not establish
that the future ML provider consumes every field.

## 10. Prediction Output Validation

Files:

backend/app/schemas/prediction.py
backend/app/services/output_validator.py

API-bound prediction outputs are validated before
successful response construction.

Validation includes:

- Required prediction identity fields.
- Nonempty job identifiers.
- Supported prediction types.
- Consistent mock provenance.
- Supported inference status.
- Required model identity fields.
- Nonempty prediction collections.
- Finite numerical values.
- Confidence and probability ranges.
- Probability normalization.
- Logit and probability dimension consistency.
- Predicted class consistency.
- Duplicate sample index rejection.
- Class distribution normalization.
- JSON serialization compatibility.
- Invalid nested metadata rejection.

Validation preserves the original output structure.

Existing direct custom predictor usage remains
supported through the compatibility interface.

The current schema does not independently verify
checkpoint authenticity, scientific correctness,
class taxonomy approval or geospatial accuracy.

## 11. Model Prediction Provenance

A model prediction response is expected to include:

- prediction_type: MODEL_INFERENCE
- is_mock: false
- inference_status: completed
- model_name
- model_version
- dominant_predicted_class
- class_distribution
- mean_confidence
- predictions

Optional uncertainty information is supported.

The model output schema is provisional until the
actual trained-model contract is confirmed.

A structurally valid model response is not proof
that an approved trained model produced it.

## 12. Exception Hierarchy

File:

backend/app/services/inference_exceptions.py

InferenceError is the base controlled inference
exception.

Derived exceptions:

- ModelUnavailableError
- ModelExecutionError
- DataProviderError
- PredictionOutputError

The previous InferenceError import remains supported
through inference_service.py.

## 13. Exception Translation

File:

backend/app/services/exception_translation.py

The exception translation boundary converts
explicitly registered execution exceptions into
controlled backend exceptions.

Existing backend inference exceptions are preserved.

Unexpected programming exceptions remain
distinguishable from controlled inference failures.

No automatic mock fallback is performed.

Actual ML exception classes have not yet been
registered because the final integration contract
requires cross-team confirmation.

## 14. HTTP Error Mapping

| Failure | HTTP Status | Error Code |
|---|---:|---|
| Model unavailable | 503 | HTTP_503 |
| Missing executor | 503 | HTTP_503 |
| Registered execution failure | 503 | HTTP_503 |
| Data provider failure | 503 | HTTP_503 |
| Invalid prediction output | 503 | HTTP_503 |
| Invalid API request | 422 | VALIDATION_ERROR |
| Unexpected internal failure | 500 | INTERNAL_SERVER_ERROR |

Sensitive internal exception messages are not
returned in the tested API failure responses.

## 15. Logging and Request Traceability

Prediction execution records structured lifecycle
events, execution duration and failure categories.

Request IDs are preserved across the tested API
execution and failure paths.

Prediction completion logs retain prediction
provenance information.

The current logging implementation is not a complete
production security or observability audit.

## 16. Automated Test Coverage

New Day 3 test modules:

- test_inference_modes.py: 10 tests
- test_prediction_output.py: 22 tests
- test_output_validation.py: 18 tests
- test_exception_translation.py: 13 tests
- test_adapter_exceptions.py: 14 tests
- test_real_adapter_route.py: 18 tests

Total new automated test cases: 95

Existing model adapter and lifecycle tests were
updated to reflect the controlled exception contract.

## 17. Verification Results

Environment:

- Operating system: Windows
- Python: 3.12.10
- pytest: 9.2.0
- anyio: 4.16.0

Results:

- New route integration tests: 18 passed
- Combined integration regression: 76 passed
- Complete backend regression: 261 passed
- Failed tests: 0
- Existing warnings: 1
- Full regression duration: 2.95 seconds
- Python compilation: Passed
- Dependency verification: Passed
- Exit code: 0

The existing warning concerns Starlette TestClient
and httpx deprecation.

The recorded duration represents test-suite
execution time, not production inference latency.

## 18. Integration Test Scope

The integration tests exercise the FastAPI prediction
route, request validation, readiness authorization,
InferenceService, ModelAdapter, synthetic executor,
output validation and response serialization.

Verified scenarios include:

- Successful synthetic execution.
- Complete request context preservation.
- Response envelope and UTC timestamps.
- Request and synthetic job identifiers.
- Disabled authorization.
- Shutdown adapter rejection.
- Missing executor rejection.
- Registered execution failures.
- Data provider failures.
- Unexpected internal failures.
- Invalid prediction outputs.
- Invalid nested metadata.
- Mock fallback rejection.
- Invalid request rejection.
- Recovery after execution failure.
- Model reuse across requests.
- Default mock-mode compatibility.

The tests use temporary synthetic artifacts and
isolated application state.

They do not load an actual trained ML checkpoint.

## 19. Remaining Integration Dependencies

The following remain unresolved:

- Approved trained ML checkpoint.
- Confirmed checkpoint compatibility metadata.
- Verified dataset and ground-truth mapping.
- Exact spectral input configuration.
- Approved preprocessing artifacts.
- Concrete bounded data provider.
- Actual ML exception registration.
- Final model output contract.
- Verified geospatial metadata.
- Frontend response contract alignment.
- Tile and patch execution limits.
- Execution timeout enforcement.
- Production resource management.
- Real inference performance benchmarking.

## 20. Production Readiness Statement

The backend prediction execution architecture is
verified using synthetic integration tests.

Production inference remains disabled.

No trained-model accuracy, real dataset inference,
crop disease diagnosis or pesticide recommendation
has been verified through this milestone.

Actual ML integration requires the unresolved
dependencies to be addressed and independently
verified.

## 21. Next Milestone

Week 3 Day 4:

Bounded tile inference and execution workflow.

The next milestone will address inference units,
request limits, execution bounds and job workflow
requirements without assuming unconfirmed
production ML behavior.