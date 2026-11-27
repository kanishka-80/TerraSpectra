# TerraSpectra – Week 2 Backend Open Questions

**Module:** Backend Engineering  
**Owner:** Kanishka  
**Stakeholders:** Harsh (ML Lead), Khushi (ML & Data Engineering), Ritik (Frontend Lead)  
**Week:** 18–24 November 2026  
**Status:** Active – Awaiting Team Confirmation  
**Version:** 0.1.0  
**Updated:** 22 November 2026

---

## 1. Purpose

This document tracks the specific technical questions that must be resolved during Week 2 to prepare the TerraSpectra backend inference service for ML integration.

It complements the existing `open_questions.md` and does not replace the main integration decision register.

No unconfirmed model dimensions, class labels, preprocessing assumptions or output structures will be implemented.

## 2. Questions for Harsh – ML Model Integration

| ID | Question | Why It Matters | Status |
|---|---|---|---|
| H-01 | What is the exact Python function or class used to execute 3D-CNN inference? | Defines the backend service interface | Pending |
| H-02 | What input representation should the backend provide: NumPy array, PyTorch tensor or file path? | Determines data handoff format | Pending |
| H-03 | What are the confirmed input tensor dimensions? | Required for input validation | TBD |
| H-04 | What output does the model return: logits, probabilities, class indices or prediction masks? | Determines response formatting | Pending |
| H-05 | What are the confirmed model class labels and their ordering? | Required for mapping predictions to labels | TBD |
| H-06 | What checkpoint format and loading procedure should be used? | Required for model initialization | Pending |
| H-07 | Can the model run on CPU, or is CUDA/GPU required? | Determines execution configuration | Pending |
| H-08 | How should model loading and inference failures be reported? | Required for controlled API errors | Pending |

## 3. Questions for Khushi – Dataset and Data Integration

| ID | Question | Why It Matters | Status |
|---|---|---|---|
| K-01 | Which prepared dataset and sensor will be used for initial integration? | Identifies the supported input source | Pending |
| K-02 | What metadata fields accompany each prepared sample? | Defines the request context | Pending |
| K-03 | Is preprocessing already completed before the backend receives the sample? | Prevents duplicate preprocessing | Pending |
| K-04 | What are the spectral band count and wavelength ordering? | Required for model compatibility | TBD |
| K-05 | How are NoData, cloud and invalid pixels represented? | Required for safe data handling | Pending |
| K-06 | How are scene IDs, tile IDs and spatial references represented? | Required for geospatial context preservation | Pending |
| K-07 | Who is responsible for scene tiling and prediction stitching? | Defines backend versus ML responsibilities | Pending |

## 4. Questions for Ritik – Frontend Integration

| ID | Question | Why It Matters | Status |
|---|---|---|---|
| R-01 | Can the frontend continue using the existing `/api/v1/predictions` endpoint? | Maintains API compatibility | Pending |
| R-02 | Which prediction summary metrics are required in the dashboard? | Defines response fields | Pending |
| R-03 | Does the frontend require GeoJSON, raster output or an image overlay? | Determines spatial response format | Pending |
| R-04 | Should the existing synchronous HTTP 200 workflow remain for Phase 1, or is asynchronous job processing required? | Determines request lifecycle | Pending |
| R-05 | Which scene/tile identifiers and geospatial metadata should be returned? | Maintains frontend integration compatibility | Pending |

## 5. Backend Implementation Decisions

The following decisions will guide Week 2 implementation.

| ID | Decision | Current Direction | Status |
|---|---|---|---|
| B-01 | Prediction route architecture | Move orchestration into an inference service | Planned |
| B-02 | Mock inference | Keep a separate mock adapter | Planned |
| B-03 | Real model execution | Add a replaceable model adapter after interface confirmation | Pending |
| B-04 | Model readiness | Separate inference readiness from API health | Planned |
| B-05 | Request validation | Preserve existing Pydantic validation | Existing |
| B-06 | Error handling | Use controlled, structured errors | Existing / Improve |
| B-07 | Geospatial context | Preserve confirmed scene, tile and spatial metadata | Pending |
| B-08 | Integration testing | Test route-to-service-to-response flow | Planned |

## 6. Required Information Before Real Model Integration

The following information must be confirmed before implementing the real model adapter:

- [ ] Confirmed Python inference interface.
- [ ] Model input representation.
- [ ] Spectral band count and ordering.
- [ ] Spatial patch dimensions.
- [ ] Preprocessing ownership.
- [ ] Model output structure.
- [ ] Classification labels and class ordering.
- [ ] Confidence and uncertainty definitions.
- [ ] Model checkpoint location and loading method.
- [ ] CPU/GPU requirements.
- [ ] Scene and tile metadata contract.
- [ ] Tiling and stitching responsibilities.

Until these items are confirmed, the backend will use a clearly labelled mock or stub implementation.

## 7. Week 2 Daily Tracking

| Day | Focus | Expected Outcome | Status |
|---|---|---|---|
| Day 1 | Review existing API and align integration contract | Documented API contract and open questions | In Progress |
| Day 2 | Separate API route from inference service | Replaceable service interface | Pending |
| Day 3 | Model adapter and readiness | Model loading and readiness foundation | Pending |
| Day 4 | Validation and response hardening | Reliable request and response handling | Pending |
| Day 5 | Geospatial and tile context | Metadata-preserving request handling | Pending |
| Day 6 | Integration testing and documentation | Tested route-to-service workflow | Pending |
| Day 7 | Review and handoff | Week 2 integration handoff | Pending |

## 8. Team Confirmation Log

| Date | Team Member | Decision / Information Received | Follow-up |
|---|---|---|---|
| TBD | Harsh | Awaiting confirmation | ML interface |
| TBD | Khushi | Awaiting confirmation | Prepared-data contract |
| TBD | Ritik | Awaiting confirmation | Frontend response requirements |

Update this table only after receiving actual team confirmation.

## 9. Completion Criteria

Week 2 integration preparation will be considered complete when:

1. The inference service interface is documented.
2. Mock and real inference execution are clearly separated.
3. API health and model readiness are independently represented.
4. Agreed ML input/output requirements are documented.
5. Geospatial request context is preserved according to the agreed contract.
6. Validation and error handling are covered by tests.
7. Route-to-service integration tests pass.
8. API examples and handoff documentation are updated.

**Current Overall Status:** Existing FastAPI backend and mock prediction workflow are available. Real ML integration remains dependent on confirmation from the ML and data teams.


---

## Day 5 — Geospatial Integration Open Questions

### Frontend Dependencies

Owner: Ritvik

- [ ] Confirm final /api/v1/analyze endpoint contract.
- [ ] Confirm compatibility with strict request validation.
- [ ] Confirm request_context response field.
- [ ] Confirm whether 50 tiles is the default, maximum,
      or both.
- [ ] Confirm GeoJSON point feature representation.

### ML Model Dependencies

Owner: Harsh

- [ ] Confirm final per-patch metadata contract.
- [ ] Clarify whether center_coords uses native raster
      coordinates or WGS84 coordinates.
- [ ] Confirm final wavelength and input depth requirements.
- [ ] Confirm class labels and class mapping.
- [ ] Provide trained checkpoint availability.
- [ ] Confirm safe total patch processing limits.

### Data Pipeline Dependencies

Owner: Khushi

- [ ] Finalize scene, tile and patch ID conventions.
- [ ] Confirm dataset and tile storage reference format.
- [ ] Confirm source CRS preservation.
- [ ] Confirm affine transformation representation.
- [ ] Confirm raster row and column conventions.
- [ ] Provide verified WGS84 patch center coordinates.
- [ ] Confirm tile dimensions and patch generation limits.
- [ ] Provide representative processed dataset metadata.

### Backend Follow-up

Owner: Kanishka

- [x] Implement geospatial metadata schema.
- [x] Implement requested tile count validation.
- [x] Implement request context service.
- [x] Preserve request context in inference responses.
- [x] Reject unsupported inline raster fields.
- [x] Add automated geospatial tests.
- [ ] Enforce HTTP request body size limits.
- [ ] Integrate actual dataset and tile retrieval.
- [ ] Enforce physical tile and total patch limits.
- [ ] Integrate real per-patch metadata.
- [ ] Implement finalized frontend analysis endpoint.
- [ ] Review TestClient dependency deprecation warning.

### Verification Status

110 backend tests passed with zero failures.

Real model readiness and real data integration have not
been established.


---

## Week 2 Day 6: Observability and Reliability Update

### Completed Backend Work

- Configurable structured JSON logging.
- UTC log timestamps.
- Application-specific logger namespace.
- Duplicate logging handler prevention.
- Server-generated request correlation IDs.
- Request context propagation and restoration.
- HTTP request lifecycle logging.
- Inference lifecycle logging.
- Request and job ID correlation.
- Sanitized validation error responses.
- HTTP 500 request ID preservation.
- Controlled inference failure handling.
- Automated concurrent request isolation tests.
- Automated route and service integration tests.

### Verification

- Day 6 baseline: 110 passing tests.
- Logging configuration tests added: 13.
- Integration tests added: 17.
- Current total: 140 passing tests.
- Failed tests: 0.
- Existing dependency warnings: 1.

### Frontend Integration — Ritvik

Pending confirmation:

- Frontend consumption of X-Request-ID.
- Cross-origin response header accessibility.
- Handling of sanitized validation error details.
- Error reporting using request and job identifiers.
- Final prediction endpoint naming.
- Final GeoJSON response mapping.

### ML Integration — Harsh

Pending confirmation:

- Final trained checkpoint availability.
- Verified model readiness.
- Final prediction metadata contract.
- Confirmed class labels.
- Model-output validation requirements.
- Safe handling of predictor metadata in logs.
- Real inference execution and performance testing.

### Data Pipeline Integration — Khushi

Pending confirmation:

- Final scene, tile and patch identifiers.
- Storage reference resolution.
- Source CRS and coordinate transformations.
- Raster retrieval and patch-provider integration.
- Actual tile and patch resource enforcement.

### Backend Follow-up — Kanishka

- Verify CORS response header exposure.
- Generalize route-template identification as needed.
- Review logging stream lifecycle under pytest.
- Review external server log sanitization.
- Confirm production logging and retention requirements.
- Implement HTTP request body-size protection.
- Enforce actual raster and patch processing limits.
- Integrate and validate the real predictor.

### Current Readiness

Backend mock inference and application observability
are verified through the local automated test suite.

Real model inference and production readiness
remain unverified.



---

## Week 2 Day 7 - Final Open Questions and Integration Status

### 1. Milestone Information

- Project: TerraSpectra
- Team: Team Strangers
- Owner: Kanishka - Backend Engineering
- Milestone: Week 2 Day 7
- Verified implementation commit: 1b30f32
- Backend implementation status: Completed within Week 2 scope
- Backend inference mode: Mock only
- Cross-team contract approval: Pending
- Real inference integration: Pending
- Production readiness: Not established

This section records the latest Week 2 implementation
status and supersedes earlier milestone-specific
progress descriptions where they differ.

Historical questions and decisions are preserved
for traceability.

---

### 2. Final Week 2 Backend Progress

| Day | Implementation Objective | Final Status |
|---|---|---|
| Day 1 | API and integration contract review | Completed |
| Day 2 | Inference service separation | Completed |
| Day 3 | Model adapter and readiness foundation | Completed |
| Day 4 | Request and response validation | Completed |
| Day 5 | Geospatial context and requested tile limits | Completed |
| Day 6 | Structured logging and request correlation | Completed |
| Day 7 | Final verification and handoff | Documentation finalization |

Completion refers to the approved backend implementation
scope and does not imply successful real ML integration.

---

### 3. Resolved Backend Questions

| ID | Question | Resolution | Status |
|---|---|---|---|
| RES-01 | Backend framework | FastAPI with Python | Resolved |
| RES-02 | Request validation | Pydantic schemas | Resolved |
| RES-03 | Inference service separation | Replaceable predictor interface | Resolved |
| RES-04 | Mock execution identification | MOCK_ONLY and is_mock=true | Resolved |
| RES-05 | Model readiness foundation | Separate ModelAdapter readiness checks | Resolved |
| RES-06 | Request coordinate system | EPSG:4326 | Implemented |
| RES-07 | Bounding box ordering | min_lon, min_lat, max_lon, max_lat | Implemented |
| RES-08 | Geospatial context preservation | request_context field | Implemented |
| RES-09 | Requested tile count validation | Configurable default and maximum | Implemented |
| RES-10 | Application logging | Structured JSON logs | Implemented |
| RES-11 | Request correlation | Server-generated UUID | Implemented |
| RES-12 | Validation error protection | Sanitized error details | Implemented |
| RES-13 | Controlled inference failures | HTTP 503 | Implemented |
| RES-14 | Unexpected server failures | Generic HTTP 500 | Implemented |
| RES-15 | Backend regression verification | 140 passing tests | Verified |

These resolutions describe the current backend
implementation.

Cross-team acceptance of provisional API and
geospatial conventions remains pending.

---

### 4. Pending Frontend Integration Questions

Owner: Ritvik and Kanishka

| ID | Open Question | Current Finding | Status |
|---|---|---|---|
| FE-Q01 | Final prediction endpoint | /predictions versus /analyze | Pending |
| FE-Q02 | Final system status endpoint | /status versus /system/status | Pending |
| FE-Q03 | Readiness response structure | Nested versus top-level fields | Pending |
| FE-Q04 | Synchronous or asynchronous execution | Backend currently synchronous | Pending |
| FE-Q05 | Job status polling | Not implemented | Pending |
| FE-Q06 | Mock response identification | Backend and frontend fields differ | Pending |
| FE-Q07 | Error response field | code versus error_code | Pending |
| FE-Q08 | Prediction feature mapping | GeoJSON transformation required | Pending |
| FE-Q09 | Browser CORS policy | Not configured | Pending |
| FE-Q10 | Request ID header exposure | Requires CORS configuration | Pending |
| FE-Q11 | Score and confidence presentation | Final semantics require approval | Pending |
| FE-Q12 | Uncertainty visualization | Entropy semantics require agreement | Pending |
| FE-Q13 | Raster and summary artifacts | Generation not implemented | Pending |
| FE-Q14 | Live browser integration | Not verified | Pending |

The frontend and backend teams must agree on a
single versioned API contract before live integration.

The current frontend contract is not fully compatible
with the implemented backend API.

---

### 5. Pending ML Integration Questions

Owner: Harsh and Kanishka

| ID | Open Question | Current Finding | Status |
|---|---|---|---|
| ML-Q01 | Final model architecture | Provisional 3D-CNN baseline | Pending |
| ML-Q02 | Trained checkpoint | Unavailable | Blocked |
| ML-Q03 | Final spatial patch dimensions | Provisional 9x9 | Pending joint approval |
| ML-Q04 | Final spectral depth | Minimum 8, benchmark 64 | Pending |
| ML-Q05 | Exact wavelength ordering | Final dataset mapping unavailable | Pending |
| ML-Q06 | Tensor adaptation | NCHW to NCDHW | Partial |
| ML-Q07 | Normalization requirements | Training-split per-band standardization | Pending joint approval |
| ML-Q08 | PCA compatibility | Not finalized | Pending |
| ML-Q09 | Final class labels | Healthy and stressed are provisional | Pending |
| ML-Q10 | Predictor initialization | ML startup interface available | Integration pending |
| ML-Q11 | Complete request field propagation | Four backend fields not forwarded | Pending |
| ML-Q12 | Prediction output validation | Not integrated into backend | Pending |
| ML-Q13 | Per-patch metadata alignment | Requires validation | Pending |
| ML-Q14 | Confidence and uncertainty semantics | Requires final API mapping | Pending |
| ML-Q15 | ML exception mapping | Not implemented | Pending |
| ML-Q16 | Total patch processing limits | Not finalized | Pending |
| ML-Q17 | Active predictor readiness | Backend remains mock-only | Pending |

The backend must not report trained-model readiness
based only on successful execution of an untrained
model or an is_mock value of false.

---

### 6. Pending Data Engineering Questions

Owner: Khushi and Kanishka

| ID | Open Question | Current Finding | Status |
|---|---|---|---|
| DATA-Q01 | Verified dataset archive | Not downloaded | Blocked |
| DATA-Q02 | Real hyperspectral raster inspection | Not completed | Blocked |
| DATA-Q03 | Final spectral wavelength mapping | Unavailable | Blocked |
| DATA-Q04 | Spatial patch dimensions | Configured 16x16 versus ML 9x9 | Mismatch |
| DATA-Q05 | Patch stride | Configured 8 | Pending approval |
| DATA-Q06 | PCA preprocessing | Enabled with 10 components | Pending agreement |
| DATA-Q07 | Normalization artifact compatibility | Persistence implemented | Partial |
| DATA-Q08 | Dataset storage references | Final format pending | Pending |
| DATA-Q09 | Scene identifier convention | Not finalized | Pending |
| DATA-Q10 | Tile identifier convention | Not finalized | Pending |
| DATA-Q11 | Patch identifier convention | Not finalized | Pending |
| DATA-Q12 | Source CRS and affine metadata | Real raster validation pending | Pending |
| DATA-Q13 | Verified WGS84 center coordinates | Not established | Pending |
| DATA-Q14 | Request-to-patch provider | Not integrated | Pending |
| DATA-Q15 | Actual tile retrieval limits | Not enforced | Pending |
| DATA-Q16 | Total patch count enforcement | Not implemented | Pending |
| DATA-Q17 | Confirmed dataset label semantics | UNCONFIRMED | Blocked |
| DATA-Q18 | NoData handling compatibility | Requires joint verification | Pending |

The reviewed data pipeline contains preprocessing
and metadata-preserving batch preparation foundations.

These foundations have not yet been connected to
the active backend inference service.

---

### 7. Critical ML and Data Compatibility Decisions

The following decisions require joint approval from
Harsh and Khushi.

| Parameter | ML Requirement | Data Configuration | Status |
|---|---|---|---|
| Data type | float32 | float32 | Aligned |
| Initial tensor layout | NCHW | NCHW | Aligned |
| Spatial patch size | 9x9 | 16x16 | Mismatch |
| Spectral depth | Minimum 8, benchmark 64 | Final depth unconfirmed | Pending |
| PCA | Model-specific approval required | 10 components | Pending |
| Normalization | Training-split per-band standardization | Standard normalization, train only | Partial |
| Class semantics | Provisional healthy/stressed | UNCONFIRMED | Blocked |

The backend must not independently resize patches,
change spectral depth or alter preprocessing parameters
to bypass these compatibility differences.

PCA components must not be treated as original
spectral wavelength bands.

Salinity-stress treatment labels must not be
represented as confirmed crop disease labels.

---

### 8. Pending Backend Implementation Questions

Owner: Kanishka

| ID | Requirement | Priority | Status |
|---|---|---|---|
| BE-Q01 | Final API endpoint alignment | High | Pending |
| BE-Q02 | Real predictor integration | High | Pending |
| BE-Q03 | Bounded patch provider integration | High | Pending |
| BE-Q04 | Active predictor readiness validation | High | Pending |
| BE-Q05 | Real model output schema | High | Pending |
| BE-Q06 | Verified GeoJSON feature generation | High | Pending |
| BE-Q07 | Actual tile and patch enforcement | High | Pending |
| BE-Q08 | HTTP request body-size protection | High | Pending |
| BE-Q09 | Browser CORS configuration | High | Pending |
| BE-Q10 | X-Request-ID header exposure | High | Pending |
| BE-Q11 | Unified integration testing | High | Pending |
| BE-Q12 | Asynchronous job lifecycle | Conditional | Pending decision |
| BE-Q13 | ML exception translation | Medium | Pending |
| BE-Q14 | OpenAPI error schema alignment | Medium | Pending |
| BE-Q15 | Logging context value sanitization | Medium | Pending |
| BE-Q16 | External server log verification | Medium | Pending |
| BE-Q17 | Route-template logging improvements | Medium | Pending |
| BE-Q18 | Manual live-server log inspection | Medium | Pending |
| BE-Q19 | Logging handler stream lifecycle | Low | Pending |
| BE-Q20 | Starlette TestClient deprecation | Low | Pending |
| BE-Q21 | Production security and deployment audit | High | Pending |

The priorities above are proposed engineering
recommendations and remain subject to team approval.

---

### 9. Final Backend Verification Results

| Verification | Result |
|---|---|
| Repository baseline | Clean before documentation changes |
| Backend implementation commit | 1b30f32 |
| Python version | 3.12.10 |
| Dependency consistency | No broken requirements found |
| Python compilation | Passed |
| Automated tests collected | 140 |
| Automated tests passed | 140 |
| Automated tests failed | 0 |
| Dependency warnings | 1 |
| Local HTTP verification stages | 6 passed |
| Unique HTTP request IDs | 5 |
| Unique prediction job IDs | 2 |
| Mock inference | Verified |
| Real inference | Not established |
| Live frontend browser integration | Pending |
| Manual live-server log inspection | Pending |

The verification results apply to the reviewed
backend implementation baseline.

Final regression verification after documentation
changes remains part of the Day 7 completion process.

---

### 10. Proposed Integration Acceptance Criteria

Real inference integration should not be marked
complete until the following conditions are satisfied.

- [ ] Final frontend and backend API contract approved.
- [ ] Verified hyperspectral dataset available.
- [ ] Actual raster samples inspected.
- [ ] Exact spectral wavelength mapping confirmed.
- [ ] ML and data patch dimensions aligned.
- [ ] Normalization and PCA compatibility confirmed.
- [ ] Class labels and ordering approved.
- [ ] Trained checkpoint available and verified.
- [ ] Bounded patch provider implemented.
- [ ] Real predictor connected to InferenceService.
- [ ] Model readiness and active predictor verified.
- [ ] Real prediction output validation implemented.
- [ ] Per-patch metadata alignment verified.
- [ ] Geospatial coordinate transformation verified.
- [ ] Actual processing resource limits enforced.
- [ ] Mock and real prediction provenance preserved.
- [ ] Frontend error and status contracts aligned.
- [ ] Browser CORS and request correlation verified.
- [ ] Unified backend, frontend, ML and data tests passed.
- [ ] Real-data end-to-end inference verified.

These acceptance criteria are proposed and must be
reviewed against the approved project roadmap.

---

### 11. Final Week 2 Documentation References

The following documents provide the latest Week 2
implementation and integration assessment:

- [Week 2 Final Handoff](week2_final_handoff.md)
- [Cross-Team Compatibility Matrix](cross_team_compatibility.md)
- [Backend Readiness Audit](backend_readiness_audit.md)
- [Inference Contract](inference_contract.md)
- [Geospatial Contract](geospatial_contract.md)
- [Logging Contract](logging_contract.md)
- [API Examples](api_examples.md)

The cross-team compatibility matrix contains detailed
integration findings and proposed field mappings.

The backend readiness audit contains verification
results and outstanding reliability limitations.

---

### 12. Final Open Questions Statement

The Week 2 backend implementation establishes a
verified foundation for mock inference, request
validation, geospatial context preservation,
structured logging and request correlation.

The current backend does not execute a trained
hyperspectral model.

Real inference remains dependent on verified data,
compatible preprocessing, approved model contracts,
trained checkpoint availability and cross-team
integration.

Unresolved questions must remain open until the
responsible team members provide confirmation
and the corresponding implementation is verified.

No fabricated dataset information, spectral
parameters, model outputs, spatial predictions
or pesticide recommendations should be introduced
to bypass unresolved integration requirements.

Final contract approval, real-data integration
and production readiness remain pending.

---

## Week 3 Day 1 - Integration Review Update

### 1. Update Purpose

This section records the latest Week 3 backend
integration findings while preserving the historical
Week 2 open questions and implementation records.

The Week 2 backend implementation has been merged
into main through Pull Request #9.

The Week 3 review establishes a provisional integration
baseline rather than a finalized cross-team contract.

### 2. Reviewed Branch Baseline

| Component | Branch | Reviewed Commit |
|---|---|---|
| Backend | Kanishka | 3f2da23 |
| ML Engineering | Harsh | 4d5cc6b |
| Data Engineering | khushi | 4f7ebf8 |
| Frontend | Ritik | 1be8e2b |

No additional branch merges were performed during
the Week 3 Day 1 review.

### 3. Backend Baseline Verification

The existing backend baseline was verified using
the following checks:

- Python version: 3.12.10.
- Python compilation: Passed.
- Automated tests: 140 passed.
- Failed tests: 0.
- Dependency warnings: 1.
- Dependency consistency: No broken requirements.
- Default inference mode: Mock.
- Real inference readiness: False.

These results apply to the existing backend
environment and do not establish unified ML,
data and backend integration.

### 4. Updated Model Integration Findings

| Requirement | Week 3 Finding | Status |
|---|---|---|
| Selected architecture | TerraSpectra3DCNN | Provisional |
| Patch dimensions | 9x9 in latest selected configurations | Partially resolved |
| Patch stride | 8 | Configured |
| Data input layout | NCHW | Configuration aligned |
| Model input layout | NCDHW | Adaptation utility available |
| Input dtype | float32 | Configuration aligned |
| Minimum spectral depth | 8 | Configured |
| Exact spectral depth | Unavailable | Blocked |
| Normalization | Training per-band standardization | Artifact verification pending |
| PCA | Compatibility unconfirmed | Pending |
| Inference batch size | 8 | Enforcement pending |
| Class mapping | Healthy and stressed | Provisional |
| Trained checkpoint | Unavailable | Blocked |

The benchmark spectral depth of 64 must not be
interpreted as the final approved band count.

The offline dataset preparation script still defaults
to 16x16 patches despite the updated 9x9 configuration.

Earlier ML configuration values also require
reconciliation with the selected model configuration.

### 5. Updated Data Pipeline Findings

The reviewed data implementation provides:

- Raster reading and window-based retrieval utilities.
- Source CRS and affine transformation preservation.
- Spatial patch extraction.
- Metadata-preserving patch batch preparation.
- Saved normalization artifact loading.
- Optional saved PCA transformation.
- DataLoader integration.
- Dataset registry and manifest documentation.

The following dependencies remain unresolved:

- Verified real hyperspectral dataset.
- Confirmed spectral band indices and wavelengths.
- Verified ground truth mapping.
- Compatible fitted preprocessing artifacts.
- Approved invalid-value handling policy.
- Production API request-to-patch provider.
- Stable scene, tile and patch identifiers.
- Verified geospatial coordinate transformations.
- Actual raster and patch retrieval limits.

The latest documented full data pipeline test result
was 139 passed, 1 skipped and 4 subtests passed
on December 11, 2026.

This result predates the December 16 and December 17
integration changes.

The latest combined ML and data implementation
has not been independently verified by the backend.

### 6. Updated Backend Integration Findings

The reviewed ML adapter provides model loading
and structured prediction interfaces.

However, the active FastAPI application is not
connected to the real predictor.

The reviewed ML adapter currently extracts:

- dataset_id
- sensor_name
- bounding_box
- include_uncertainty

The following validated backend request fields
are not forwarded to the patch provider:

- scene_id
- tile_id
- crs
- max_tiles

The Week 3 integration must preserve all required
validated request fields and enforce resource
constraints during actual processing.

Additional backend requirements include:

- Configured application startup lifecycle.
- Accurate active predictor readiness.
- Explicit mock and real inference provenance.
- Trusted checkpoint loading.
- Model input and prediction output validation.
- Controlled ML exception translation.
- Actual tile and total patch limits.
- Bounded inference execution.
- Geospatial response formatting.
- Unified end-to-end integration tests.

### 7. Updated Frontend Compatibility Findings

| Responsibility | Current Backend | Proposed Frontend |
|---|---|---|
| Prediction | /api/v1/predictions | /api/v1/analyze |
| System status | /api/v1/status | /api/v1/system/status |
| Job polling | Not implemented | /api/v1/jobs/{job_id} |

Additional compatibility requirements include:

- Final readiness response structure.
- Explicit mock response identification.
- GeoJSON prediction feature mapping.
- Confidence and uncertainty semantics.
- Error code field compatibility.
- Browser CORS configuration.
- X-Request-ID header exposure.
- Optional artifact representation.
- Synchronous or asynchronous execution agreement.

These requirements remain subject to frontend
and backend confirmation.

### 8. Consolidated Integration Dependencies

| Dependency | Proposed Owner | Status |
|---|---|---|
| Approved trained checkpoint | Harsh | Blocked |
| Exact model input contract | Harsh | Awaiting confirmation |
| Verified dataset and labels | Khushi | Blocked |
| Approved preprocessing artifacts | Harsh and Khushi | Blocked |
| API-driven patch provider | Khushi and Kanishka | Blocked |
| Model loading lifecycle | Kanishka | Planned |
| Actual resource enforcement | Kanishka | Planned |
| Geospatial metadata contract | Khushi and Kanishka | Pending |
| Frontend API contract | Ritvik and Kanishka | Pending |
| Unified runtime environment | Technical team | Pending |
| End-to-end verification | Technical team | Pending |

Ownership assignments are proposed and remain
subject to team confirmation.

### 9. Cross-Team Confirmation Status

| Stakeholder | Required Confirmation | Status |
|---|---|---|
| Harsh | Model, checkpoint, input and output contract | Awaiting reply |
| Khushi | Dataset, preprocessing and patch provider | Awaiting reply |
| Ritvik | Frontend API and visualization contract | Awaiting reply |
| Kanishka | Backend integration design | Provisional |

No final cross-team approval has been recorded.

Independent backend development may proceed while
these confirmations remain pending.

### 10. Week 3 Documentation References

The detailed Week 3 integration contract and active
blocker register are maintained in:

- [Week 3 Model Integration Contract](week3_model_contract.md)
- [Week 3 Integration Blocker Register](week3_integration_blockers.md)

The Week 2 open questions remain historical records.

New integration decisions, blocker resolution
evidence and stakeholder confirmations should be
recorded in the Week 3 documentation.

### 11. Scientific and Operational Safeguards

The backend must continue to:

- Preserve explicit mock inference identification.
- Reject incompatible model inputs.
- Avoid invented spectral band counts.
- Avoid invented class mappings.
- Avoid fabricated geospatial coordinates.
- Load only trusted model artifacts.
- Preserve request correlation.
- Enforce approved processing limits.
- Distinguish synthetic software verification from
  real-data scientific validation.

The provisional healthy and stressed classes
must not be represented as confirmed disease
diagnoses or pesticide recommendations.

Real inference readiness remains false until the
required model, data, preprocessing and provider
dependencies have been verified.

Production readiness has not been established.
