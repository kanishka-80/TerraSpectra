# Preprocessing and Model Persistence Audit

Date: 10 December 2026
Owner: Khushi Tyagi
Project: TerraSpectra

## 1. Standard Normalization

Reviewed the existing StandardNormalizer implementation.

Verified implementation features:
- Channel-wise standardization.
- Training-data-only parameter fitting.
- Handling of non-finite training values.
- Validation of channel dimensions.
- Saving mean and scale using NumPy NPZ.
- Loading parameters with allow_pickle=False.
- Validation of loaded parameters.

Existing tests cover save/load consistency and deterministic
reuse of fitted normalization parameters.

## 2. Spectral Normalization

Reviewed SpectralNormalizer.

Existing functionality includes:
- Feature-wise standardization.
- Non-finite input validation.
- Constant-feature handling.
- Float32 transformed output.

Persistent save/load support is not currently implemented.

## 3. PCA Audit

Reviewed SpectralPCA implementation and existing tests.

Verified test coverage includes:
- Training-only PCA fitting.
- Reuse of fitted PCA transformations.
- Feature-count validation.
- Non-finite input rejection.
- Explained variance reporting.

PCA model persistence is not yet implemented.

## 4. Inference Integration

The existing inference preprocessing module explicitly
keeps PCA and band selection outside its current scope.

PCA persistence and inference integration remain pending.

## 5. Configuration Review

Reviewed preprocessing.yaml and data.yaml.

Current configuration specifies:
- Standard normalization.
- Training-only fitting.
- PCA enabled with 10 components.
- Non-finite value rejection.
- NoData masking.

Dataset source, license, wavelengths, label semantics,
and collaborator approval remain unconfirmed.

## 6. Next Actions

1. Implement safe PCA parameter persistence.
2. Add PCA save/load tests.
3. Review inference integration requirements.
4. Verify preprocessing configuration against implementation.
5. Confirm dataset metadata and model input contract.

Note: This audit records implementation review findings.
It does not claim real-dataset validation or collaborator approval.
