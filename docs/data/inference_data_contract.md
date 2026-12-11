# TerraSpectra — Week 4 Inference Data Contract

**Date:** 2 December 2026
**Owner:** Khushi — ML & Data Engineering
**Version:** Draft v0.1
**Status:** REVIEWED — APPROVAL PENDING

## 1. Purpose

This document records the Week 4 review of the existing model-data
contract and the requirements for consistent training and inference
preprocessing. It is a versioned review draft, not an approved model
or backend interface.

## 2. Existing configuration

The current data configuration records a patch size of 16, stride 8,
NCHW axes, float32 output, and masked NoData handling. The preprocessing
configuration specifies Standard normalization and PCA with 10
components. Normalization and PCA are configured to fit on training
data only.

These values describe the current software configuration. They must
not be interpreted as confirmation from the selected model owner.

## 3. Model requirements awaiting confirmation

Harsh must confirm the selected model candidate, exact tensor layout,
patch dimensions, expected band selection and ordering, wavelength
units, data type, normalization method and value range, PCA compatibility,
label encoding, and required per-patch metadata.

The existing NCHW convention and 16 x 16 patch configuration remain
provisional until reviewed and accepted by the model owner.

## 4. Backend handoff requirements

Kanishka must confirm the API input and output contract, including
how scene identifiers, tile coordinates, preprocessing configuration,
and relevant metadata are passed and returned.

The API schema and responsibility boundaries must be documented
before claiming successful backend-to-model integration.

## 5. Training and inference consistency

Inference must reuse the approved preprocessing configuration and
fitted training parameters. Normalization and PCA must not be refitted
on incoming inference scenes. Band ordering, wavelength metadata,
NoData handling, and tensor dimensions must remain consistent with
the approved model contract.

## 6. Data and scientific safeguards

Dataset source, license, acquisition details, band indices, wavelength
metadata, and label semantics remain unconfirmed in the current
configuration. No real-scene validation or disease-detection result
is claimed by this review.

Source CRS, affine transform, scene identity, and tile provenance
must be preserved. Training splits and label mappings must not be
silently changed.

## 7. Day 1 review outcome

The existing configuration and documentation have been reviewed.
The requirements and approval dependencies are now recorded in this
draft. A final configuration freeze is blocked until Harsh confirms
the model input requirements and Kanishka confirms the API contract.

**Next action:** Obtain both confirmations, resolve any training versus
inference preprocessing differences, then publish an approved,
versioned configuration.

## 8. Persistence implementation update — 10 December 2026

PCA and SpectralNormalizer persistence have now been implemented
using NumPy NPZ files.

The inference function supports an optional saved PCA artifact
through its pca_path argument. When pca_path is provided, inference
loads the saved PCA parameters and applies the fitted transform.
It does not fit PCA on incoming inference data.

Important integration condition:
- The caller must explicitly provide the saved PCA artifact path.
- Omitting pca_path means inference applies saved StandardNormalizer
  parameters only.
- The preprocessing configuration currently enables PCA, so the
  production caller must resolve and pass the correct saved artifact.
- Harsh must confirm whether PCA is required by the selected model.

This code capability does not constitute model-owner approval.
