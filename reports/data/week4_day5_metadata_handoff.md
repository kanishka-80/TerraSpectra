# Week 4 Day 5 — Metadata-Preserving Batch Handoff

## Scope

A model-independent NumPy batch adapter was added to preserve alignment
between selected patches, labels, original dataset indices, and per-patch
metadata.

## Implementation

`prepare_patch_batch()` accepts a `PatchDataset` and an ordered sequence
of dataset indices. It returns:

- `patches`: contiguous float32 batch in NCHW layout
- `labels`: matching int64 labels, or null when labels are absent
- `metadata`: matching metadata entries, or null when metadata is absent
- `indices`: selected dataset indices in requested order

The adapter validates index shape, integer type, non-empty selection,
index bounds, and finite selected patch values.

## Integration boundary

The existing PyTorch DataLoader still emits tensors through TensorDataset
and does not preserve PatchDataset metadata in its batches. This adapter
provides a separate metadata-preserving handoff path; it does not modify
the DataLoader and does not claim model or API integration.

PyTorch is not installed in the active environment. Existing PyTorch-
dependent integration tests are skipped. Actual model batch acceptance
remains unverified.

## Pending approvals and limitations

The model data contract remains pending Harsh's confirmation. The API
input/output contract remains pending Kanishka's confirmation. No model-
specific tensor changes, PCA choices, band selection, or label semantics
are introduced by this work.

No real-scene inference or disease-detection result is claimed.
