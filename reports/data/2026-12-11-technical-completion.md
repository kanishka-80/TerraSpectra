# Technical Completion Report

Date: 2026-12-11
Branch: khushi
Dataset DOI: doi:10.5061/dryad.2jm63xsrm
Dataset file ID: 1473352

## Execution Results

- Download status: BLOCKED_NO_API_TOKEN
- Extraction status: NOT_STARTED
- Data validation status: NOT_RUN
- Image files inventoried: 0
- Info files found: 0
- Test suite status: PASSED

## Data Integrity

Expected archive size: 39356721598 bytes
Expected SHA-256: 82ee7fd6bfbb370bd330bcf12a9afac5ff1a2e22b5f30c39dd9de84f5f2576

## Outstanding Verification

- Exact wavelength mapping must be verified from source documentation.
- Label meanings must be verified from the original dataset.
- Salinity stress must not be treated as disease labels.
- Manifest rows must not be fabricated.
- Model contract approval from Harsh is pending.
- Backend integration confirmation is pending.

## Important

An empty manifest or a passing software test does not establish
that real hyperspectral data has been validated.

## Final software verification — 2026-12-11

- Full test suite: 139 passed, 1 skipped, 4 subtests passed.
- Runtime: 14.94 seconds.
- Git whitespace validation: passed.
- Verified branch: khushi.

## Additional dataset access attempt

- Public Zenodo rice multispectral archive range test returned HTTP 206.
- Only 112668 bytes were received in 180 seconds before timeout.
- Measured transfer speed: approximately 625 bytes/second.
- Full download was not attempted because the measured speed is impractical.
- The archive is multispectral, not a replacement for the original 243-band hyperspectral dataset.

## Local incomplete files

- Original Dryad archive: images.zip.partial; incomplete.
- Zenodo alternate: zenodo_range_test.bin; incomplete range test.
- Neither file is extracted or used for model validation.

## Final limitation

Software tests passing confirms software behavior under the available tests.
It does not confirm real-data spectral validation, label verification,
model approval, or backend integration.
