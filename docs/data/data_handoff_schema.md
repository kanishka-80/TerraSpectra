# TerraSpectra Data Handoff Schema

## Scope

This document describes the model-independent patch batch adapter
currently implemented in:

`ml/src/terraspectra_ml/data/batch_contract.py`

The adapter is not a replacement for Harsh's model input contract
or Kanishka's API schema.

## Batch fields

| Field | Current handoff meaning |
|---|---|
| patches | Contiguous float32 patch array |
| labels | int64 labels when available; otherwise None |
| metadata | Per-item metadata when available; otherwise None |
| indices | Selected dataset indices |

## Validation behavior

The adapter validates selected indices for:
- Expected shape and integer type
- Non-empty selection
- Dataset index bounds

Selected patch data is checked for finite values.

## Metadata and geospatial expectations

When metadata is available, downstream consumers should preserve
the source-scene and tile association. Relevant information may
include scene identity, CRS, affine transform, tile bounds,
source position, and preprocessing configuration identity.

The exact required metadata fields and serialization format
must be confirmed with Harsh and Kanishka.

## Contract decisions still pending

- Model tensor axis order
- Model-required band order and count
- Model patch dimensions
- Final normalization/scaling parameters
- Label encoding
- API request/response field names
- Metadata serialization and transport format

Do not infer these fields from the adapter or invent API schemas.
