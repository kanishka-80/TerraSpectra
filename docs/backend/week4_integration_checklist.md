
# TerraSpectra Backend - Week 4 Integration Checklist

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

- [ ] Review internal job lifecycle.
- [ ] Finalize public job response schema.
- [ ] Define bounded job registry architecture.
- [ ] Define registry capacity and retention.
- [ ] Define result size and access policy.
- [ ] Implement public job retrieval.
- [ ] Handle malformed job identifiers.
- [ ] Handle unknown and expired jobs.
- [ ] Verify completed and failed job states.
- [ ] Implement request body size protection.
- [ ] Review response size protection.
- [ ] Review duplicate workload policy.
- [ ] Verify concurrency behavior.
- [ ] Verify cooperative timeout behavior.
- [ ] Verify resource cleanup.
- [ ] Add job and resource limit tests.
- [ ] Run complete regression suite.

## 11. Backend Day 4 Checklist

Security, Configuration and Observability

- [ ] Review deployment-specific configuration.
- [ ] Verify environment variable validation.
- [ ] Verify secret protection.
- [ ] Review production debug settings.
- [ ] Review checkpoint reference handling.
- [ ] Review data source reference handling.
- [ ] Verify sanitized controlled errors.
- [ ] Verify sanitized unexpected errors.
- [ ] Review structured logging.
- [ ] Review documentation route logging.
- [ ] Verify request and job correlation.
- [ ] Review defensive readiness checks.
- [ ] Review production CORS policy.
- [ ] Review dependency security requirements.
- [ ] Add security regression tests.

## 12. Backend Day 5 Checklist

End-to-End Integration and Failure Testing

- [ ] Confirm approved model availability.
- [ ] Confirm approved preprocessing artifacts.
- [ ] Confirm real data provider availability.
- [ ] Verify complete prediction workflow.
- [ ] Verify geospatial metadata preservation.
- [ ] Verify model output consistency.
- [ ] Verify unavailable model behavior.
- [ ] Verify invalid input handling.
- [ ] Verify provider failure handling.
- [ ] Verify model failure handling.
- [ ] Verify timeout and capacity failures.
- [ ] Verify recovery after failed requests.
- [ ] Measure API response latency.
- [ ] Measure resource consumption.
- [ ] Prepare integration testing report.
- [ ] Prepare performance report.

If approved artifacts remain unavailable, actual
model integration must be recorded as blocked.

Fixture-based testing must not be represented
as actual trained model execution.

## 13. Backend Day 6 Checklist

Deployment and Demonstration Preparation

- [ ] Confirm deployment architecture.
- [ ] Review dependency requirements.
- [ ] Prepare environment variable template.
- [ ] Prepare approved startup configuration.
- [ ] Prepare Docker configuration if selected.
- [ ] Verify clean environment startup.
- [ ] Verify service health.
- [ ] Verify inference readiness.
- [ ] Verify safe demonstration configuration.
- [ ] Prepare startup documentation.
- [ ] Prepare troubleshooting guide.
- [ ] Verify reproducible demonstration workflow.

## 14. Backend Day 7 Checklist

Final Verification and Handoff

- [ ] Verify repository synchronization.
- [ ] Execute complete regression suite.
- [ ] Verify documented API endpoints.
- [ ] Verify frontend integration.
- [ ] Review ML and data integration status.
- [ ] Verify demonstration environment.
- [ ] Consolidate unresolved limitations.
- [ ] Finalize API documentation.
- [ ] Prepare final backend completion report.
- [ ] Prepare final integration report.
- [ ] Complete project handoff.
- [ ] Complete final Git workflow.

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
