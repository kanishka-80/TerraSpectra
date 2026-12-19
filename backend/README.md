# TerraSpectra Backend

FastAPI backend for the TerraSpectra hyperspectral crop
stress intelligence platform.

## Project Status

- Team: Strangers
- Backend Engineer: Kanishka Gupta
- Development branch: Kanishka
- Milestone: Week 4 final backend acceptance
- Runtime: Mock mode verified
- Actual trained model inference: Not verified
- Production readiness: Not established

## Prerequisites

- Python 3.10 or later
- pip
- Git

Python 3.12 is used in the verified development environment.

## Setup

Run from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
```

## Start Backend

```powershell
$env:INFERENCE_MODE = "mock"
$env:DEBUG = "False"
$env:CORS_ALLOWED_ORIGINS = '["http://localhost:5173","http://127.0.0.1:5173"]'

python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Keep the backend terminal running during API verification.

API URL: http://127.0.0.1:8000

## API Documentation

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI: http://127.0.0.1:8000/openapi.json

## Available Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | / | Application information |
| GET | /health | Application health |
| GET | /api/v1/status | Legacy inference readiness |
| POST | /api/v1/predictions | Legacy synchronous prediction |
| GET | /api/v1/system/status | Frontend-compatible readiness |
| POST | /api/v1/analyze | Frontend-compatible synchronous analysis |
| GET | /api/v1/jobs/{job_id} | Retrieve a retained completed analysis |

The legacy API routes remain available.

## Frontend Analysis Request

POST /api/v1/analyze

```json
{
  "dataset_id": "AVIRIS_CHENNAI_RICE_01",
  "sensor_name": "AVIRIS-NG",
  "bounding_box": [80.2, 13.08, 80.215, 13.095],
  "crs": "EPSG:4326",
  "max_tiles": 50,
  "include_uncertainty": true,
  "async_execution": false
}
```

Bounding box order:

[min_lon, min_lat, max_lon, max_lat]

The example identifiers do not establish verified dataset
availability or actual geographic observations.

Asynchronous execution is not supported.
Requests containing async_execution=true return HTTP 422.

## Mock Execution

Mock analysis responses explicitly include:

- prediction_type: MOCK_ONLY
- is_mock: true
- inference_status: simulated
- _isMock: true
- _isSampleFixture: false
- features: []
- metrics: null

Mock responses do not represent actual crop stress,
disease predictions or trained model execution.

## Job Retrieval

Successful synchronous analyses are eligible for
temporary retention in the process-local Job Registry.

GET /api/v1/jobs/{job_id}

Retained completed jobs include:

- job_id
- status: completed
- created_at
- updated_at
- progress: 1.0
- result: original successful analysis response
- error: null

### Registry Defaults

| Setting | Value |
| --- | --- |
| Maximum retained jobs | 100 |
| Retention duration | 1800 seconds |
| Maximum serialized job size | 2 MiB |
| Maximum total serialized payload size | 32 MiB |
| Eviction policy | FIFO |
| Storage | Process-local memory |
| Concurrency protection | RLock |

The registry is cleared during application shutdown.
Expired, evicted, oversized or unknown jobs return HTTP 404.

Oversized analysis results may still return HTTP 200
without being retained.

Registry limits apply to serialized payloads and do not
represent a complete process memory limit.

## Frontend Integration

For local frontend development, configure:

```powershell
$env:VITE_API_BASE_URL = "http://127.0.0.1:8000"

npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Run the frontend command from the frontend directory.

The backend supports explicit CORS origins, GET, POST,
OPTIONS and browser exposure of X-Request-ID.

CORS is not authentication or authorization.

## Error Handling

Frontend-compatible endpoints return sanitized errors
containing status, message, code, error_code and a UTC
timestamp.

Validation failures additionally include sanitized details.

Legacy error responses retain their existing structure.

## Run Tests

```powershell
python -m pip check
python -m compileall -q backend/app backend/tests
python -m pytest backend/tests -q
```

## Week 4 Day 2 Verification

| Metric | Result |
| --- | --- |
| Previous backend baseline | 357 passing tests |
| New frontend integration tests | 46 |
| New Job Registry tests | 29 |
| New job API integration tests | 24 |
| Total passing backend tests | 456 |
| Failed backend tests | 0 |
| Existing warnings | 1 |
| Regression execution time | 6.52 seconds |
| Live backend checks | 38/38 passed |

Browser-based readiness and analysis requests returned
HTTP 200. A frontend-generated job was successfully
retrieved from the backend.

## Known Limitations

- Actual trained model inference remains unverified.
- Approved model and preprocessing artifacts are pending.
- Real request-driven raster processing remains pending.
- Asynchronous job execution is unsupported.
- Job storage is not persistent or shared across workers.
- Job authentication and ownership checks are not implemented.
- Duplicate retained job IDs return HTTP 409.
- Legacy multipart /predict is not implemented.
- Analysis request and response protection implemented; broader production protection remains pending.
- Frontend MapLibre worker loading requires investigation.
- Production security and deployment remain unverified.

## Additional Documentation

- [API examples](../docs/backend/api_examples.md)
- [Week 4 API contract](../docs/backend/week4_api_contract.md)
- [Integration checklist](../docs/backend/week4_integration_checklist.md)
- [Open issues](../docs/backend/week4_open_issues.md)

## Week 4 Day 3: Resource Protection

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

[Day 3 report](../docs/backend/week4_day3_resource_management_report.md)

## Week 4 Day 4: Security and Observability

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

[Day 4 security report](../docs/backend/week4_day4_security_report.md)

## Week 4 Day 5: End-to-End Integration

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

- TerraSpectra3DCNN remains the provisional selected model.
- No approved real-data trained checkpoint is available.
- Authenticated Dryad dataset access remains pending.
- Dataset provenance and license confirmation remain pending.
- Verified normalization and preprocessing artifacts remain unavailable.
- Wavelength order, class semantics and ground truth remain unconfirmed.
- The data patch size and model input contract require final alignment.
- Real-scene NoData and geospatial alignment remain unverified.
- Actual trained model inference remains disabled.

[Integration report](../docs/backend/week4_day5_integration_report.md)

[Performance report](../docs/backend/week4_day5_performance_report.md)

## Week 4 Day 6 - Local Deployment and Demo

The backend local mock demonstration can be started with:

    python backend/scripts/run_demo.py

Run automated demonstration verification using:

    python backend/scripts/run_demo.py --verify

Verified results:

- Fresh environment installation: 29 pinned requirements.
- Full backend regression: 517 passed, 1 warning.
- Live demonstration: 31/31 checks passed.
- Single-worker loopback deployment.
- No real trained model readiness claim.

See the [deployment guide](../docs/backend/week4_day6_deployment_guide.md)
and [Day 6 report](../docs/backend/week4_day6_deployment_report.md).

Docker and production deployment were not verified.

## Week 4 Final Backend Acceptance

Week 4 backend implementation is completed within the
verified mock integration scope.

- Final backend regression: 517 passed, 1 warning.
- Final live backend verification: 31/31.
- Frontend mock unit tests: 121/121.
- Browser analysis and completed job retrieval: verified.
- Local demonstration: verified.
- Actual trained model and data integration: blocked.
- Full frontend map rendering acceptance: pending.
- Production deployment: not verified.

Final documentation:

- [Backend completion report](../docs/backend/week4_final_backend_report.md)
- [Integration report](../docs/backend/week4_final_integration_report.md)
- [Cross-team handoff](../docs/backend/week4_final_handoff.md)
- [Deployment guide](../docs/backend/week4_day6_deployment_guide.md)

Start the verified local demonstration:

    python backend/scripts/run_demo.py
