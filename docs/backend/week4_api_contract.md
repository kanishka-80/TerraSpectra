
# TerraSpectra Backend - Week 4 API Contract

> Current status: Week 4 Day 5 local end-to-end verification completed; trained model integration blocked.
> Sections 1-23 preserve the historical Day 1 baseline and proposals.
> Section 27 records the latest end-to-end integration status.
> Final cross-team approval remains pending.


## 1. Document Information

- Project: TerraSpectra
- Team: Strangers
- Backend Engineer: Kanishka Gupta
- Development Branch: Kanishka
- Contract Version: 1.0.0
- Milestone: Week 4 Day 1
- Review Date: 18 December 2026
- Status: Backend baseline frozen; integration proposal pending team sign-off

## 2. Purpose

This document establishes the verified backend API baseline
and proposed Week 4 integration contract between the
backend, frontend, machine learning and data engineering
components of TerraSpectra.

Existing verified functionality must remain backward
compatible during Week 4 development.

Proposed functionality must not be represented as
implemented until its implementation and testing are
complete.

## 3. Repository Baseline

| Component | Branch | Revision |
| --- | --- | --- |
| Backend | Kanishka | 4e84069 |
| Main | main | 71b3e50 |
| Machine Learning | Harsh | 03bdc53 |
| Data Engineering | khushi | 4f7ebf8 |
| Frontend | Ritik | 1be8e2b |

Week 3 pull request #15 has been merged into main.

The local backend branch and its remote branch are
fully synchronized.

No tracked content differences were reported between
the current backend branch and origin/main.

The reviewed team branches have not changed since
the previous integration review.

## 4. Verified Backend Baseline

- Python version: 3.12.10
- Passing backend tests: 357
- Failed tests: 0
- Existing warnings: 1
- Regression execution time: 4.47 seconds
- Dependency consistency: passed
- Python compilation: passed
- API smoke verification: passed

The existing Starlette TestClient deprecation warning
is retained as a non-blocking maintenance issue.

## 5. API Endpoint Contract

### 5.1 Existing Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | / | Application information |
| GET | /health | Service liveness |
| GET | /api/v1/status | System and inference readiness |
| POST | /api/v1/predictions | Synchronous prediction |
| GET | /openapi.json | OpenAPI specification |
| GET | /docs | Swagger documentation |
| GET | /redoc | ReDoc documentation |

### 5.2 Proposed Frontend-Compatible Endpoints

| Method | Endpoint | Planned Day |
| --- | --- | --- |
| GET | /api/v1/system/status | Day 2 |
| POST | /api/v1/analyze | Day 2 |
| GET | /api/v1/jobs/{job_id} | Day 3 |

The existing prediction and status endpoints will
remain available.

Frontend-compatible endpoints should reuse the existing
inference service and readiness infrastructure.

Separate duplicate inference implementations must
not be introduced.

The legacy multipart /predict endpoint is outside the
currently verified hyperspectral backend contract.

## 6. Prediction Request Contract

The existing prediction endpoint accepts:

| Field | Type | Default |
| --- | --- | --- |
| dataset_id | string or null | null |
| sensor_name | string or null | null |
| scene_id | string or null | null |
| tile_id | string or null | null |
| bounding_box | array or null | null |
| crs | string | EPSG:4326 |
| max_tiles | integer | Configured default |
| include_uncertainty | boolean | true |

### 6.1 Example Request

```json
{
  "dataset_id": "CONTRACT_TEST_DATASET",
  "sensor_name": "TEST_SENSOR",
  "scene_id": "TEST_SCENE",
  "tile_id": "TEST_TILE",
  "bounding_box": [73.0, 18.0, 74.0, 19.0],
  "crs": "EPSG:4326",
  "max_tiles": 1,
  "include_uncertainty": true
}
```

The example contains test identifiers and does not
reference an approved real hyperspectral dataset.

### 6.2 Validation Rules

- Unknown request fields are rejected.
- Optional identifiers cannot be empty or whitespace.
- Bounding boxes contain exactly four finite coordinates.
- Longitude values must be within -180 and 180.
- Latitude values must be within -90 and 90.
- Minimum longitude must be below maximum longitude.
- Minimum latitude must be below maximum latitude.
- Request CRS must be EPSG:4326.
- max_tiles must be a strict positive integer.
- max_tiles must not exceed the configured upper limit.

The default configured tile limit is currently 50.

Production execution limits require separate validation.

### 6.3 Proposed Frontend Request Compatibility

The frontend contract includes an optional
async_execution field.

The existing prediction request schema does not
accept this field.

The proposed frontend-compatible analysis schema
may accept async_execution=false.

Requests for asynchronous execution must be explicitly
rejected until asynchronous execution is implemented
and approved.

The existing prediction schema should remain compatible
with its verified behavior.

## 7. Successful Response Contract

Successful prediction responses use the existing
StandardResponseEnvelope.

Required envelope fields:

- status
- timestamp
- job_id
- data

The timestamp must use UTC.

The job identifier must be generated by the backend
execution workflow.

Example structure:

```json
{
  "status": "success",
  "timestamp": "2026-12-18T06:00:00Z",
  "job_id": "123e4567-e89b-42d3-a456-426614174000",
  "data": {}
}
```

This is an illustrative envelope, not an actual
prediction response.

## 8. Mock Execution Contract

The current backend mock response includes:

- prediction_type: MOCK_ONLY
- is_mock: true
- inference_status: simulated
- job_id
- message
- input_summary
- request_context

Mock execution must remain explicitly distinguishable
from actual model execution.

Mock responses must not claim:

- Actual trained model execution.
- Verified crop stress predictions.
- Real geographic observations.
- Confirmed crop disease.
- Validated model accuracy.

Frontend-compatible responses should expose explicit
mock indicators expected by the frontend adapter.

Missing mock indicators must not be interpreted
automatically as evidence of real inference.

Mock responses must not generate fabricated geographic
features presented as real observations.

## 9. System Status Contract

The existing GET /api/v1/status endpoint reports:

- status
- service
- version
- startup_completed
- inference

The inference object contains:

- mode
- mock_available
- model_ready
- real_inference_available
- initialization_state
- execution_limits_configured
- bounded_execution_available

### 9.1 Verified Default Runtime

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
    "initialization_state": "not_initialized",
    "execution_limits_configured": false,
    "bounded_execution_available": false
  }
}
```

### 9.2 Proposed Frontend Status Compatibility

The proposed GET /api/v1/system/status endpoint
should expose frontend-compatible readiness fields
while preserving truthful backend runtime state.

Proposed compatibility fields:

- model_ready
- active_adapter
- model_metadata
- mock_available
- real_inference_available

The active adapter may be reported as:

- mock
- real
- none

The real adapter must only be reported as active
when real bounded inference is available.

Unavailable model metadata must be represented
as null or omitted according to the agreed schema.

Mock availability must not cause model_ready to
be reported as true.

## 10. Real Model Execution Readiness

Real model execution requires:

1. Completed application startup.
2. Explicit model inference mode.
3. Explicit real inference authorization.
4. Validated execution limits.
5. Initialized bounded execution service.
6. Initialized compatible model adapter.
7. Context-aware bounded executor.

Production integration additionally requires approved
model artifacts, verified preprocessing and actual
data provider compatibility.

No silent fallback from model mode to mock mode
is permitted.

Unavailable model execution must return a controlled
service unavailable response.

## 11. Error Response Contract

The existing backend error response uses:

- status
- message
- code

Validation errors additionally include sanitized
validation details.

The proposed frontend compatibility contract should
retain code and expose error_code as an equivalent
identifier where appropriate.

Both identifiers must represent the same error.

A UTC timestamp may be added through the agreed
frontend-compatible error schema.

Raw exceptions, credentials, internal paths,
checkpoint locations and stack traces must not
be exposed to API clients.

### 11.1 HTTP Status Codes

| HTTP Status | Meaning | Status |
| --- | --- | --- |
| 200 | Successful synchronous response | Existing |
| 404 | Resource or route unavailable | Existing |
| 405 | Unsupported HTTP method | Existing |
| 422 | Invalid request or execution limit violation | Existing |
| 500 | Unexpected internal failure | Existing |
| 503 | Model or execution capacity unavailable | Existing |
| 504 | Execution timeout | Existing |
| 413 | Request body exceeds configured limit | Proposed |

The custom runtime error envelope should be reflected
accurately in the generated OpenAPI documentation.

## 12. Job Processing Contract

The existing backend supports internal job states:

- queued
- running
- completed
- failed

Internal job snapshots include:

- job_id
- status
- created_at
- started_at
- completed_at
- progress
- error

Job identifiers use UUID values.

Job timestamps use UTC.

Progress values range from 0.0 to 1.0.

Completed jobs must have progress equal to 1.0.

Failed jobs must contain sanitized error information.

### 12.1 Proposed Public Job Retrieval

Endpoint:

GET /api/v1/jobs/{job_id}

The proposed public job response should include:

- job_id
- status
- created_at
- updated_at
- progress
- result
- error

The public response may additionally preserve
started_at and completed_at.

Unknown or expired job identifiers should return
a controlled not-found response.

Malformed UUID values should return a controlled
validation response.

Completed job results should preserve the original
successful prediction envelope.

### 12.2 Execution Architecture

The proposed Week 4 prototype will remain
synchronous-first.

A bounded process-local job registry may be introduced
for job retrieval.

Registry capacity, retention duration, result size,
access policy and cleanup behavior must be defined
before implementation.

Process-local job storage is not durable or shared
between multiple server workers.

Asynchronous workers, persistent queues and distributed
job management remain deferred unless explicitly
approved and implemented.

## 13. Resource Protection Contract

The existing backend supports:

- Maximum requested tiles.
- Maximum reserved total patches.
- Maximum batch size.
- Process-local concurrent execution capacity.
- Cooperative execution deadlines.
- Workload reservation consistency checks.

The provider must reserve resources before performing
the corresponding bounded work.

Week 4 proposed protections include:

- Maximum HTTP request body size.
- Bounded job registry capacity.
- Bounded job retention.
- Response size protection.
- Duplicate workload policy.
- Defensive resource cleanup.

Cooperative deadlines do not forcibly terminate
arbitrary blocking provider or model operations.

No production-safe resource limit may be claimed
without representative verification.

## 14. Machine Learning Input Contract

Reviewed model:

TerraSpectra3DCNN

Selection status:

Provisional retained baseline.

### 14.1 Input Specification

| Parameter | Value |
| --- | --- |
| Provider layout | NCHW |
| Provider shape | [N, D, 9, 9] |
| Model layout | NCDHW |
| Model shape | [N, 1, D, 9, 9] |
| Data type | float32 |
| Minimum spectral depth | 8 |
| Exact spectral depth | Pending |
| Patch height | 9 |
| Patch width | 9 |
| Configured inference batch size | 8 |
| Wavelength ordering | Ascending after bad-band removal |
| Normalization | Training-fitted per-band standardization |

The 64-band benchmark configuration is not a
confirmed production spectral requirement.

The configured batch size of 8 is not an independently
verified production capacity limit.

### 14.2 Model Artifact Status

The reviewed final model configuration reports:

- Checkpoint identifier: null
- Checkpoint path: null
- Checkpoint status: untrained_awaiting_confirmed_dataset

No matching tracked model artifact was found in
the inspected ML and data branches.

External artifact availability remains unconfirmed.

Actual trained model execution remains blocked.

## 15. Classification and Score Contract

The provisional classification mapping is:

| Class ID | Label |
| --- | --- |
| 0 | healthy |
| 1 | stressed |
| -1 | unclassified_nodata |

NoData represents masked or excluded observations.

It is not a third trained prediction class in the
currently selected binary classification configuration.

The taxonomy remains provisional until dataset
annotations and ground truth are verified.

### 15.1 Score Semantics

The existing backend spatial formatter uses:

score_type: softmax_probability

The frontend contract currently expects:

score_type: softmax_score

A compatibility mapping requires agreement.

Softmax probabilities must not be presented as
calibrated confidence or confirmed disease probability.

Raw logits must not be constrained or presented
as probabilities.

### 15.2 Uncertainty

Uncertainty should be represented as a numeric
estimate or null.

Normalized predictive entropy is not a confidence
interval or a plus-minus error margin.

When uncertainty is disabled, frontend-facing
uncertainty values should be null or omitted according
to the agreed contract.

Complete suppression across legacy raw output fields
requires additional review.

## 16. Data Engineering Contract

The reviewed dataset configuration references:

doi:10.5061/dryad.2jm63xsrm

Current unresolved requirements:

- Verified local dataset path.
- Ground truth path.
- Exact spectral band indices.
- Wavelength metadata.
- Confirmed selected band count.
- Approved training-fitted normalizer.
- Verified source annotations.
- Real spatial split manifest.
- Request-driven bounded patch provider.

### 16.1 Preprocessing Configuration

- Patch size: 9 x 9
- Patch stride: 8
- Edge policy: exclude
- Maximum invalid fraction: 0.20
- Normalization: per-band standardization
- Normalizer fitting: training data only
- Nonfinite input rejection: enabled

The data preprocessing configuration enables
PCA with 10 components.

The previously reviewed ML baseline does not establish
compatibility with this PCA configuration.

PCA must not be enabled or disabled automatically
without approved model and preprocessing alignment.

The real provider must supply finite model-compatible
patches and verified metadata.

## 17. Geospatial Contract

### 17.1 Coordinate Standards

- Frontend CRS: EPSG:4326.
- Coordinate order: longitude, latitude.
- Bounding box order: min_lon, min_lat, max_lon, max_lat.
- Source CRS must be preserved separately.
- Coordinates must not be inferred without verified
  source transform and CRS information.

### 17.2 Spatial Metadata

The backend supports:

- scene_id
- tile_id
- patch_id
- source_id
- source_crs
- crs
- spatial_resolution_m
- center_coords
- row
- column
- dataset_index

Unknown metadata must remain null or absent.

Acquisition dates, sensor details and spatial
resolution must not be fabricated.

### 17.3 Geometry Policy

The current backend supports:

- Point geometry for provider-verified coordinates.
- Null geometry for unverified or unavailable coordinates.

Polygon or MultiPolygon output requires verified
spatial boundaries and an approved geometry contract.

The provider verification flag does not independently
prove geographic correctness.

### 17.4 Spatial Feature Contract

Existing feature fields:

- type
- id
- geometry
- properties

Existing properties include:

- sample_index
- class_id
- label
- score
- score_type
- scores
- uncertainty
- scene_id
- tile_id
- patch_id
- metadata
- is_mock
- coordinate_status

The frontend compatibility layer must preserve
these semantics.

A separate frontend class field or mock indicator
may be added through an agreed compatibility schema.

## 18. CORS and Request Correlation

CORS is not configured in the verified baseline.

The proposed Week 4 configuration should support:

- Explicit allowed frontend origins.
- Approved HTTP methods.
- Approved request headers.
- Exposure of X-Request-ID.

The local frontend origin http://localhost:5173
is a development candidate and requires confirmation.

Wildcard production origins must not be enabled
without an approved access policy.

The backend generates request identifiers independently
of client-provided identifiers.

Request IDs and job IDs must remain distinguishable.

## 19. Frontend Compatibility Matrix

| Area | Current Backend | Proposed Alignment |
| --- | --- | --- |
| Prediction | /predictions | Add /analyze |
| Readiness | /status | Add /system/status |
| Job retrieval | Internal only | Add public job endpoint |
| Error identifier | code | Compatible error_code |
| Mock flag | is_mock | Explicit frontend mapping |
| Score type | softmax_probability | Agreed score mapping |
| Geometry | Point or null | Frontend support verification |
| Execution | Synchronous | Synchronous-first |
| Async request | Unsupported | Explicit rejection |
| CORS | Missing | Configurable origins |
| Request ID | Response header | Browser exposure |

The frontend specification version 2.1.0 remains
pending final live cross-team sign-off.

## 20. Deferred Functionality

The following capabilities are not part of the
verified Day 1 implementation:

- Actual trained model inference.
- Real raster-to-model integration.
- Persistent asynchronous job processing.
- Distributed execution capacity.
- Durable job storage.
- Raster download endpoints.
- Unverified polygon generation.
- Confirmed crop disease diagnosis.
- Production security certification.
- Production deployment verification.

## 21. Integration Acceptance Requirements

Before final integration approval:

1. Existing backend regression tests must pass.
2. Frontend-compatible API contract tests must pass.
3. Mock responses must remain explicitly identified.
4. Real model readiness must remain truthful.
5. Error responses must remain sanitized.
6. Job storage and execution must remain bounded.
7. Geographic metadata must preserve verified provenance.
8. Approved model and preprocessing artifacts must align.
9. Actual inference must be verified before real mode
   is enabled.
10. Live frontend compatibility must be verified.

## 22. Contract Sign-Off Status

| Stakeholder | Review Status |
| --- | --- |
| Backend | Baseline reviewed; proposal prepared |
| Machine Learning | Final confirmation pending |
| Data Engineering | Final confirmation pending |
| Frontend | Final live sign-off pending |

This document establishes the backend implementation
baseline and proposed compatibility contract.

It does not claim final cross-team approval.

## 23. Conclusion

The Week 4 Day 1 backend audit confirms that the
existing backend is operational in mock mode and
supported by 357 passing automated tests.

The proposed compatibility contract provides a
foundation for Week 4 frontend integration,
resource protection and deployment preparation.

Real inference and production readiness remain
dependent on unresolved external integration
requirements and final verification.

## 24. Week 4 Day 2 Implementation Addendum

### 24.1 Verification Status

- Backend branch: Kanishka
- Starting revision: c577edb
- Frontend reference revision: 1be8e2b
- Backend tests: 456 passed, 0 failed, 1 existing warning
- Live backend verification: 38/38 checks passed
- Browser API connectivity: verified in mock mode
- Cross-team sign-off: pending

### 24.2 Implemented Public Endpoints

| Method | Endpoint | Status |
| --- | --- | --- |
| GET | /api/v1/system/status | Implemented and verified |
| POST | /api/v1/analyze | Implemented and verified |
| GET | /api/v1/jobs/{job_id} | Implemented and verified |

Legacy prediction and readiness routes remain available.

The compatibility endpoints reuse existing inference
and readiness infrastructure.

### 24.3 Analysis Request Compatibility

The frontend analysis request accepts the existing
prediction fields and optional async_execution.

async_execution defaults to false and must be a
strict boolean. True is explicitly rejected with HTTP 422.

The legacy prediction request contract remains unchanged.

### 24.4 Frontend Response Compatibility

Successful analysis responses preserve the standard
response envelope and expose _isMock, _isSampleFixture
and an explanatory message.

Mock responses contain no fabricated spatial features
or model metrics.

The compatibility formatter maps softmax_probability
to softmax_score for applicable model responses.
This does not establish calibrated confidence.

Frontend class aliases preserve the underlying labels.

Real model response formatting is fixture-tested.
Actual trained model inference remains unverified.

### 24.5 Readiness Contract

The frontend status endpoint exposes:

- status, service and version
- startup_completed
- model_ready
- mock_available
- real_inference_available
- analysis_available
- active_adapter
- _isMock
- model_metadata
- inference
- timestamp

Verified mock runtime reports model_ready=false,
real_inference_available=false and active_adapter=mock.

### 24.6 Error Compatibility

Frontend-compatible errors include status, message,
code, error_code and a UTC timestamp.

Validation errors additionally include sanitized details.

code and error_code represent the same error identifier.

Unknown jobs return HTTP 404 with HTTP_404.

Unexpected failures are sanitized. Legacy error
envelopes remain unchanged.

### 24.7 Public Job Retrieval

The public job response contains:

- job_id: nonempty string
- status: completed
- created_at: UTC timestamp
- updated_at: UTC timestamp
- progress: 1.0
- result: original successful analysis envelope
- error: null

Public identifiers are not restricted to UUID syntax,
allowing compatible synthetic execution identifiers.

Unknown identifiers return HTTP 404.

The public endpoint does not expose queued, running
or failed asynchronous job states.

The internal job lifecycle contract remains unchanged.

### 24.8 Registry Resource Limits

| Resource | Default |
| --- | --- |
| Maximum jobs | 100 |
| Retention | 1800 seconds |
| Maximum serialized job size | 2 MiB |
| Maximum total serialized payload | 32 MiB |
| Eviction | FIFO |
| Storage | Process-local memory |

Registry operations use locking and serialized snapshots
to prevent shared mutable result references.

Expired entries are removed during registry operations.
Application shutdown clears the registry.

Retention is best-effort. Oversized results may succeed
without being stored.

Duplicate IDs are rejected by the registry, but the
analysis endpoint does not yet distinguish duplicate
rejection from other retention failures. A duplicate
could therefore return success while an earlier result
remains retained. API-level handling requires hardening.

These limits do not establish general HTTP response
size protection or production memory capacity.

### 24.9 CORS

Approved local development origins:

- http://localhost:5173
- http://127.0.0.1:5173

Origins are configured through CORS_ALLOWED_ORIGINS.
The default environment template uses an empty list.

Allowed methods: GET, POST and OPTIONS.

Allowed request headers: Accept and Content-Type.

Exposed response header: X-Request-ID.

Credentialed CORS is disabled.

Allowed and unauthorized preflight behavior was
verified against the running backend.

CORS does not replace authentication or job ownership.

### 24.10 Deferred Capabilities

- Actual trained model inference
- Persistent and distributed job storage
- Asynchronous execution
- Authentication and job ownership
- General request and response size protection
- Legacy multipart /predict
- Production security and deployment verification

The Day 2 implementation is locally verified in mock
mode. Final frontend, ML, data engineering and team
approval remains pending.

## 25. Week 4 Day 3 Resource Management Contract

- Atomic duplicate retained job ID rejection.
- Explicit registry storage outcomes.
- Public job ID validation: 1-200 characters.
- Configurable request body limits, including chunked requests.
- Configurable serialized response size limits.
- Shared admission control across both prediction endpoints.
- Duplicate active normalized workload rejection.
- Sequential repeated requests remain supported.
- Application startup initializes admission resources.
- Capacity is released after successful and failed execution.
- Internal queued, running, completed and failed states verified.
- Public job retrieval remains completed-only.

| Resource | Default |
| --- | --- |
| MAX_ANALYSIS_REQUEST_BYTES | 65536 bytes |
| MAX_ANALYSIS_RESPONSE_BYTES | 4194304 bytes |
| MAX_ACTIVE_ANALYSES | 4 per process |
| Maximum retained jobs | 100 |
| Registry TTL | 1800 seconds |
| Maximum stored job | 2 MiB |
| Total serialized registry payload | 32 MiB |

| HTTP status | Behavior |
| --- | --- |
| 409 | Duplicate retained job ID or identical active workload |
| 413 | Oversized analysis request |
| 422 | Invalid request or malformed job ID |
| 404 | Unknown, expired or evicted job |
| 503 | Execution capacity unavailable |
| 504 | Cooperative execution timeout |
| 500 | Oversized serialized analysis response |

Public job ID pattern: ^[A-Za-z0-9][A-Za-z0-9._-]*$

Limits apply to POST /api/v1/analyze and POST /api/v1/predictions.

Registry retention limits remain independent of HTTP response limits.

| Verification | Result |
| --- | --- |
| Previous baseline | 456 tests |
| New Day 3 tests | 21 |
| Complete regression | 477 passed, 1 warning |
| Targeted tests | 106 passed |
| Live API verification | 38/38 passed |
| Failed tests | 0 |

- Actual trained model inference remains unverified.
- Public asynchronous execution is unsupported.
- Job storage and admission control remain process-local.
- Authentication and job ownership remain unimplemented.
- Response size checks occur after serialization.
- Resource limits do not guarantee peak process memory.
- Cooperative deadlines do not forcibly interrupt blocking operations.
- Production concurrency, rate limiting and deployment remain pending.

## 26. Week 4 Day 4 Security and Configuration Contract

- Environment-specific configuration profiles.
- Strict production debug protection.
- Production Swagger, ReDoc and OpenAPI routes disabled.
- Explicit HTTPS-only production CORS origins.
- API prefix validation.
- Environment file ignore rules verified.
- Configuration error input hiding.
- Defensive model adapter readiness checks.
- Invalid runtime mode fails closed.
- Invalid initialization state is not exposed.
- Structured prediction context filtering.
- Request and job identifier correlation.
- Documentation route logging.
- Controlled and unexpected error sanitization tests.
- Synthetic checkpoint failure protection tests.
- Client-supplied artifact reference rejection tests.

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

Invalid deployment configurations are rejected.

Unexpected failures remain sanitized. Public readiness does not advertise real inference without a valid runtime.

Request and job identifiers support structured correlation without logging request bodies or authorization header values in the verified application events.

| Verification | Result |
| --- | --- |
| Previous backend baseline | 477 passing tests |
| New security tests | 24 |
| Complete backend regression | 501 passed, 1 warning |
| Targeted security tests | 24 passed |
| Live security verification | 34/34 passed |
| Dependency consistency | Passed |
| Installed packages audited | 30/30 |
| Missing packages | 0 |
| Version mismatches | 0 |
| Skipped packages | 0 |
| Known vulnerabilities detected | 0 |
| Failed automated tests | 0 |

- Actual trained model inference remains unverified.
- Approved real model loader and data provider remain pending.
- Production profile was verified locally, not on a deployed HTTPS server.
- Authentication, job ownership and authorization remain unimplemented.
- CORS is not authentication or authorization.
- General-purpose log secret redaction is not implemented.
- Dependency audit covers the installed package inventory at verification time.
- Zero known vulnerabilities detected does not guarantee vulnerability-free software.
- Production secrets management, rate limiting and deployment remain pending.
- The existing TestClient deprecation warning remains.

## 27. Week 4 Day 5 Integration Acceptance

- Cross-team artifact and readiness audit.
- Complete mock analysis and retained job retrieval testing.
- Synthetic bounded execution pipeline verification.
- Model-shaped geospatial contract verification using isolated test fixtures.
- Verified and unverified coordinate behavior.
- Uncertainty preference preservation.
- Missing model and execution authorization protection.
- Provider, model, timeout, capacity and output failure recovery.
- Invalid input rejection before inference.
- Verification that unavailable model execution never falls back silently.
- Reproducible live API latency and resource benchmarking.

| Verification | Result |
| --- | --- |
| Previous backend baseline | 501 passing tests |
| New Day 5 integration tests | 16 |
| Complete backend regression | 517 passed, 1 warning |
| Targeted integration tests | 16 passed |
| Live integration checks | 25/25 passed |
| Sequential measured requests | 250/250 successful |
| Concurrent measured requests | 20/20 successful |
| Failed benchmark requests | 0 |

Unavailable model execution returns HTTP 503 without mock fallback.

Public job retrieval remains completed-only.

Actual trained model integration remains blocked.

- TerraSpectra3DCNN remains the provisional selected model.
- No approved real-data trained checkpoint is available.
- Authenticated Dryad dataset access remains pending.
- Dataset provenance and license confirmation remain pending.
- Verified normalization and preprocessing artifacts remain unavailable.
- Wavelength order, class semantics and ground truth remain unconfirmed.
- The data patch size and model input contract require final alignment.
- Real-scene NoData and geospatial alignment remain unverified.
- Actual trained model inference remains disabled.

## Week 4 Final API Acceptance

The final backend API contract preserves the implemented
synchronous analysis routes and completed job retrieval.

Verified in the final mock integration:

- POST /api/v1/analyze
- GET /api/v1/system/status
- GET /api/v1/jobs/{job_id}

Legacy prediction and health behavior remain compatible.

Mock responses preserve MOCK_ONLY provenance,
_isMock=true and _isSampleFixture=false.

Mock results contain no fabricated features or metrics.

Final automated regression: 517 passed, 1 warning.
Final live verification: 31/31 checks passed.

Actual trained model readiness and scientific inference
remain unverified.

Refer to the [final integration report](week4_final_integration_report.md).
