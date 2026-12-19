
# TerraSpectra Backend - Week 4 Open Issues

> Sections 1-11 preserve the Day 1 issue register.
> Section 15 records the latest Day 5 integration status.
> Unlisted issues retain their previous status.


## 1. Purpose

Consolidate unresolved Week 3 integration dependencies
and backend maintenance requirements for Week 4 planning.

This document supplements the detailed blocker register:

docs/backend/week3_integration_blockers.md

Issue priorities are proposed and require team confirmation.

## 2. Priority Definitions

- P0: Blocks actual trained model integration.
- P1: Required for reliable integration or deployment.
- P2: Important improvement or maintenance requirement.
- P3: Non-blocking technical maintenance.

## 3. ML Integration Issues

| ID | Issue | Priority | Proposed Owner | Status |
| --- | --- | --- | --- | --- |
| W4-ML-01 | Approved trained checkpoint | P0 | Harsh | Blocked |
| W4-ML-02 | Checkpoint provenance and compatibility | P0 | Harsh / Backend | Pending |
| W4-ML-03 | Final spectral input contract | P0 | Harsh / Khushi | Pending |
| W4-ML-04 | Confirmed class mapping | P0 | Harsh / Khushi | Pending |
| W4-ML-05 | Model loader integration | P1 | Backend / Harsh | Pending |
| W4-ML-06 | Context-aware bounded executor | P1 | Backend / Harsh | Pending |
| W4-ML-07 | Confidence and uncertainty semantics | P1 | Harsh | Pending |
| W4-ML-08 | Real inference performance evaluation | P1 | Harsh / Backend | Blocked |
| W4-ML-09 | Safe checkpoint loading policy | P1 | Harsh / Backend | Pending |

## 4. Data Integration Issues

| ID | Issue | Priority | Proposed Owner | Status |
| --- | --- | --- | --- | --- |
| W4-DATA-01 | Verified source dataset | P0 | Khushi | Blocked |
| W4-DATA-02 | Ground truth verification | P0 | Khushi | Blocked |
| W4-DATA-03 | Persisted preprocessing artifacts | P0 | Khushi | Pending |
| W4-DATA-04 | Exact wavelength ordering | P0 | Khushi / Harsh | Pending |
| W4-DATA-05 | Real bounded patch provider | P0 | Khushi / Backend | Pending |
| W4-DATA-06 | Final scene and tile identifiers | P1 | Khushi | Pending |
| W4-DATA-07 | Geographic coordinate provenance | P1 | Khushi / Backend | Pending |
| W4-DATA-08 | CRS transformation verification | P1 | Khushi / Backend | Pending |
| W4-DATA-09 | Raster retrieval resource limits | P1 | Khushi / Backend | Pending |
| W4-DATA-10 | Invalid patch handling | P1 | Khushi / Harsh | Pending |
| W4-DATA-11 | PCA and normalizer compatibility | P1 | Khushi / Harsh | Pending |

## 5. Frontend Integration Issues

| ID | Issue | Priority | Proposed Owner | Status |
| --- | --- | --- | --- | --- |
| W4-FE-01 | Prediction route alignment | P1 | Ritvik / Backend | Pending |
| W4-FE-02 | System status route alignment | P1 | Ritvik / Backend | Pending |
| W4-FE-03 | Readiness response mapping | P1 | Ritvik / Backend | Pending |
| W4-FE-04 | Explicit mock response identification | P1 | Ritvik | Pending |
| W4-FE-05 | Spatial feature compatibility | P1 | Ritvik / Backend | Pending |
| W4-FE-06 | Error envelope compatibility | P1 | Ritvik / Backend | Pending |
| W4-FE-07 | Synchronous versus asynchronous contract | P1 | Team | Pending |
| W4-FE-08 | Browser CORS verification | P1 | Ritvik / Backend | Pending |
| W4-FE-09 | Request ID header exposure | P1 | Backend | Pending |
| W4-FE-10 | Live browser integration testing | P1 | Ritvik / Backend | Pending |
| W4-FE-11 | Score and uncertainty presentation | P1 | Ritvik / Harsh | Pending |

## 6. Backend Hardening Issues

| ID | Issue | Priority | Proposed Owner | Status |
| --- | --- | --- | --- | --- |
| W4-BE-01 | Request body size protection | P1 | Backend | Pending |
| W4-BE-02 | Response size protection | P1 | Backend | Pending |
| W4-BE-03 | Duplicate tile identifier policy | P1 | Backend / Khushi | Pending |
| W4-BE-04 | Production execution limits | P1 | Backend / Harsh | Pending |
| W4-BE-05 | Production error sanitization | P1 | Backend | Pending |
| W4-BE-06 | Authentication and access policy | P1 | Backend / Team | Pending |
| W4-BE-07 | Rate limiting and abuse protection | P1 | Backend | Pending |
| W4-BE-08 | OpenAPI error response alignment | P2 | Backend | Pending |
| W4-BE-09 | Complete uncertainty suppression | P2 | Backend | Pending |
| W4-BE-10 | Defensive status adapter validation | P2 | Backend | Pending |
| W4-BE-11 | Documentation route logging | P2 | Backend | Pending |
| W4-BE-12 | Deadline coverage for formatting | P2 | Backend | Pending |
| W4-BE-13 | TestClient deprecation warning | P3 | Backend | Pending |

## 7. Deployment and Verification Issues

| ID | Issue | Priority | Proposed Owner | Status |
| --- | --- | --- | --- | --- |
| W4-DEP-01 | Deployment environment selection | P1 | Team | Pending |
| W4-DEP-02 | Production configuration management | P1 | Backend | Pending |
| W4-DEP-03 | Secret management | P1 | Backend | Pending |
| W4-DEP-04 | Dependency vulnerability review | P1 | Backend | Pending |
| W4-DEP-05 | Production concurrency verification | P1 | Backend | Pending |
| W4-DEP-06 | Process and GPU memory profiling | P1 | Backend / Harsh | Pending |
| W4-DEP-07 | Live end-to-end integration | P1 | Team | Pending |
| W4-DEP-08 | Deployment and recovery documentation | P1 | Backend | Pending |

## 8. Recommended Execution Order

Subject to the official Week 4 plan:

Phase 1:
- Confirm team integration contracts.
- Resolve critical artifact dependencies.
- Align frontend and backend API contracts.

Phase 2:
- Integrate the approved model loader.
- Integrate the real bounded data provider.
- Validate real inference and spatial output.

Phase 3:
- Complete resource protection.
- Complete production configuration and error handling.
- Perform browser-based integration verification.

Phase 4:
- Verify deployment compatibility.
- Perform production-representative benchmarks.
- Complete final project handoff.

## 9. Integration Acceptance Requirements

Real inference must not be enabled until:

- The trained checkpoint is approved.
- The input spectral contract is confirmed.
- Required preprocessing artifacts are available.
- The bounded provider is implemented and verified.
- Model and data compatibility is established.
- Actual model execution succeeds.
- Prediction output and spatial metadata are validated.
- Failure behavior is verified.

Production readiness additionally requires security,
resource protection, deployment and operational
verification.

## 10. Starting Baseline

Week 4 starts from the following verified backend baseline:

- 357 passing automated tests.
- Zero failed tests.
- One existing deprecation warning.
- Operational mock execution.
- Fixture-verified bounded model execution.
- Fixture-verified spatial response formatting.
- Successful isolated environment regression.
- Successful OpenAPI smoke verification.

## 11. Conclusion

Week 3 backend implementation is locally verified.

Week 4 must resolve external integration dependencies
and complete the remaining deployment requirements.

No unverified artifact, real inference capability or
production readiness claim should be introduced.

## 12. Week 4 Day 2 Issue Status Update

### 12.1 Locally Verified Compatibility Improvements

| Issue | Current status |
| --- | --- |
| W4-FE-01 | Prediction route implemented and verified |
| W4-FE-02 | System status route implemented and verified |
| W4-FE-03 | Readiness mapping verified in mock mode |
| W4-FE-04 | Backend mock flags and dashboard demo indicator verified |
| W4-FE-06 | Frontend error compatibility verified |
| W4-FE-07 | Synchronous-only behavior implemented; team approval pending |
| W4-FE-08 | Local browser CORS verified |
| W4-FE-09 | Request ID exposure verified |
| W4-FE-10 | API connectivity verified; full UI acceptance pending |
| W4-BE-02 | Registry payload limits implemented; general response protection pending |
| W4-BE-08 | Compatibility route schemas tested; broader audit pending |

### 12.2 Newly Identified Issues

| ID | Issue | Priority | Proposed owner | Status |
| --- | --- | --- | --- | --- |
| W4-FE-12 | MapLibre worker loading failure | P1 | Frontend | Open |
| W4-FE-13 | Demo banner provenance mismatch | P2 | Frontend | Open |
| W4-FE-14 | Five connected-mode test failures | P1 | Frontend | Open |
| W4-FE-15 | Legacy multipart /predict compatibility | P2 | Frontend / Backend | Open |
| W4-BE-14 | Duplicate job ID API handling | P1 | Backend | Open |
| W4-BE-15 | Persistent or shared job storage | P2 | Backend / Team | Deferred |
| W4-BE-16 | Public job ownership and authorization | P1 | Backend / Team | Open |
| W4-BE-17 | Explicit job retention failure reporting | P2 | Backend / Frontend | Open |

Priorities and ownership assignments are proposed,
not final team decisions.

### 12.3 Frontend Observations

Browser console reported:

Error: Worker failed to load. Check that the worker URL is correct.

The error originates from the frontend map rendering
stack. Its precise root cause remains unconfirmed.

Backend analysis and readiness requests returned HTTP 200
despite the map worker errors.

The dashboard displays a sample geometry banner even
when the backend returns _isSampleFixture=false and
an empty features array.

The dashboard must distinguish backend simulated
responses from local sample geometry fixtures.

Frontend test results:

- Default mock mode: 121/121 passed.
- Connected mode: 116/121 passed.
- Five failures involve mock-specific expectations.

These results do not establish complete connected-mode
frontend acceptance.

### 12.4 Registry Limitations

The registry is process-local and bounded.

Retention defaults are 100 jobs, 1800 seconds,
2 MiB per serialized job and 32 MiB total serialized
payload.

Oversized results may succeed without being retained.

Duplicate job IDs are rejected by the registry, but
the analysis endpoint currently ignores the retention
result. A repeated ID could therefore expose an earlier
retained response through the retrieval endpoint.

Restart, expiration and eviction remove retained results.

Public job retrieval has no authentication or ownership
checks. It must not be treated as production-ready.

### 12.5 External Integration Blockers

Existing ML and data engineering blockers remain open.

Actual trained model execution, real spatial output,
production security and deployment remain unverified.

The existing TestClient deprecation warning remains
a non-blocking maintenance issue.

## 13. Week 4 Day 3 Issue Status Update

| Issue | Current status |
| --- | --- |
| W4-BE-01 | Request size protection verified locally |
| W4-BE-02 | Response size limit implemented; memory profiling pending |
| W4-BE-14 | Duplicate retained job ID handling verified |
| W4-BE-04 | Local capacity verified; production limits pending |
| W4-BE-13 | Existing deprecation warning remains |
| W4-BE-15 | Persistent storage deferred |
| W4-BE-16 | Job authentication and ownership pending |
| W4-BE-17 | Explicit retention failure reporting pending |
| W4-DEP-05 | Production concurrency verification pending |
| W4-DEP-06 | Process and GPU memory profiling pending |

Existing frontend, ML and data integration blockers remain open.

- Actual trained model inference remains unverified.
- Public asynchronous execution is unsupported.
- Job storage and admission control remain process-local.
- Authentication and job ownership remain unimplemented.
- Response size checks occur after serialization.
- Resource limits do not guarantee peak process memory.
- Cooperative deadlines do not forcibly interrupt blocking operations.
- Production concurrency, rate limiting and deployment remain pending.

## 14. Week 4 Day 4 Issue Status Update

| Issue | Current status |
| --- | --- |
| W4-BE-05 | Error sanitization verified locally |
| W4-BE-10 | Defensive readiness checks implemented |
| W4-BE-11 | Documentation route logging verified |
| W4-BE-13 | Existing deprecation warning remains |
| W4-DEP-02 | Environment profile validation implemented |
| W4-DEP-03 | Local environment secret file protection verified; production secret management pending |
| W4-DEP-04 | 30 installed packages audited; zero known vulnerabilities detected at verification time |
| W4-BE-06 | Authentication and authorization remain pending |
| W4-BE-07 | Rate limiting and abuse protection remain pending |

External model, data and frontend integration blockers retain
their previous status.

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

## 15. Week 4 Day 5 Integration Status

Team references reviewed:

- ML branch origin/Harsh: 03bdc53.
- Data branch origin/khushi: 4f7ebf8.
- Frontend branch origin/Ritik: 1be8e2b.

No tracked artifact candidates were found in the reviewed branches.
ML and data final handoffs confirmed the absence of approved
real training artifacts.

Local mock and synthetic integration verification passed.
Production end-to-end integration remains blocked.

- TerraSpectra3DCNN remains the provisional selected model.
- No approved real-data trained checkpoint is available.
- Authenticated Dryad dataset access remains pending.
- Dataset provenance and license confirmation remain pending.
- Verified normalization and preprocessing artifacts remain unavailable.
- Wavelength order, class semantics and ground truth remain unconfirmed.
- The data patch size and model input contract require final alignment.
- Real-scene NoData and geospatial alignment remain unverified.
- Actual trained model inference remains disabled.

- Benchmark uses the local synchronous mock backend.
- Spatial model-shaped responses were generated only in isolated tests.
- No real-data scientific accuracy or inference claims are made.
- No GPU memory measurements are available from this benchmark.
- Short-duration working-set changes do not establish leak-free execution.
- Production deployment, authentication and capacity remain unverified.

## Week 4 Day 6 - Current Deployment Issues

| Issue | Status |
| --- | --- |
| Local mock deployment | Verified |
| Fresh environment startup | Verified |
| Dependency installation | Verified after system time correction |
| Docker deployment | Not selected; Docker unavailable |
| Cloud deployment | Not verified |
| Final deployment architecture approval | Pending team review |
| Actual trained model integration | Blocked |
| Approved dataset and preprocessing artifacts | Pending |
| Persistent and asynchronous job execution | Not implemented |
| Existing frontend visual issues | Pending frontend review |

The Day 6 local demonstration is not equivalent to production
deployment readiness.

See the [deployment guide](week4_day6_deployment_guide.md)
for reproducible startup and troubleshooting instructions.

## Week 4 Day 7 - Final Consolidated Open Issues

| Issue | Owner | Status |
| --- | --- | --- |
| Approved trained checkpoint | ML | Blocked |
| Approved hyperspectral dataset | Data | Blocked |
| Confirmed preprocessing artifacts | ML/Data | Pending |
| Patch dimension mismatch | ML/Data | Pending |
| Scientific prediction validation | ML/Backend | Blocked |
| MapLibre worker load failure | Frontend | Open |
| Incorrect sample geometry banner | Frontend | Open |
| Connected-mode automated tests | Frontend | Review pending |
| Persistent job storage | Backend/Team | Not implemented |
| Public asynchronous execution | Backend/Team | Not implemented |
| Docker deployment | Team | Not selected |
| Production deployment | Team | Not verified |
| Host clock consistency | Development environment | Verify before demo |
| Final architecture approval | Team | Pending |
| Final cross-team acknowledgement | Team | Pending |

The final backend implementation and local mock API
acceptance are complete within the stated scope.

Unresolved issues must not be presented as completed
scientific or production capabilities.

Refer to the [final handoff](week4_final_handoff.md).
