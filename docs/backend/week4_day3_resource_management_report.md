# TerraSpectra - Week 4 Day 3 Backend Resource Management Report

## 1. Milestone Information

- Project: TerraSpectra
- Team: Strangers
- Backend Engineer: Kanishka Gupta
- Branch: Kanishka
- Milestone: Week 4 Day 3
- Previous milestone commit: acacf04
- Runtime: Mock mode and synthetic execution fixtures

## 2. Implementation Summary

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

## 3. Resource Configuration

| Resource | Default |
| --- | --- |
| MAX_ANALYSIS_REQUEST_BYTES | 65536 bytes |
| MAX_ANALYSIS_RESPONSE_BYTES | 4194304 bytes |
| MAX_ACTIVE_ANALYSES | 4 per process |
| Maximum retained jobs | 100 |
| Registry TTL | 1800 seconds |
| Maximum stored job | 2 MiB |
| Total serialized registry payload | 32 MiB |

## 4. API Error Contract

| HTTP status | Behavior |
| --- | --- |
| 409 | Duplicate retained job ID or identical active workload |
| 413 | Oversized analysis request |
| 422 | Invalid request or malformed job ID |
| 404 | Unknown, expired or evicted job |
| 503 | Execution capacity unavailable |
| 504 | Cooperative execution timeout |
| 500 | Oversized serialized analysis response |

## 5. Automated Verification

| Verification | Result |
| --- | --- |
| Previous baseline | 456 tests |
| New Day 3 tests | 21 |
| Complete regression | 477 passed, 1 warning |
| Targeted tests | 106 passed |
| Live API verification | 38/38 passed |
| Failed tests | 0 |

Full regression time: 7.55 seconds.

## 6. Live Verification

| Category | Checks passed |
| --- | --- |
| Health and readiness | 5 |
| API contract | 4 |
| Analysis and job retrieval | 11 |
| Invalid requests | 4 |
| Request size protection | 8 |
| CORS and legacy compatibility | 6 |
| Total | 38/38 |

A temporary local mock server verified HTTP behavior and chunked request protection. The server remained healthy after oversized request rejection.

## 7. Lifecycle Regression Fix

An initial lifecycle regression exposed missing admission state after application state reset. Startup initialization was corrected and regression tests were added. All 477 tests passed subsequently.

## 8. Known Limitations

- Actual trained model inference remains unverified.
- Public asynchronous execution is unsupported.
- Job storage and admission control remain process-local.
- Authentication and job ownership remain unimplemented.
- Response size checks occur after serialization.
- Resource limits do not guarantee peak process memory.
- Cooperative deadlines do not forcibly interrupt blocking operations.
- Production concurrency, rate limiting and deployment remain pending.

## 9. Final Acceptance Status

The synchronous Week 4 Day 3 backend resource management milestone is locally verified. Production deployment and trained model acceptance remain pending.
