
# TerraSpectra - Cross-Team Compatibility Matrix

## Document Information

- Project: TerraSpectra
- Team: Team Strangers
- Owner: Kanishka - Backend Engineering
- Milestone: Week 2 Day 7
- Version: 1.0.0
- Status: Integration review completed
- Cross-team contract approval: Pending
- Backend inference mode: Mock only

---

## 1. Purpose

This document consolidates the compatibility findings
between the TerraSpectra backend, frontend, machine
learning model and data engineering pipeline.

The findings are based on reviewed branch documentation,
configuration files, implementation files and reported
verification results.

Source review does not establish successful runtime
integration between the four components.

---

## 2. Team Responsibilities

| Member | Module | Responsibility |
|---|---|---|
| Kanishka | Backend | API, validation, orchestration, integration and reliability |
| Ritvik | Frontend | Dashboard, GIS visualization and API consumption |
| Harsh | ML Engineering | Model architecture, training and inference |
| Khushi | Data Engineering | Dataset preparation, preprocessing and metadata |

---

## 3. Reviewed Branches

| Branch | Module | Review Status |
|---|---|---|
| origin/Kanishka | Backend | Reviewed and locally tested |
| origin/Ritik | Frontend | Contract and implementation reviewed |
| origin/Harsh | ML model | Contract and adapter reviewed |
| origin/khushi | Data pipeline | Contract, configuration and handoff reviewed |

The verified backend implementation baseline is 1b30f32.

The reviewed data engineering update is ca397bc.

No unified runtime integration result is claimed.

---

## 4. Backend and Frontend Compatibility

| ID | Component | Current Backend | Frontend Requirement | Status |
|---|---|---|---|---|
| FE-01 | Health endpoint | GET /health | GET /health | Compatible |
| FE-02 | Status endpoint | GET /api/v1/status | GET /api/v1/system/status | Mismatch |
| FE-03 | Prediction endpoint | POST /api/v1/predictions | POST /api/v1/analyze | Mismatch |
| FE-04 | Job status endpoint | Not implemented | GET /api/v1/jobs/{job_id} | Pending |
| FE-05 | Dataset ID | Supported | Required by analysis workflow | Compatible |
| FE-06 | Sensor name | Supported | Supported | Compatible |
| FE-07 | Bounding box | EPSG:4326 | EPSG:4326 | Compatible |
| FE-08 | Uncertainty preference | Supported | Supported | Compatible |
| FE-09 | Requested tile count | Default and maximum 50 | Default 50 | Partial |
| FE-10 | Async execution field | Unsupported | async_execution | Mismatch |
| FE-11 | Response envelope | status, timestamp, job_id, data | Same outer envelope | Compatible |
| FE-12 | Prediction metadata | Mock data and request context | Structured metadata | Partial |
| FE-13 | Prediction metrics | Schema exists | Dashboard metrics | Pending |
| FE-14 | Spatial features | Not generated | GeoJSON features | Pending |
| FE-15 | Error code | code | error_code | Mismatch |
| FE-16 | Request correlation | X-Request-ID | Header consumption | Partial |
| FE-17 | CORS | Not finalized | Cross-origin browser access | Pending |
| FE-18 | Raster artifacts | Not implemented | Optional artifact URLs | Pending |
| FE-19 | Readiness structure | Nested inference object | Top-level readiness fields | Mismatch |
| FE-20 | Mock identification | data.is_mock | data.metadata.is_mock or _isMock | Mismatch |

---

## 5. Frontend Response Adapter Findings

Reviewed implementation:

frontend/src/adapters/predictionAdapter.js

The frontend adapter supports:

- Standard response envelopes.
- Asynchronous job envelopes.
- Structured error responses.
- Optional metadata.
- Missing prediction geometries.
- Unknown class categories.
- Prediction metric normalization.
- Mock and sample fixture identification.

### 5.1 Mock Identification

The backend currently returns:

data.is_mock = true

The reviewed frontend adapter checks:

- payload._isMock
- payload.data.metadata.is_mock
- payload.data.metadata.isMock
- rawResponse._isMock

The current backend mock flag is not directly consumed
by this adapter.

The integration must preserve explicit mock identification
before the frontend consumes live backend responses.

### 5.2 Prediction Features

The frontend adapter primarily consumes data.features.

The ML predictor returns a predictions collection.

The current backend mock response contains neither
real prediction features nor real prediction metrics.

A verified response transformation is required.

### 5.3 Geometry Validation

The frontend supports null geometry.

Its current geometry checks do not establish complete
GeoJSON validity or coordinate correctness.

Missing or unverified coordinates must not be replaced
with fabricated spatial features.

### 5.4 Error Compatibility

The backend returns code.

The frontend adapter expects error_code for structured
API errors.

A shared error contract or explicit compatibility
mapping must be agreed.

### 5.5 Empty Predictions

A response containing no features may produce an empty
frontend view model.

A successful HTTP response must not be interpreted as
successful real model inference.

---

## 6. Backend and ML Compatibility

| ID | Component | Current Backend | ML Implementation | Status |
|---|---|---|---|---|
| ML-01 | Predictor interface | Replaceable callable | TerraSpectraBackendPredictor | Potentially compatible |
| ML-02 | Model initialization | Placeholder adapter | Startup model loading interface | Integration pending |
| ML-03 | Checkpoint | Configurable artifact path | Trained checkpoint unavailable | Blocked |
| ML-04 | Execution device | Configurable CPU default | Automatic device selection | Partial |
| ML-05 | Model input | No real tensor execution | Float32 patch batches | Pending |
| ML-06 | Patch dimensions | Not hardcoded | Provisional 9x9 patches | Partial |
| ML-07 | Spectral depth | Not hardcoded | Minimum 8, benchmark 64 | Unconfirmed final depth |
| ML-08 | Tensor layout | Provider integration pending | NCHW to NCDHW | Pending |
| ML-09 | Class labels | Not assumed | Provisional healthy and stressed | Unconfirmed |
| ML-10 | Prediction probabilities | Metrics schema available | Per-patch probabilities | Pending mapping |
| ML-11 | Confidence | Schema available | Prediction confidence | Pending mapping |
| ML-12 | Uncertainty | Request preference supported | Normalized entropy | Pending mapping |
| ML-13 | Per-patch metadata | Standalone schema | Geospatial metadata collection | Partial |
| ML-14 | Request context | Eight effective request fields | Extracts four request fields | Mismatch |
| ML-15 | Error handling | InferenceError and generic exceptions | ML-specific exceptions | Pending mapping |
| ML-16 | Resource enforcement | Requested tile validation | Model batch size configuration | Partial |
| ML-17 | Real inference provenance | Mock execution only | Untrained smoke baseline available | Pending validation |

---

## 7. ML Adapter Integration Findings

The reviewed ML implementation exposes a predictor
boundary through TerraSpectraBackendPredictor.

The proposed integration flow is:

Validated API request
    -> InferenceService
    -> ML backend predictor
    -> Patch batch provider
    -> Tensor adaptation
    -> Model execution
    -> Prediction output validation
    -> Standard API response

The current backend does not execute this workflow.

### 7.1 Request Field Preservation

The backend preserves:

- dataset_id
- sensor_name
- scene_id
- tile_id
- bounding_box
- crs
- max_tiles
- include_uncertainty

The reviewed ML request extraction preserves:

- dataset_id
- sensor_name
- bounding_box
- include_uncertainty

The following fields require explicit propagation:

- scene_id
- tile_id
- crs
- max_tiles

Preserving these fields in the backend response does
not prove that the ML or data provider receives them.

### 7.2 Model Readiness

The reviewed model configuration identifies an untrained
baseline with no confirmed trained checkpoint.

Successful execution of an untrained neural network
does not establish valid crop stress prediction.

An is_mock value of false alone is insufficient evidence
of trained-model readiness or prediction validity.

Future readiness checks must verify:

- Model loading success.
- Checkpoint provenance.
- Input contract compatibility.
- Active predictor configuration.
- Confirmed preprocessing.
- Confirmed model labels.

### 7.3 Model Output Validation

Before returning real predictions, the backend must
validate the agreed output contract.

Required verification areas include:

- Prediction count.
- Metadata count and alignment.
- Finite numeric outputs.
- Probability and confidence ranges.
- Class identifiers and ordering.
- Uncertainty semantics.
- Model provenance.
- Verified spatial references.

The current backend does not implement complete
real-model output validation.

---

## 8. Backend and Data Pipeline Compatibility

| ID | Component | Backend Requirement | Data Pipeline Status | Compatibility |
|---|---|---|---|---|
| DATA-01 | Dataset references | Dataset identifiers | Dataset registration available | Partial |
| DATA-02 | Verified source archive | Required for real inference | Not downloaded | Blocked |
| DATA-03 | Tensor layout | Agreed provider contract | NCHW float32 | Partial |
| DATA-04 | Patch dimensions | ML-compatible patches | Configured size 16 | Mismatch with ML 9x9 |
| DATA-05 | Patch stride | Bounded generation | Configured stride 8 | Pending approval |
| DATA-06 | Spectral wavelengths | Verified ordering | Exact mapping unavailable | Blocked |
| DATA-07 | Normalization | Reuse training parameters | Persistence implemented | Partial |
| DATA-08 | PCA | Model-compatible preprocessing | Enabled with 10 components | Pending agreement |
| DATA-09 | Metadata alignment | One-to-one patch metadata | NumPy batch adapter implemented | Partial |
| DATA-10 | Source CRS | Preserve original CRS | Geospatial support available | Partial |
| DATA-11 | WGS84 coordinates | Verified longitude and latitude | Real raster validation pending | Pending |
| DATA-12 | Dataset storage | Resolvable storage reference | Final reference contract pending | Pending |
| DATA-13 | Label semantics | Confirmed model taxonomy | UNCONFIRMED | Blocked |
| DATA-14 | Actual tile retrieval | Bounded provider | Not integrated with backend | Pending |
| DATA-15 | Total patch limits | Enforced processing bounds | Final limits pending | Pending |

---

## 9. ML and Data Pipeline Compatibility

| Parameter | Harsh ML Configuration | Khushi Data Configuration | Status |
|---|---|---|---|
| Input dtype | float32 | float32 | Aligned |
| Initial tensor layout | NCHW | NCHW | Aligned |
| Model tensor layout | NCDHW | Requires model adaptation | Partial |
| Spatial patch size | 9x9 | 16x16 | Mismatch |
| Spectral depth | Minimum 8, benchmark 64 | Final depth unconfirmed | Pending |
| PCA | Model-specific approval required | Enabled, 10 components | Pending |
| Normalization | Training-split per-band standardization | Standard normalization, train only | Partial |
| Label semantics | Provisional healthy/stressed | UNCONFIRMED | Blocked |
| Checkpoint | Trained checkpoint unavailable | Verified real samples unavailable | Blocked |
| Batch metadata | One entry per patch | Metadata-preserving NumPy adapter | Partial |

### Critical Compatibility Requirement

Patch dimensions must be finalized jointly by Harsh
and Khushi before real predictor integration.

The backend must not independently resize patches
from 16x16 to 9x9 without an approved preprocessing
contract.

PCA components are not equivalent to original spectral
bands or verified wavelength positions.

The backend must not assume that ten PCA components
satisfy the model's wavelength-based input contract.

---

## 10. Dataset Verification Status

The reviewed data engineering report identifies:

- Source: Dryad
- DOI: 10.5061/dryad.2jm63xsrm
- License reported by data team: CC0-1.0
- Dataset: Rice hyperspectral salinity-stress experiment
- Published spectral bands: 243
- Published wavelength range: 550-1700 nm
- Local archive status: NOT_DOWNLOADED

These are data-team-reported source details.

The backend review does not independently verify
the dataset archive or its contents.

The manifest validation was reported as template-only.

No verified real observations were present in that
manifest.

Salinity treatment labels must not be represented
as confirmed crop disease labels.

---

## 11. Proposed ML-to-Frontend Response Mapping

| ML Output | Proposed API Output |
|---|---|
| job_id | job_id |
| model_name | data.metadata.model_name |
| model_version | data.metadata.model_version |
| device | data.metadata.execution_device |
| is_mock | data.metadata.is_mock |
| dominant_predicted_class | data.metrics.dominant_class |
| class_distribution | data.metrics.class_distribution |
| mean_confidence | data.metrics.mean_score |
| mean_uncertainty | data.metrics.mean_uncertainty |
| predictions | data.features after validated transformation |
| predicted_class_name | feature.properties.class |
| confidence | feature.properties.score |
| probabilities | feature.properties.scores after agreed class mapping |
| uncertainty | feature.properties.uncertainty |
| geospatial_metadata | feature.properties.metadata |

This mapping is a proposed integration contract.

It is not implemented or approved by all team members.

Score type must be explicitly defined.

Normalized entropy must not be presented as a
statistical confidence interval.

Class distribution represents the agreed prediction
population and must not automatically be interpreted
as geographic area coverage.

---

## 12. Proposed Geospatial Metadata Mapping

| Field | Required Convention |
|---|---|
| scene_id | Verified source scene identifier |
| tile_id | Verified source tile identifier |
| patch_id | Unique patch reference |
| source_id | Original source reference |
| source_crs | Original raster coordinate system |
| crs | EPSG:4326 for frontend visualization |
| center_coords | Verified longitude and latitude |
| spatial_resolution_m | Positive finite resolution |
| row | Original raster row |
| column | Original raster column |
| dataset_index | Original sample index |

The final metadata contract requires joint approval.

The reviewed ML and data examples contain metadata
naming and coordinate convention differences.

The col and column field conventions must be reconciled.

Native projected coordinates must not be treated as
WGS84 longitude and latitude.

A GeoJSON point may be generated only after the
coordinate reference and transformation are verified.

Unverified geometry should remain null.

---

## 13. Cross-Team Integration Blockers

Priority definitions:

- P0: Blocks validated real inference.
- P1: Blocks reliable frontend or backend integration.
- P2: Maintenance or later-stage reliability improvement.

| ID | Blocker | Priority | Owner |
|---|---|---|---|
| INT-01 | Verified dataset archive unavailable | P0 | Khushi |
| INT-02 | Patch size mismatch: 9x9 versus 16x16 | P0 | Harsh / Khushi |
| INT-03 | PCA and spectral preprocessing compatibility | P0 | Harsh / Khushi |
| INT-04 | Exact wavelength mapping unavailable | P0 | Harsh / Khushi |
| INT-05 | Unconfirmed class semantics | P0 | Harsh / Khushi |
| INT-06 | Trained checkpoint unavailable | P0 | Harsh |
| INT-07 | Request-to-patch provider not integrated | P0 | Kanishka / Khushi |
| INT-08 | Real predictor not integrated | P0 | Kanishka / Harsh |
| INT-09 | Endpoint naming mismatch | P1 | Kanishka / Ritvik |
| INT-10 | Status response mismatch | P1 | Kanishka / Ritvik |
| INT-11 | Mock identification mismatch | P1 | Kanishka / Ritvik |
| INT-12 | Error code mismatch | P1 | Kanishka / Ritvik |
| INT-13 | Prediction feature mapping | P1 | Kanishka / Harsh / Ritvik |
| INT-14 | Verified geospatial coordinate mapping | P1 | All teams |
| INT-15 | Actual tile and patch resource enforcement | P1 | Kanishka / Harsh / Khushi |
| INT-16 | Browser CORS and header exposure | P1 | Kanishka / Ritvik |
| INT-17 | Async job lifecycle | P1 if required | Kanishka / Ritvik |
| INT-18 | Unified integration tests | P1 | All teams |
| INT-19 | Raster and summary artifact generation | P2 | Kanishka / Ritvik |
| INT-20 | Production observability and deployment | P2 | Kanishka |

Priorities are proposed engineering recommendations
and remain subject to team approval.

---

## 14. Team Confirmation Checklist

### Harsh - ML Engineering

- [ ] Finalize spatial patch dimensions.
- [ ] Confirm final spectral input requirements.
- [ ] Approve normalization and PCA compatibility.
- [ ] Confirm class labels and class ordering.
- [ ] Provide a verified trained checkpoint.
- [ ] Confirm model initialization requirements.
- [ ] Finalize predictor output schema.
- [ ] Confirm confidence and uncertainty semantics.
- [ ] Preserve all required request context fields.
- [ ] Confirm total patch processing constraints.

### Khushi - Data Engineering

- [ ] Obtain and verify the source dataset archive.
- [ ] Validate actual hyperspectral raster samples.
- [ ] Confirm exact wavelength mapping.
- [ ] Finalize patch dimensions with Harsh.
- [ ] Confirm normalization and PCA parameters.
- [ ] Confirm dataset storage reference conventions.
- [ ] Finalize scene, tile and patch identifiers.
- [ ] Confirm native CRS and affine transformation.
- [ ] Provide verified WGS84 patch coordinates.
- [ ] Confirm patch provider implementation.

### Ritvik - Frontend Engineering

- [ ] Confirm final endpoint names.
- [ ] Confirm system readiness response structure.
- [ ] Confirm synchronous or asynchronous workflow.
- [ ] Confirm mock identification mapping.
- [ ] Confirm error response contract.
- [ ] Confirm X-Request-ID consumption.
- [ ] Confirm GeoJSON feature requirements.
- [ ] Confirm model provenance presentation.
- [ ] Confirm score and uncertainty presentation.
- [ ] Complete live browser integration testing.

### Kanishka - Backend Engineering

- [x] Implement inference service abstraction.
- [x] Implement separate mock predictor.
- [x] Implement model adapter foundation.
- [x] Implement request validation.
- [x] Implement geospatial request context.
- [x] Implement requested tile limit validation.
- [x] Implement structured logging.
- [x] Implement request correlation.
- [x] Verify local mock HTTP workflow.
- [ ] Finalize cross-team API contract.
- [ ] Integrate bounded patch provider.
- [ ] Integrate real model predictor.
- [ ] Validate real prediction outputs.
- [ ] Implement agreed frontend response mapping.
- [ ] Implement CORS and header exposure.
- [ ] Enforce actual processing resource limits.
- [ ] Complete unified integration testing.

---

## 15. Verification Summary

| Module | Reported Verification | Limitation |
|---|---|---|
| Backend | 140 passed, 1 warning | Mock-based backend tests |
| ML | Synthetic model and adapter tests reported | No validated trained-model integration |
| Data pipeline | 139 passed, 1 skipped, 4 subtests passed | Real dataset unavailable |
| Frontend | Contract and adapter reviewed | Live backend browser integration pending |
| Combined system | Not established | Unified runtime verification pending |

The module-level test results originate from different
branches and environments.

They must not be added together and presented as a
single unified integration test result.

---

## 16. Recommended Integration Sequence

1. Resolve the ML and data tensor contract.
2. Confirm preprocessing and label semantics.
3. Finalize the frontend API contract.
4. Obtain and verify the required dataset.
5. Implement a bounded patch provider.
6. Connect the verified ML predictor.
7. Validate model readiness and provenance.
8. Validate prediction output structures.
9. Generate verified spatial response features.
10. Complete browser-based frontend integration.
11. Execute unified regression and real-data tests.
12. Review production deployment requirements.

This sequence is proposed and does not replace the
approved project roadmap.

---

## 17. Supporting Documentation

- [Week 2 Final Handoff](week2_final_handoff.md)
- [Inference Contract](inference_contract.md)
- [Geospatial Contract](geospatial_contract.md)
- [Logging Contract](logging_contract.md)
- [Week 2 Open Questions](week2_open_questions.md)
- [Backend Scope](backend_scope.md)

---

## 18. Final Compatibility Assessment

The TerraSpectra backend provides a tested foundation
for mock inference, request validation, geospatial
context preservation and operational observability.

The reviewed frontend, ML and data components contain
implementation foundations for future integration.

However, unresolved API differences, patch dimensions,
preprocessing compatibility, dataset availability,
checkpoint availability and label semantics prevent
validated real end-to-end inference.

The current compatibility matrix records these
differences without claiming that they are resolved.

Final cross-team approval and runtime integration
verification remain pending.
