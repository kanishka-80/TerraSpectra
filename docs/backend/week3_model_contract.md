# TerraSpectra - Week 3 Backend Model Integration Contract

## 1. Document Information

- Project: TerraSpectra
- Team: Team Strangers
- Owner: Kanishka Gupta - Backend Engineering
- Milestone: Week 3 Day 1
- Version: 0.1.0
- Status: Provisional - Awaiting Cross-Team Approval
- ML Lead: Harsh
- Data Engineering: Khushi
- Frontend Engineering: Ritvik

This document establishes the proposed Week 3 backend
model integration contract based on the latest reviewed
backend, ML and data engineering implementations.

Configuration alignment does not constitute final
cross-team approval or scientific validation.

---

## 2. Objectives

The Week 3 backend integration objectives are:

- Introduce a configured model loading lifecycle.
- Connect the prediction service to an approved ML adapter.
- Preserve explicit mock inference support.
- Validate model inputs and prediction outputs.
- Introduce bounded tile and patch processing.
- Preserve verified geospatial metadata.
- Maintain structured logging and request correlation.
- Verify integration and controlled failure paths.
- Prepare a reproducible backend integration handoff.

No fabricated model parameters, predictions, dataset
metadata or scientific results will be introduced.

---

## 3. Reviewed Repository Baseline

| Component | Branch | Reviewed Commit |
|---|---|---|
| Backend | Kanishka | 3f2da23 |
| ML Engineering | Harsh | 4d5cc6b |
| Data Engineering | khushi | 4f7ebf8 |
| Frontend | Ritik | 1be8e2b |

The Week 2 backend implementation has been merged
into the main branch through Pull Request #9.

The Week 3 backend review was performed on the
Kanishka branch without merging the other branches.

The reviewed ML and data branches contain identical
implementations within the compared inference, model
and training directories.

The compared backend integration test file is also
identical across the Harsh and khushi branches.

This does not establish complete branch equivalence.

---

## 4. Backend Baseline Verification

| Verification | Result |
|---|---|
| Python version | 3.12.10 |
| Python compilation | Passed |
| Dependency consistency | No broken requirements |
| Backend tests passed | 140 |
| Backend tests failed | 0 |
| Dependency warnings | 1 |
| Working directory | Clean |
| Mock inference | Available |
| Real model inference | Unavailable |
| Production readiness | Not established |

These results apply to the existing backend baseline,
not a combined backend, ML and data environment.

---

## 5. Current Backend API Contract

| Method | Endpoint | Current Responsibility |
|---|---|---|
| GET | / | Root API information |
| GET | /health | API health |
| GET | /api/v1/status | System and inference status |
| POST | /api/v1/predictions | Mock prediction |

The frontend proposes additional endpoint conventions:

- POST /api/v1/analyze
- GET /api/v1/system/status
- GET /api/v1/jobs/{job_id}

These proposed endpoints are not currently implemented
in the reviewed backend baseline.

Final endpoint naming and compatibility requirements
remain pending frontend confirmation.

---

## 6. Proposed Integration Architecture

Frontend Client
    |
    v
FastAPI Request Validation
    |
    v
InferenceService
    |
    +-- Mock Predictor
    |
    +-- Configured Real Predictor
            |
            v
        Bounded Patch Provider
            |
            v
        Approved Data Preprocessing
            |
            v
        Model Input Validation
            |
            v
        ML Model Inference
            |
            v
        Prediction Output Validation
            |
            v
        Geospatial Result Formatter
    |
    v
Standard Response Envelope
    |
    v
Frontend Client

The API route must remain thin.

Model execution, data retrieval, preprocessing,
resource management and result formatting must remain
separate responsibilities.

The production patch provider is not yet available.

---

## 7. Selected Model Configuration

| Parameter | Reviewed Value | Status |
|---|---|---|
| Model name | TerraSpectra3DCNN | Provisional |
| Model type | 3D-CNN | Provisional |
| Model selection | Retained baseline | Provisional |
| Task | Crop stress detection | Unconfirmed |
| Number of classes | 2 | Provisional |
| Trained checkpoint | Unavailable | Blocked |
| Model architecture alternatives | ViT and Hybrid | Available in ML branch |
| Final scientific model selection | Pending dataset validation | Blocked |

The retained CNN3D baseline is suitable for controlled
software integration experiments.

It must not be represented as a scientifically validated
crop disease detection model.

---

## 8. Model Input Contract

### 8.1 Data Pipeline Representation

Proposed input layout:

    [N, D, H, W]

Where:

- N: Number of selected patches.
- D: Spectral depth.
- H: Spatial patch height.
- W: Spatial patch width.

### 8.2 Model Representation

Proposed model input layout:

    [N, 1, D, H, W]

The singleton channel dimension is introduced through
the approved ML tensor adaptation utility.

The backend must not silently reshape incompatible
input tensors to bypass model validation.

### 8.3 Input Requirements

| Parameter | Reviewed Value | Status |
|---|---|---|
| Data type | float32 | Aligned |
| Data layout | NCHW | Aligned |
| Model layout | NCDHW | Aligned |
| Model channel dimension | 1 | Configured |
| Patch height | 9 | Provisional |
| Patch width | 9 | Provisional |
| Patch stride | 8 | Configured |
| Minimum spectral depth | 8 | Configured |
| Exact spectral depth | TBD | Blocked |
| Benchmark spectral depth | 64 | Synthetic benchmark only |
| Band ordering | Ascending wavelength | Verification pending |
| Non-finite values | Rejected | Required |

The benchmark depth of 64 must not be interpreted
as the final spectral band count.

The minimum supported spectral depth of 8 does not
establish compatibility with a trained checkpoint.

---

## 9. Configuration Compatibility Findings

The latest Khushi data configuration uses 9x9 patches.

The default patch extraction functions have also
been updated from 16x16 to 9x9.

However, the offline prepare_dataset.py script still
defaults to 16x16 patches.

An earlier Harsh data configuration specifies
13x13 patches and min-max normalization.

The selected final model configuration specifies
9x9 patches and training-split per-band standardization.

These inconsistencies require reconciliation before
real dataset preparation and inference integration.

No automatic cropping, padding, resizing or spectral
dimension adjustment will be used to hide mismatches.

---

## 10. Preprocessing Contract

The data pipeline owns approved preprocessing.

Required preprocessing responsibilities include:

- Verified spectral band selection.
- Verified wavelength ordering.
- Approved bad-band removal.
- NoData and invalid-value handling.
- Training-split per-band standardization.
- Reuse of saved training normalization parameters.
- Approved spatial patch extraction.
- Preservation of per-patch metadata.

Normalization parameters must not be fitted again
during validation, testing or inference.

The backend must not apply duplicate normalization
to already preprocessed model-ready inputs.

### 10.1 PCA Compatibility

The current data preprocessing configuration enables
PCA with 10 components.

The selected CNN3D model configuration does not
establish compatibility with these PCA components.

PCA usage remains checkpoint-dependent and requires
joint confirmation from Harsh and Khushi.

PCA components must not be represented as original
physical wavelength bands.

### 10.2 Invalid Patch Handling

The data pipeline currently supports a maximum invalid
fraction of 0.20 during patch filtering.

This filtering operation may retain non-finite values.

The ML model requires finite model-ready tensors.

An approved masking, rejection or imputation policy
must be established before inference.

The backend must reject incompatible inputs rather
than silently replace invalid spectral measurements.

---

## 11. Dataset Readiness

The reviewed data branch contains dataset registry
documentation for rice hyperspectral salinity data
and rice blast hyperspectral data.

The configured dataset identifier is:

    doi:10.5061/dryad.2jm63xsrm

The latest reviewed configuration records:

- License: CC0-1.0.
- Dataset path: null.
- Acquisition date: null.
- Ground truth path: null.
- Band indices: null.
- Wavelength metadata: null.
- Selected band count: null.
- Ground truth mapping verified: false.

The last documented dataset download remained incomplete.

The existence of dataset registry files does not
establish local dataset availability or validation.

Real-scene inference remains blocked until an approved
dataset and compatible preprocessing artifacts exist.

Salinity stress must not be interpreted as a confirmed
crop disease diagnosis.

---

## 12. Checkpoint and Model Loading Contract

The reviewed ML implementation provides:

    load_selected_model()

The reviewed backend-facing predictor provides:

    TerraSpectraBackendPredictor.from_startup_config()

These interfaces are available in the reviewed ML
and data branches but are not connected to the active
FastAPI application.

### 12.1 Checkpoint Requirements

A real inference checkpoint must have:

- An approved administrator-configured artifact path.
- Verified artifact identity and integrity.
- Compatible model architecture.
- Compatible model state dictionary.
- Confirmed class mapping.
- Confirmed spatial input dimensions.
- Confirmed spectral input requirements.
- Compatible normalization artifacts.
- Approved PCA configuration, if applicable.
- Verified training provenance.

The final model configuration currently contains:

    checkpoint.identifier: null
    checkpoint.path: null
    checkpoint.status: untrained_awaiting_confirmed_dataset

The final checkpoint location remains pending.

### 12.2 Artifact Security

Checkpoint paths must not be accepted from public
prediction requests.

Only trusted, verified model artifacts may be loaded.

The reviewed loader uses torch.load with
weights_only=False.

Untrusted serialized checkpoints must not be loaded
because deserialization may execute arbitrary code.

Checkpoint compatibility checks must be strengthened
where metadata is currently optional or incomplete.

---

## 13. Proposed Model Lifecycle

The backend should initialize the configured predictor
once per application process during application startup.

The proposed lifecycle is:

1. Read validated application configuration.
2. Determine the requested inference mode.
3. Verify required artifact availability.
4. Verify checkpoint and preprocessing compatibility.
5. Resolve the configured execution device.
6. Load the approved model.
7. Set evaluation mode.
8. Initialize the approved patch provider.
9. Verify the active predictor readiness.
10. Expose the resulting inference status.

Model loading must not occur for every HTTP request.

Inference must execute using the approved PyTorch
inference-mode workflow.

Application shutdown must release owned resources
according to the selected lifecycle implementation.

This lifecycle is planned for Week 3 Day 2.

---

## 14. Inference Mode and Readiness

The default backend execution mode remains mock.

The following readiness states are proposed:

| Condition | Real Inference Ready |
|---|---|
| Mock mode selected | False |
| Checkpoint missing | False |
| Checkpoint incompatible | False |
| Model initialization failed | False |
| Untrained model initialized | False |
| Synthetic checkpoint loaded | False |
| Required preprocessing unavailable | False |
| Required patch provider unavailable | False |
| Approved model and provider verified | True |

API health must remain separate from model readiness.

A successfully initialized untrained model does not
establish trained-model readiness.

A model execution result with is_mock=false does not
independently establish scientific validity.

If real inference initialization fails, the application
should remain available where safe.

Any permitted mock fallback must be explicit and
accurately identified in the response.

A failed real inference request must not silently
return fabricated successful predictions.

Final fallback policy remains subject to approval.

---

## 15. Request-to-Patch Provider Contract

The reviewed ML adapter accepts an injected callable:

    patch_batch_provider(request_fields)

The proposed provider response contains:

| Field | Description |
|---|---|
| patches | Ordered model-ready patch batch |
| metadata | Corresponding per-patch metadata |
| indices | Corresponding original dataset indices |
| labels | Optional internal ground truth labels |

Labels are not required for ordinary prediction.

The provider must preserve patch order and metadata
alignment.

The existing prepare_patch_batch utility supports
ordered NumPy batch preparation.

The existing preprocess_inference utility supports
saved normalization and optional PCA.

Neither utility independently implements the complete
API request-to-patch retrieval workflow.

The final provider implementation and ownership
remain pending.

---

## 16. Request Context Preservation

The backend currently validates and preserves:

- dataset_id
- sensor_name
- scene_id
- tile_id
- bounding_box
- crs
- max_tiles
- include_uncertainty

The reviewed ML adapter currently extracts only:

- dataset_id
- sensor_name
- bounding_box
- include_uncertainty

The following fields are not forwarded by that adapter:

- scene_id
- tile_id
- crs
- max_tiles

The integration layer must preserve all required
validated request fields.

The provider must not silently ignore resource limits
or geospatial request constraints.

Request context must remain distinct from verified
source raster metadata.

---

## 17. Resource Management Contract

| Resource | Reviewed or Proposed Value | Status |
|---|---|---|
| Default requested tile limit | 50 | Implemented |
| Maximum requested tile limit | 50 | Implemented default configuration |
| Inference batch size | 8 | ML configuration |
| Training batch size | 8 | Data branch configuration |
| Maximum actual tile count | TBD | Enforcement pending |
| Maximum total patch count | TBD | Pending |
| Maximum raster read size | TBD | Pending |
| Maximum memory allocation | TBD | Pending |
| Maximum execution duration | TBD | Pending |
| Maximum HTTP request body size | TBD | Pending |
| Maximum concurrent inference requests | TBD | Pending |

The requested max_tiles field is not equivalent
to model inference batch size.

An inference batch size of 8 does not limit the
total number of patches processed by a request.

The reviewed ML adapter does not currently enforce
chunked inference execution.

The data provider must enforce resource constraints
before expensive raster reads and allocations.

The backend must enforce total request processing
limits and bounded inference execution.

The exact limits must be established through
approved configuration and measured verification.

---

## 18. Prediction Output Contract

The reviewed ML prediction interface returns
structured batch predictions.

Expected model output information includes:

- Sample index.
- Predicted class ID.
- Predicted class name.
- Logits.
- Class probabilities.
- Confidence.
- Optional uncertainty.
- Per-patch geospatial metadata.

The reviewed adapter additionally returns:

- job_id
- prediction_type
- is_mock
- inference_status
- model_name
- model_version
- model_type
- device
- labels_confirmed
- dominant_predicted_class
- class_distribution
- mean_confidence
- mean_uncertainty
- scene_tile_reference
- predictions

The backend must validate actual predictor output
before returning it to the frontend.

Required validation includes:

- Expected prediction count.
- Valid class IDs.
- Finite numerical values.
- Valid probability ranges.
- Probability normalization.
- Confidence range.
- Uncertainty range, when present.
- Prediction and metadata alignment.
- Verified model provenance.
- Consistent request and job identification.

The final public response schema remains pending
frontend and ML confirmation.

---

## 19. Classification and Scientific Semantics

The current provisional class mapping is:

| Class ID | Label | Status |
|---|---|---|
| 0 | healthy | Provisional |
| 1 | stressed | Provisional |
| -1 | NoData / unclassified | Excluded from model classification |

NoData is not a third predicted model class.

The reviewed class configuration contains
task.confirmed=false.

The reviewed model loader must correctly interpret
the nested confirmation field.

Class labels must not be marked confirmed without
verified dataset annotation mapping and ML approval.

Softmax confidence must not be described as calibrated
clinical or scientific certainty.

The reviewed uncertainty calculation uses normalized
Shannon entropy.

Entropy must not be interpreted as a confidence
interval or a plus-or-minus probability margin.

Disease-specific diagnoses and pesticide recommendations
remain outside the verified inference capability.

---

## 20. Geospatial Metadata Contract

The backend request coordinate system is:

    EPSG:4326

Bounding box ordering is:

    [min_lon, min_lat, max_lon, max_lat]

The proposed per-patch metadata includes:

| Field | Purpose |
|---|---|
| dataset_id | Dataset reference |
| scene_id | Scene reference |
| tile_id | Tile reference |
| patch_id | Stable patch reference |
| source_id | Safe source identity |
| source_crs | Original raster CRS |
| crs | Output coordinate reference system |
| transform | Verified affine transformation |
| row | Source raster row |
| column | Source raster column |
| center_coords | Verified longitude and latitude |
| spatial_resolution_m | Verified spatial resolution |
| dataset_index | Original dataset index |

Additional internal provenance may include spectral
band indices and preprocessing artifact identity.

The exact public metadata schema remains provisional.

### 20.1 Coordinate Transformation

The proposed transformation workflow is:

1. Validate the requested WGS84 bounding box.
2. Resolve the approved source raster.
3. Verify the source CRS and affine transformation.
4. Transform request bounds to the source CRS.
5. Calculate the bounded raster window.
6. Preserve source pixel positions during extraction.
7. Calculate the patch center using the affine transform.
8. Transform the patch center to EPSG:4326.
9. Validate the resulting geographic coordinates.
10. Serialize approved frontend geometry.

Projected source coordinates must not be returned
as WGS84 longitude and latitude.

Geometry must not be fabricated when required
geospatial information is missing.

The existing backend geospatial schema is not yet
integrated with the real predictor output.

---

## 21. Frontend Response Compatibility

The existing backend response envelope contains:

- status
- timestamp
- job_id
- data

The proposed frontend-compatible data structure
contains:

- metadata
- features
- metrics
- artifacts

Potential field mappings are:

| ML Field | Proposed Frontend Field |
|---|---|
| dominant_predicted_class | metrics.dominant_class |
| class_distribution | metrics.class_distribution |
| mean_confidence | metrics.mean_score |
| mean_uncertainty | metrics.mean_uncertainty |
| confidence | properties.score |
| probabilities | properties.scores |
| uncertainty | properties.uncertainty |
| geospatial_metadata | properties.metadata |
| device | metadata.execution_device |
| is_mock | metadata.is_mock |

These mappings require frontend approval.

Individual patch-center GeoJSON Point features are
proposed when verified coordinates are available.

Raster artifacts, polygon geometry and download URLs
must not be generated without actual supporting data.

Current frontend compatibility issues include:

- Prediction endpoint naming.
- System status endpoint naming.
- Readiness response structure.
- Mock response detection.
- Error code field naming.
- Async job polling requirements.
- CORS configuration.
- X-Request-ID header exposure.

---

## 22. Error Handling and Observability

The backend currently supports:

- HTTP 422 for request validation failures.
- HTTP 503 for controlled InferenceError failures.
- HTTP 500 for unexpected server failures.
- Sanitized error messages.
- Structured JSON logging.
- Server-generated request correlation IDs.
- Inference lifecycle logging.
- Request and job ID association.

The reviewed ML exceptions include:

- BackendIntegrationError.
- InputContractError.
- CheckpointCompatibilityError.
- PredictionError.

The final exception translation policy remains
pending implementation.

Internal paths, raw exception messages, credentials,
raw raster content and sensitive model inputs must
not be exposed in public errors.

Existing request correlation behavior must be preserved.

The backend must distinguish invalid requests,
unavailable inference and unexpected internal failures.

---

## 23. Runtime Environment Compatibility

The existing backend baseline uses Python 3.12.10.

The reviewed ML documentation references Python 3.11
and a separate PyTorch CUDA installation workflow.

The reviewed ML and data requirements files contain
different dependency constraints.

A unified runtime environment has not been verified.

The team must establish:

- Supported Python version.
- Supported PyTorch version.
- CPU execution compatibility.
- Optional CUDA execution compatibility.
- Compatible NumPy and scientific dependencies.
- Reproducible dependency installation.
- Model and preprocessing artifact compatibility.

No dependency upgrades or environment changes were
performed during the Day 1 review.

---

## 24. Verification Evidence and Limitations

| Component | Reported Evidence |
|---|---|
| Backend baseline | 140 passed, 1 warning |
| Historical data pipeline | 139 passed, 1 skipped, 4 subtests |
| Reviewed ML integration | Synthetic model and checkpoint tests |
| Combined ML and data branch | Latest full test result unavailable |
| Actual FastAPI-to-ML integration | Not established |
| Real trained checkpoint | Unavailable |
| Real hyperspectral inference | Not established |
| Live frontend integration | Not established |

The historical data test result predates the latest
December 16 and December 17 integration changes.

The reviewed backend integration tests use a substitute
inference service rather than the active FastAPI route.

Historical test counts from different branches must
not be combined into a single verification result.

Synthetic model execution verifies software behavior,
not real-world model accuracy.

---

## 25. Week 3 Implementation Sequence

| Day | Objective |
|---|---|
| Day 1 | Review and document integration contract |
| Day 2 | Configured model loading and lifecycle |
| Day 3 | Connect prediction route to model adapter |
| Day 4 | Bounded tile and patch inference workflow |
| Day 5 | Geospatially traceable prediction results |
| Day 6 | End-to-end verification and benchmarking |
| Day 7 | Final documentation and integration handoff |

Tasks requiring unavailable artifacts or unresolved
team decisions must remain explicitly blocked.

Independent backend foundations may proceed without
claiming completed real inference integration.

---

## 26. Team Confirmation Register

| Stakeholder | Required Confirmation | Status |
|---|---|---|
| Harsh | Model, checkpoint and input/output contract | Awaiting reply |
| Khushi | Dataset, preprocessing and patch provider | Awaiting reply |
| Ritvik | API, GeoJSON, errors and frontend workflow | Awaiting reply |
| Kanishka | Backend lifecycle and integration design | Proposed |

No final approval has been recorded during this review.

This register must be updated only after receiving
actual team confirmation.

---

## 27. Integration Acceptance Criteria

- [ ] Approved model architecture.
- [ ] Verified real hyperspectral dataset.
- [ ] Confirmed spectral band selection and ordering.
- [ ] Confirmed patch dimensions.
- [ ] Approved normalization and PCA configuration.
- [ ] Verified trained checkpoint.
- [ ] Confirmed class mapping.
- [ ] Reproducible unified runtime environment.
- [ ] Configured startup model lifecycle.
- [ ] Verified active predictor readiness.
- [ ] Bounded request-to-patch provider.
- [ ] Actual tile and total patch limits.
- [ ] Validated model input and output.
- [ ] Verified per-patch metadata alignment.
- [ ] Verified geospatial coordinate transformations.
- [ ] Approved frontend response mapping.
- [ ] Explicit mock and real inference provenance.
- [ ] Controlled failure handling.
- [ ] Unified integration tests.
- [ ] Real-data end-to-end verification.

---

## 28. Related Documentation

- [Existing Inference Contract](inference_contract.md)
- [Geospatial Contract](geospatial_contract.md)
- [Logging Contract](logging_contract.md)
- [API Examples](api_examples.md)
- [Week 2 Final Handoff](week2_final_handoff.md)
- [Week 2 Open Questions](week2_open_questions.md)
- [Cross-Team Compatibility](cross_team_compatibility.md)
- [Backend Readiness Audit](backend_readiness_audit.md)
- [Week 3 Integration Blockers](week3_integration_blockers.md)

---

## 29. Final Status

The Week 3 Day 1 technical review establishes a
documented provisional backend integration baseline.

The backend remains operational in explicit mock mode.

The reviewed ML and data implementations provide
useful foundations for future real inference.

However, verified data, trained checkpoints, compatible
preprocessing, bounded data retrieval and final
cross-team approvals remain unresolved.

Backend implementation may proceed with independently
testable lifecycle, validation and reliability foundations.

Real model readiness, real-scene prediction capability
and production readiness must not be claimed until
the corresponding acceptance criteria are verified.
