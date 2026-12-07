
# TerraSpectra Backend - Week 4 Integration Checklist

> Sections 1-18 preserve the Day 1 planning baseline.
> Sections 19-22 record Day 2 through Day 5 verification status.
> Historical unchecked items must be interpreted using
> the latest verification section.


## 1. Document Information

- Project: TerraSpectra
- Team: Strangers
- Backend Engineer: Kanishka Gupta
- Milestone: Week 4 Day 1
- Review Date: 18 December 2026
- Backend Baseline: 4e84069
- Main Baseline: 71b3e50

## 2. Status Definitions

- Verified: Confirmed through inspected implementation
  or executed verification.
- Implemented: Existing functionality is available.
- Pending: Additional implementation or confirmation
  is required.
- Blocked: An external dependency prevents completion.
- Deferred: Outside the currently proposed scope.

## 3. Repository Verification

- [x] Confirm current development branch.
- [x] Confirm local and remote backend synchronization.
- [x] Confirm Week 3 pull request merge.
- [x] Review main branch revision.
- [x] Verify working directory status.
- [x] Review latest ML branch revision.
- [x] Review latest data engineering branch revision.
- [x] Review latest frontend branch revision.
- [x] Check team branch changes since previous review.

### Verified Revisions

| Branch | Commit |
| --- | --- |
| Kanishka | 4e84069 |
| main | 71b3e50 |
| Harsh | 03bdc53 |
| khushi | 4f7ebf8 |
| Ritik | 1be8e2b |

## 4. Backend Regression Checklist

- [x] Python version verified.
- [x] Dependency consistency verified.
- [x] Python compilation passed.
- [x] Complete backend regression suite passed.
- [x] Existing acceptance tests passed.
- [x] OpenAPI endpoint verified.
- [x] Health endpoint verified.
- [x] System status endpoint verified.
- [x] Mock prediction endpoint verified.
- [x] Invalid request handling verified.
- [x] Application startup and shutdown verified.

### Regression Results

- Python: 3.12.10
- Passing tests: 357
- Failed tests: 0
- Warnings: 1
- Execution time: 4.47 seconds
- Exit code: 0

## 5. Current API Audit

| Endpoint | Observed Result | Status |
| --- | --- | --- |
| GET /health | HTTP 200 | Verified |
| GET /api/v1/status | HTTP 200 | Verified |
| POST /api/v1/predictions | HTTP 200 in mock mode | Verified |
| Invalid prediction request | HTTP 422 | Verified |
| GET /api/v1/system/status | HTTP 404 | Pending |
| POST /api/v1/analyze | HTTP 404 | Pending |
| GET /api/v1/jobs/{job_id} | HTTP 404 | Pending |
| CORS preflight | HTTP 405 | Pending |

Missing compatibility routes and CORS configuration
are known integration gaps rather than regression
failures.

## 6. Machine Learning Integration Checklist

Proposed owner: Harsh, with backend coordination.

- [x] Review selected model architecture.
- [x] Review provisional model configuration.
- [x] Review input tensor layout.
- [x] Review patch dimensions.
- [x] Review configured inference batch size.
- [x] Review provisional class mapping.
- [x] Inspect tracked checkpoint availability.
- [ ] Obtain approved trained checkpoint.
- [ ] Verify checkpoint provenance.
- [ ] Confirm exact spectral depth.
- [ ] Confirm wavelength ordering and selected bands.
- [ ] Confirm model-compatible preprocessing.
- [ ] Confirm PCA compatibility.
- [ ] Confirm class mapping using ground truth.
- [ ] Integrate approved model loader.
- [ ] Integrate bounded context-aware executor.
- [ ] Verify actual model execution.
- [ ] Verify real model performance.

### Current ML Blockers

| Requirement | Status |
| --- | --- |
| Approved trained checkpoint | Blocked |
| Final architecture confirmation | Pending |
| Exact spectral band configuration | Blocked |
| Verified class semantics | Blocked |
| Real bounded model executor | Pending |
| Actual inference verification | Blocked |

The retained 3D CNN baseline remains provisional.

The inspected configuration reports an untrained
model awaiting a confirmed dataset.

## 7. Data Engineering Integration Checklist

Proposed owner: Khushi, with backend coordination.

- [x] Review dataset source configuration.
- [x] Review patch size and stride.
- [x] Review normalization policy.
- [x] Review PCA configuration.
- [x] Review NoData handling.
- [x] Review spectral metadata requirements.
- [x] Inspect tracked preprocessing artifacts.
- [ ] Confirm approved dataset location.
- [ ] Verify source annotations.
- [ ] Verify ground truth mapping.
- [ ] Confirm selected spectral bands.
- [ ] Obtain training-fitted normalizer.
- [ ] Resolve PCA compatibility.
- [ ] Confirm scene and tile identifiers.
- [ ] Confirm patch identifier uniqueness.
- [ ] Verify invalid pixel handling.
- [ ] Verify finite model input arrays.
- [ ] Implement bounded request-driven patch provider.
- [ ] Verify source CRS and affine transforms.
- [ ] Verify geographic patch-center coordinates.
- [ ] Verify actual spatial split manifest.

### Current Data Blockers

| Requirement | Status |
| --- | --- |
| Verified local dataset | Blocked |
| Ground truth path | Blocked |
| Exact wavelength metadata | Blocked |
| Approved normalizer artifact | Pending |
| PCA and model compatibility | Pending |
| Real bounded patch provider | Pending |
| Geographic coordinate verification | Pending |

## 8. Frontend Integration Checklist

Proposed owner: Ritvik and Kanishka.

- [x] Review frontend API contract version 2.1.0.
- [x] Review frontend model output contract.
- [x] Identify prediction route mismatch.
- [x] Identify readiness route mismatch.
- [x] Identify missing public job endpoint.
- [x] Identify error envelope mismatch.
- [x] Identify mock flag mismatch.
- [x] Identify score type mismatch.
- [x] Identify geometry differences.
- [x] Identify CORS requirements.
- [ ] Confirm synchronous-first execution.
- [ ] Confirm asynchronous request handling.
- [ ] Implement frontend-compatible analysis endpoint.
- [ ] Implement frontend-compatible status endpoint.
- [ ] Implement public job retrieval endpoint.
- [ ] Align frontend mock identification.
- [ ] Align readiness response fields.
- [ ] Align score and uncertainty semantics.
- [ ] Verify Point and null geometry support.
- [ ] Confirm approved frontend origin.
- [ ] Configure CORS.
- [ ] Expose X-Request-ID to browser clients.
- [ ] Execute frontend API contract tests.
- [ ] Verify live browser integration.
- [ ] Obtain final frontend sign-off.

## 9. Backend Day 2 Checklist

Frontend API Integration

- [ ] Introduce agreed compatibility endpoints.
- [ ] Preserve existing API routes.
- [ ] Reuse the existing inference service.
- [ ] Add frontend-compatible request validation.
- [ ] Reject unsupported asynchronous execution.
- [ ] Align frontend status fields.
- [ ] Align mock response indicators.
- [ ] Align error response identifiers.
- [ ] Review uncertainty suppression.
- [ ] Configure explicit CORS origins.
- [ ] Expose request correlation headers.
- [ ] Align OpenAPI error documentation.
- [ ] Add permanent API contract tests.
- [ ] Run complete regression suite.
- [ ] Update API documentation.

## 10. Backend Day 3 Checklist

Job Processing and Resource Management

- [x] Review internal job lifecycle.
- [x] Finalize public job response schema.
- [x] Define bounded job registry architecture.
- [x] Define registry capacity and retention.
- [x] Define result size and access policy.
- [x] Implement public job retrieval.
- [x] Handle malformed job identifiers.
- [x] Handle unknown and expired jobs.
- [x] Verify completed and failed job states.
- [x] Implement request body size protection.
- [x] Review response size protection.
- [x] Review duplicate workload policy.
- [x] Verify concurrency behavior.
- [x] Verify cooperative timeout behavior.
- [x] Verify resource cleanup.
- [x] Add job and resource limit tests.
- [x] Run complete regression suite.

## 11. Backend Day 4 Checklist

Security, Configuration and Observability

- [x] Review deployment-specific configuration.
- [x] Verify environment variable validation.
- [x] Verify secret protection.
- [x] Review production debug settings.
- [x] Review checkpoint reference handling.
- [x] Review data source reference handling.
- [x] Verify sanitized controlled errors.
- [x] Verify sanitized unexpected errors.
- [x] Review structured logging.
- [x] Review documentation route logging.
- [x] Verify request and job correlation.
- [x] Review defensive readiness checks.
- [x] Review production CORS policy.
- [x] Review dependency security requirements.
- [x] Add security regression tests.

## 12. Backend Day 5 Checklist

End-to-End Integration and Failure Testing

- [ ] Confirm approved model availability. (Blocked)
- [ ] Confirm approved preprocessing artifacts. (Blocked)
- [ ] Confirm real data provider availability. (Blocked)
- [x] Verify complete prediction workflow. (Mock or synthetic fixture verification)
- [x] Verify geospatial metadata preservation. (Mock or synthetic fixture verification)
- [x] Verify model output consistency. (Mock or synthetic fixture verification)
- [x] Verify unavailable model behavior.
- [x] Verify invalid input handling.
- [x] Verify provider failure handling. (Mock or synthetic fixture verification)
- [x] Verify model failure handling. (Mock or synthetic fixture verification)
- [x] Verify timeout and capacity failures. (Mock or synthetic fixture verification)
- [x] Verify recovery after failed requests.
- [x] Measure API response latency.
- [x] Measure resource consumption.
- [x] Prepare integration testing report.
- [x] Prepare performance report.

If approved artifacts remain unavailable, actual
model integration must be recorded as blocked.

Fixture-based testing must not be represented
as actual trained model execution.

## 13. Backend Day 6 Checklist

Deployment and Demonstration Preparation

- [x] Confirm selected local deployment architecture.
- [x] Review dependency requirements.
- [x] Prepare environment variable template.
- [x] Prepare local demonstration startup configuration.
- [x] Determine Docker scope: not selected or verified.
- [x] Verify clean environment startup.
- [x] Verify service health.
- [x] Verify inference readiness.
- [x] Verify safe demonstration configuration.
- [x] Prepare startup documentation.
- [x] Prepare troubleshooting guide.
- [x] Verify reproducible demonstration workflow.

Verification evidence:

- 29 pinned dependencies installed in a fresh environment.
- 31/31 live demo checks passed.
- 517 passed, 1 warning in the full regression suite.
- Temporary demonstration environment removed.

Actual trained model and production deployment readiness
remain unverified.

## 14. Backend Day 7 Checklist

Final Verification and Handoff

- [x] Verify repository synchronization.
- [x] Execute complete backend regression suite.
- [x] Verify documented API endpoint contract.
- [x] Verify frontend API integration in mock mode.
- [x] Review ML and data integration status.
- [x] Verify demonstration environment.
- [x] Consolidate unresolved limitations.
- [x] Finalize API documentation.
- [x] Prepare final backend completion report.
- [x] Prepare final integration report.
- [x] Prepare project handoff deliverables.
- [x] Prepare final Git publication workflow.

Final backend evidence:

- 517 passed, 1 warning.
- 31/31 live backend checks passed.
- 121/121 frontend mock tests passed.
- Frontend lint and build passed.
- Browser-generated synchronous job retrieval verified.

External acceptance requirements:

- [ ] Final PR review and merge confirmation.
- [ ] Cross-team handoff acknowledgement.
- [ ] Actual trained model and data integration.
- [ ] Frontend map rendering acceptance.
- [ ] Production deployment verification.

## 15. Cross-Team Decisions Requiring Confirmation

| Decision | Proposed Owner | Status |
| --- | --- | --- |
| Synchronous-first execution | Team | Pending |
| Process-local bounded job registry | Backend / Team | Pending |
| Frontend-compatible route aliases | Backend / Frontend | Pending |
| Error identifier compatibility | Backend / Frontend | Pending |
| Mock readiness behavior | Backend / Frontend | Pending |
| Softmax score naming | ML / Frontend / Backend | Pending |
| Uncertainty presentation | ML / Frontend | Pending |
| Point geometry support | Frontend / Data | Pending |
| Final spectral depth | ML / Data | Pending |
| PCA compatibility | ML / Data | Pending |
| Approved frontend origin | Frontend / Backend | Pending |
| Deployment architecture | Team | Pending |

These are proposed decisions and ownership assignments.

They do not establish final team approval.

## 16. Integration Guardrails

- Preserve existing verified backend behavior.
- Never report unavailable model execution as ready.
- Never silently substitute mock execution for real mode.
- Never invent geographic coordinates.
- Never fabricate model artifacts or dataset metadata.
- Never present spectral stress as confirmed disease.
- Never expose internal secrets or resource paths.
- Never introduce unbounded execution or job storage.
- Never claim production readiness without verification.
- Never modify another team member's branch without
  coordination.

## 17. Day 1 Completion Summary

Completed review activities:

- Repository verification.
- Cross-team branch review.
- Backend regression testing.
- Existing API audit.
- Machine learning contract review.
- Data engineering contract review.
- Frontend contract review.
- Backend contract documentation.
- Integration checklist preparation.

The final Day 1 Git workflow remains subject to
successful staged verification, commit and push.

Cross-team contract approval remains pending.

## 18. Conclusion

The Week 4 integration baseline is established.

The backend is operational in mock mode with
357 passing automated tests.

Frontend compatibility and backend hardening can
proceed independently of unavailable trained model
artifacts.

Actual model integration remains blocked until the
required ML and data engineering dependencies are
available and verified.

## 19. Week 4 Day 2 Verification Checklist

### 19.1 Backend Implementation

- [x] Implement frontend-compatible analysis endpoint.
- [x] Implement frontend-compatible readiness endpoint.
- [x] Preserve legacy API routes.
- [x] Reuse existing inference infrastructure.
- [x] Validate frontend request schema.
- [x] Reject unsupported asynchronous execution.
- [x] Preserve explicit mock provenance.
- [x] Align frontend error identifiers.
- [x] Configure explicit CORS origins.
- [x] Expose X-Request-ID.
- [x] Register compatibility endpoints in OpenAPI.

### 19.2 Job Registry

- [x] Review internal job lifecycle.
- [x] Define public completed job schema.
- [x] Implement bounded process-local registry.
- [x] Define retention and serialized payload limits.
- [x] Implement FIFO eviction.
- [x] Implement concurrency protection.
- [x] Register successful synchronous analysis results.
- [x] Implement public job retrieval.
- [x] Verify unknown and expired job handling.
- [x] Verify oversized result retention behavior.
- [x] Verify result mutation isolation.
- [x] Verify application shutdown cleanup.
- [ ] Harden duplicate job ID behavior at API level.
- [ ] Define production authentication and access policy.
- [ ] Implement durable job storage if required.

### 19.3 Automated Verification

- [x] Python compilation passed.
- [x] Frontend integration tests added: 46.
- [x] Job Registry tests added: 29.
- [x] Job API integration tests added: 24.
- [x] Complete backend regression passed: 456 tests.
- [x] Legacy API compatibility verified.
- [x] Structured frontend errors verified.
- [x] Registry concurrency and isolation verified.

### 19.4 Live Verification

- [x] Health endpoint returned HTTP 200.
- [x] System readiness endpoint returned HTTP 200.
- [x] Analysis endpoint returned HTTP 200.
- [x] Completed job retrieval returned HTTP 200.
- [x] Original analysis response preserved.
- [x] Unknown job returned structured HTTP 404.
- [x] Invalid bounding box returned HTTP 422.
- [x] Unsupported async execution returned HTTP 422.
- [x] Allowed CORS preflight returned HTTP 200.
- [x] Unauthorized CORS preflight returned HTTP 400.
- [x] Legacy unknown route error remained compatible.
- [x] Browser readiness request verified.
- [x] Browser analysis request verified.
- [x] Frontend-generated job retrieved from backend.
- [x] Dashboard mock indicators inspected.
- [x] Browser console inspected.

Live backend checks: 38/38 passed.

### 19.5 Frontend Verification

- [x] Isolated frontend worktree used.
- [x] Frontend lint passed.
- [x] Frontend production build passed.
- [x] Default mock-mode tests passed: 121/121.
- [x] Connected-mode test results recorded: 116/121.
- [ ] Resolve five connected-mode mock expectation failures.
- [ ] Investigate MapLibre worker loading errors.
- [ ] Correct demo banner provenance mismatch.
- [ ] Verify complete basemap rendering.
- [ ] Verify real Point and null geometry rendering.
- [ ] Obtain final frontend sign-off.

No frontend source files were modified during this
backend integration milestone.

### 19.6 Remaining Backend and Team Requirements

- [ ] Verify actual trained model inference.
- [ ] Confirm approved ML and preprocessing artifacts.
- [ ] Integrate verified request-driven data provider.
- [ ] Confirm score and uncertainty semantics with teams.
- [ ] Complete general HTTP body size protection.
- [ ] Complete production security verification.
- [x] Complete final documentation review.
- [x] Complete final regression and Git verification.
- [ ] Commit and push Day 2 changes.
- [ ] Complete pull request workflow.

Day 2 backend implementation and local mock-mode
integration are verified. Production readiness and
final cross-team acceptance are not established.

## 20. Week 4 Day 3 Verification

- [x] Atomic duplicate retained job ID rejection.
- [x] Explicit registry storage outcomes.
- [x] Public job ID validation: 1-200 characters.
- [x] Configurable request body limits, including chunked requests.
- [x] Configurable serialized response size limits.
- [x] Shared admission control across both prediction endpoints.
- [x] Duplicate active normalized workload rejection.
- [x] Sequential repeated requests remain supported.
- [x] Application startup initializes admission resources.
- [x] Capacity is released after successful and failed execution.
- [x] Internal queued, running, completed and failed states verified.
- [x] Public job retrieval remains completed-only.

| Verification | Result |
| --- | --- |
| Previous baseline | 456 tests |
| New Day 3 tests | 21 |
| Complete regression | 477 passed, 1 warning |
| Targeted tests | 106 passed |
| Live API verification | 38/38 passed |
| Failed tests | 0 |

Acceptance is limited to the synchronous backend prototype.

## 21. Week 4 Day 4 Verification

- [x] Environment-specific configuration profiles.
- [x] Strict production debug protection.
- [x] Production Swagger, ReDoc and OpenAPI routes disabled.
- [x] Explicit HTTPS-only production CORS origins.
- [x] API prefix validation.
- [x] Environment file ignore rules verified.
- [x] Configuration error input hiding.
- [x] Defensive model adapter readiness checks.
- [x] Invalid runtime mode fails closed.
- [x] Invalid initialization state is not exposed.
- [x] Structured prediction context filtering.
- [x] Request and job identifier correlation.
- [x] Documentation route logging.
- [x] Controlled and unexpected error sanitization tests.
- [x] Synthetic checkpoint failure protection tests.
- [x] Client-supplied artifact reference rejection tests.

- [x] Run complete backend regression.
- [x] Verify development and production profiles locally.
- [x] Verify installed dependency inventory and vulnerability audit.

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

Acceptance is limited to the locally verified backend milestone.

## 22. Week 4 Day 5 Verification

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

Local backend verification is complete. Actual trained model acceptance remains blocked.

- TerraSpectra3DCNN remains the provisional selected model.
- No approved real-data trained checkpoint is available.
- Authenticated Dryad dataset access remains pending.
- Dataset provenance and license confirmation remain pending.
- Verified normalization and preprocessing artifacts remain unavailable.
- Wavelength order, class semantics and ground truth remain unconfirmed.
- The data patch size and model input contract require final alignment.
- Real-scene NoData and geospatial alignment remain unverified.
- Actual trained model inference remains disabled.
