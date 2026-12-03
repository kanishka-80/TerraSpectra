# TerraSpectra — Final Data Quality Report

Date: 3 December 2026
Work: Week 4 Day 6

## Dataset availability

The project workspace audit found no TIFF, CSV, HDF5, NPY, or NPZ
source dataset files outside virtual-environment and Git directories.
Therefore, no real-scene demonstration sample could be prepared.

## Provenance and licensing

The following remain pending:
- Dataset source and license verification
- Acquisition details and scene identifiers
- Hyperspectral band definitions, wavelength units, and band order
- Crop-condition label definitions
- Train, validation, and test split provenance

No unverified provenance or licensing claims are made.

## Real-data validation

Preprocessing, raster-reading, quality-checking, patch-dataset,
and geospatial traceability software and tests are present.

Real-scene validation remains pending for:
- Band order and output dimensions
- NoData and masking behavior
- CRS, affine transform, and spatial alignment
- Tile bounds and source-scene traceability
- End-to-end processing on an approved source scene

## Software test evidence

The previously recorded full-suite result was:
- 125 passed
- 9 skipped
- 4 subtests passed

The current environment does not have PyTorch installed.
PyTorch-dependent integration tests are skipped and are not
claimed as verified.

## Integration approvals

- Harsh: model input contract confirmation pending.
- Kanishka: backend/API handoff confirmation pending.

## Demonstration readiness

A real-data demonstration is not ready because an approved dataset,
license evidence, and verified labels are not available.

## Conclusion

The recorded software tests passed, but real-data validation and
scientific demonstration remain blocked by dataset availability
and pending team confirmations.

No disease-detection accuracy or early-warning performance is claimed.
