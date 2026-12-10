# Preprocessing Persistence and Inference Update

Date: 2026-12-10
Owner: Khushi Tyagi

## Implemented
- PCA save/load using NumPy NPZ.
- SpectralNormalizer save/load.
- Existing StandardNormalizer persistence retained.
- Optional inference transformation using saved PCA.
- Inference reuses saved parameters and does not refit PCA.
- Persistence and inference tests added.

## Pending external verification
- Original dataset source and license verification.
- Confirmed wavelengths, band order and label semantics.
- Harsh's model/data contract approval.
- Real hyperspectral raster validation.
