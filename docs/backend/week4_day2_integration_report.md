# TerraSpectra - Week 4 Day 2 Backend Integration Report

## 1. Project Information

| Field | Details |
| --- | --- |
| Project | TerraSpectra |
| Team | Strangers |
| Backend Engineer | Kanishka Gupta |
| Development Branch | Kanishka |
| Milestone | Week 4 Day 2 |
| Backend Baseline Commit | c577edb |
| Frontend Reference Commit | 1be8e2b |
| Verification Mode | Mock |
| Implementation Status | Locally verified |
| Cross-Team Acceptance | Pending |
| Production Readiness | Not established |

## 2. Executive Summary

Week 4 Day 2 focused on implementing frontend-compatible
backend APIs, aligning request and response contracts,
introducing bounded synchronous job retrieval, configuring
CORS, and verifying live frontend-backend communication.

The backend passed 456 automated tests and 38 live
verification checks.

Browser-based system readiness and analysis requests
successfully communicated with the running FastAPI backend.

A job generated through the frontend was successfully
retrieved from the backend Job Registry.

Actual trained model inference remains unverified.

## 3. Completed Backend Implementation

- Frontend-compatible analysis endpoint.
- Frontend-compatible system readiness endpoint.
- Frontend-compatible response schemas.
- Prediction response formatting and provenance preservation.
- Explicit mock and sample fixture indicators.
- Structured frontend error responses.
- Sanitized validation and internal server errors.
- Configurable CORS origin allowlist.
- Browser exposure of X-Request-ID.
- Legacy API compatibility.
- Bounded process-local Job Registry.
- Completed synchronous job retrieval.
- Registry lifecycle and shutdown cleanup.
- OpenAPI route and response schema registration.

## 4. Implemented API Endpoints

| Method | Endpoint | Status |
| --- | --- | --- |
| GET | / | Available |
| GET | /health | Verified |
| GET | /api/v1/status | Legacy compatible |
| POST | /api/v1/predictions | Legacy compatible |
| GET | /api/v1/system/status | Verified |
| POST | /api/v1/analyze | Verified |
| GET | /api/v1/jobs/{job_id} | Verified |

Asynchronous execution is explicitly unsupported.

Requests containing async_execution=true return HTTP 422.

Legacy multipart /predict is not implemented.

## 5. Backend Integration Architecture

```text
Frontend Dashboard
        |
        v
Frontend-Compatible API Router
        |
        v
Request Validation
        |
        v
Existing Inference Service
        |
        v
Frontend Response Formatter
        |
        +----------------------+
        |                      |
        v                      v
Analysis Response       Bounded Job Registry
                               |
                               v
                        Job Retrieval API
```

The current verified runtime uses the mock inference
adapter.

The existing internal inference and job lifecycle
infrastructure remains available.

## 6. Job Registry Implementation

Successful synchronous analyses are eligible for
temporary retention in the Job Registry.

| Resource | Default |
| --- | --- |
| Maximum retained jobs | 100 |
| Retention duration | 1800 seconds |
| Maximum serialized job size | 2 MiB |
| Maximum total serialized payload | 32 MiB |
| Eviction policy | FIFO |
| Storage | Process-local memory |
| Locking | RLock |

Implemented safeguards:

- Bounded job count.
- Bounded serialized payload storage.
- Expiration using a monotonic clock.
- FIFO eviction.
- Concurrent access protection.
- Duplicate identifier rejection at registry level.
- Job identity consistency validation.
- Timestamp ordering validation.
- Serialized result snapshots.
- Mutable result isolation.
- Application shutdown cleanup.

The registry is not a persistent database or an
asynchronous execution queue.

Registry limits apply to serialized payloads, not
complete application memory consumption.

## 7. Automated Test Results

| Test Category | Passing Tests |
| --- | ---: |
| Previous backend regression baseline | 357 |
| Frontend compatibility integration | 46 |
| Job Registry unit tests | 29 |
| Frontend job API integration | 24 |
| Total | 456 |

New automated tests: 99.

Recorded full regression result:

```text
456 passed, 1 warning in 6.52s
```

Additional verification:

- Python compilation: Passed.
- Dependency consistency check: Passed.
- Test collection: Passed.
- Git whitespace check: Passed.

The existing Starlette TestClient dependency deprecation
warning remains a non-blocking maintenance issue.

## 8. Live API Verification

| Verification | Result |
| --- | --- |
| Health endpoint | HTTP 200 |
| System readiness | HTTP 200 |
| Synchronous analysis | HTTP 200 |
| Completed job retrieval | HTTP 200 |
| Unknown job | HTTP 404 |
| Invalid bounding box | HTTP 422 |
| Unsupported asynchronous execution | HTTP 422 |
| Allowed CORS preflight | HTTP 200 |
| Unauthorized CORS preflight | HTTP 400 |
| Legacy unknown route | HTTP 404 |

Live verification totals:

- Analysis and job retrieval checks: 13/13.
- Health, readiness, errors and CORS checks: 25/25.
- Combined live backend checks: 38/38.

The original analysis response was preserved during
completed job retrieval.

## 9. Frontend Integration Verification

Frontend reference branch: origin/Ritik.

Frontend reference commit: 1be8e2b.

The frontend was inspected using an isolated detached
Git worktree.

No frontend source files were modified.

Local integration configuration:

| Component | Address |
| --- | --- |
| Backend | http://127.0.0.1:8000 |
| Frontend | http://127.0.0.1:5173 |

Verified browser requests:

- GET /api/v1/system/status: HTTP 200.
- POST /api/v1/analyze: HTTP 200.
- Correct configured CORS origin.
- X-Request-ID response header.
- Successful retrieval of a frontend-generated job
  through the backend API.

Frontend verification results:

| Verification | Result |
| --- | --- |
| Lint | Passed |
| Production build | Passed |
| Default mock-mode tests | 121/121 passed |
| Connected-mode tests | 116/121 passed |
| Browser API connectivity | Passed |
| Dashboard mock indicators | Verified |
| Complete map rendering | Not verified |
| Console verification | Errors identified |

The connected-mode test failures involved mock-specific
expectations. These tests have not been rerun after
the completed Job Registry implementation.

Full connected-mode frontend acceptance remains pending.

## 10. Mock Provenance and Data Integrity

Verified mock responses include:

- prediction_type: MOCK_ONLY
- is_mock: true
- inference_status: simulated
- _isMock: true
- _isSampleFixture: false
- features: []
- metrics: null

The dashboard displayed:

- Demo Mode.
- Zero spatial patches.
- Zero stress alerts.
- No mean model score.
- Provisional demo warning.

No verified disease predictions or actual crop stress
measurements were produced.

Zero displayed alerts must not be interpreted as
evidence that a crop is healthy.

## 11. Known Frontend Issues

### 11.1 MapLibre Worker Loading

Observed browser console error:

```text
Error: Worker failed to load.
Check that the worker URL is correct.
```

Four error occurrences were visible during the final
browser console inspection.

Affected frontend components include the MapLibre
and React Map GL rendering stack.

The precise root cause remains unconfirmed.

Backend API requests continued to return HTTP 200.

Proposed owner: Frontend team.

### 11.2 Demo Banner Provenance

The dashboard displays a sample geometry warning
when the backend response contains no sample fixture
and no spatial features.

The frontend should distinguish backend mock responses
from local sample geometry fixtures.

Proposed owner: Frontend team.

### 11.3 Connected-Mode Tests

Five frontend tests failed during connected-mode
verification because their expectations were based
on mock behavior.

Connected-mode test expectations require review and
reverification against the updated backend.

Proposed owner: Frontend team.

## 12. Known Backend Limitations

| Limitation | Status |
| --- | --- |
| Actual trained model inference | Unverified |
| Request-driven raster processing | Pending |
| Asynchronous execution | Unsupported |
| Persistent job storage | Not implemented |
| Distributed job storage | Not implemented |
| Job authentication and ownership | Not implemented |
| Duplicate job ID API handling | Open |
| Explicit retention failure reporting | Open |
| Legacy multipart /predict | Not implemented |
| General HTTP body size protection | Pending |
| Production deployment verification | Pending |

Job retention is best-effort.

Oversized analysis responses may return HTTP 200
without being retained.

Unknown, expired, evicted or unretained jobs return
HTTP 404.

The registry rejects duplicate job identifiers.
However, the analysis endpoint currently does not
distinguish duplicate rejection from other retention
failures.

A repeated identifier could therefore return a
successful analysis response while an earlier
response remains retained.

This requires API-level hardening before production use.

CORS is not authentication or authorization.

## 13. Implementation Files

### Modified Files

- .env.example
- backend/app/core/config.py
- backend/app/core/exceptions.py
- backend/app/core/lifespan.py
- backend/app/core/middleware.py
- backend/app/main.py

### New Implementation Files

- backend/app/api/v1/frontend.py
- backend/app/schemas/frontend.py
- backend/app/services/frontend_formatter.py
- backend/app/services/job_registry.py

### New Test Files

- backend/tests/test_frontend_integration.py
- backend/tests/test_frontend_job_integration.py
- backend/tests/test_job_registry.py

Total implementation and test files: 13.

## 14. Documentation Updates

- backend/README.md
- docs/backend/api_examples.md
- docs/backend/week4_api_contract.md
- docs/backend/week4_integration_checklist.md
- docs/backend/week4_open_issues.md
- docs/backend/week4_day2_integration_report.md

Total documentation files: 6.

Expected total milestone changes: 19 files.

## 15. Cross-Team Handoff

### Frontend Team

- Investigate MapLibre worker loading.
- Verify complete basemap rendering.
- Correct mock and sample fixture banner distinction.
- Review connected-mode test expectations.
- Verify real spatial feature rendering when available.
- Confirm compatibility endpoint acceptance.

### Machine Learning Team

- Provide approved trained model artifacts.
- Confirm model input and preprocessing contracts.
- Confirm output labels and score semantics.
- Confirm uncertainty interpretation.
- Support actual trained model inference verification.

### Data Engineering Team

- Confirm approved dataset and sensor identifiers.
- Provide verified request-driven data access.
- Confirm spatial metadata and CRS handling.
- Confirm scene, tile and patch conventions.

### Backend Team

- Complete final regression and source review.
- Harden duplicate job ID API handling.
- Define explicit retention failure semantics.
- Define authentication and job ownership requirements.
- Integrate verified model and data provider artifacts.
- Complete production security verification.

Ownership assignments are proposed and remain subject
to team confirmation.

## 16. Final Acceptance Status

| Acceptance Area | Status |
| --- | --- |
| Backend compatibility implementation | Verified |
| Automated backend regression | Passed |
| Live backend API verification | Passed |
| Frontend-backend API communication | Verified |
| Completed synchronous job retrieval | Verified |
| Mock provenance | Verified |
| Full frontend acceptance | Pending |
| Actual trained model inference | Pending |
| Production readiness | Not established |
| Cross-team approval | Pending |
| Final Git submission | Pending |

## 17. Conclusion

Week 4 Day 2 establishes a locally verified
frontend-compatible backend integration milestone.

The implementation preserves legacy compatibility,
introduces bounded synchronous job retrieval, exposes
structured errors, and supports browser communication
through explicit CORS configuration.

The verified milestone is limited to local mock-mode
integration.

Actual model execution, full frontend acceptance,
production security and final cross-team approval
remain outstanding.

## 18. Related Documentation

- [Backend README](../../backend/README.md)
- [Week 4 API Contract](week4_api_contract.md)
- [Integration Checklist](week4_integration_checklist.md)
- [Open Issues](week4_open_issues.md)
- [API Examples](api_examples.md)
