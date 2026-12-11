# TerraSpectra — Week 4 Final Data Handoff

Date: 3 December 2026
Owner: Khushi — ML & Data Engineering
Branch: khushi

## 1. Handoff status

This document summarizes the implemented data-pipeline work,
available software verification, integration boundaries, and
remaining dependencies.

The handoff describes the current repository state. It does not
claim that real-scene validation or model integration is complete.

## 2. Implemented data-pipeline areas

The repository includes code and tests for:

- Raster reading and data-quality checks
- Preprocessing and inference preprocessing
- Patch extraction and patch dataset handling
- Patch manifests and data loading utilities
- Geospatial window and tile traceability
- Pipeline diagnostics and reliability checks
- Metadata-preserving patch batch handoff

The batch handoff adapter is model-independent. It prepares
contiguous float32 patches, optional int64 labels, optional
metadata, and selected indices.

## 3. Preprocessing handoff

Inference preprocessing must use the approved training-time
preprocessing parameters and exact model-required band order.

Do not refit normalization or PCA on incoming inference scenes.
Do not change band selection, tensor layout, patch dimensions,
label mapping, or normalization assumptions without approval
from the model team.

The final model-specific contract is not frozen until Harsh
confirms the selected model requirements.

## 4. Geospatial metadata behavior

The data pipeline includes geospatial and tile traceability
support. Downstream integration must preserve, where supplied:

- Source scene identity
- Coordinate reference system (CRS)
- Affine transform
- Tile bounds and source position
- Relevant preprocessing/configuration identity

The backend must retain the association between each result
and its source scene/tile. Real-scene alignment still requires
verification with an approved raster.

## 5. Sample input status

No approved real hyperspectral sample is currently included
in the project workspace.

See `data/samples/README.md` for the requirements before
adding a demonstration sample.

Synthetic fixtures are software test inputs only. They are
not evidence of crop-disease detection or real-world accuracy.

## 6. Team responsibilities and pending confirmations

### Harsh — ML Engineering

Confirm:
- Selected model and expected tensor layout
- Required band order and band count
- Patch dimensions and data type
- Scaling and normalization expectations
- Label encoding and per-patch metadata requirements

### Kanishka — Backend/API

Confirm:
- API input and output schema
- Scene and tile metadata fields
- Preprocessing configuration/version propagation
- Error response and validation behavior
- How result metadata will retain source-scene traceability

Do not invent or silently freeze either team's contract.

## 7. Known limitations

1. No approved real hyperspectral dataset is present in the workspace.
2. Dataset provenance and license remain unverified.
3. Wavelength metadata, band order, and label definitions remain unverified.
4. Real-scene NoData and geospatial alignment checks remain pending.
5. PyTorch-dependent tests are skipped in the current environment.
6. Backend/model end-to-end integration is not established by the
   model-independent batch adapter tests.
7. A real-data demonstration sample is not available.

## 8. Prioritized next improvements

1. Obtain an approved dataset and document source/license details.
2. Confirm the model input contract with Harsh.
3. Confirm the API handoff contract with Kanishka.
4. Install/use the team's supported PyTorch environment and run
   the skipped integration tests.
5. Validate one approved real scene from input through tile output.
6. Verify band order, NoData behavior, CRS, transform, bounds,
   labels, and reproducibility.
7. Record measured performance on a representative approved scene.
8. Add a small licensed demonstration sample if permitted.

## 9. Scientific and reporting guardrails

General vegetation stress labels must not be presented as
verified crop-disease labels.

Software pipeline tests establish software behavior, not model
accuracy. No disease-detection accuracy, early-warning capability,
forecasting performance, or scientific validation is claimed
without suitable real data and evaluation evidence.

## 10. Handoff acceptance

This document is a technical handoff of the current implementation
and known blockers. Harsh and Kanishka must review and confirm
their respective contracts before final model/API integration.

## 11. Latest software verification — 10 December 2026

The local full test suite reported:
- 139 passed
- 1 skipped
- 4 subtests passed

The skipped test is the expected missing-PyTorch error-path test
when PyTorch is installed. This result verifies software tests,
not real-scene scientific accuracy.
