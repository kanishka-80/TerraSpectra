# Rice Hyperspectral Dataset Source Audit

Date: 10 December 2026
Owner: Khushi Tyagi

## Verified metadata

Dataset:
Image dataset: Applicability of hyperspectral imaging during
salinity stress in rice for tracking Na+ and K+ levels in planta.

Source: Dryad
DOI: 10.5061/dryad.2jm63xsrm
License: CC0-1.0
Publication date: 3 May 2022
Declared storage size: 39,356,739,539 bytes

## Spectral information

The source metadata describes:
- 243 hyperspectral image bands.
- Wavelength range: 550 nm to 1700 nm.
- Rice genotypes under salinity stress and control treatments.
- Repeated observations and replicates.

The metadata does not provide a verified per-band wavelength
array in the repository record. Exact wavelength values and
band ordering must be checked against the downloaded files.

## Dataset suitability

This is a rice salinity-stress dataset. It may support
hyperspectral crop-stress pipeline validation.

It does not establish verified disease-class labels.
It must not be represented as a rice disease dataset or
used to claim disease-detection accuracy without a separate,
verified disease-labelled dataset.

## Remaining data checks

- Confirm actual downloaded archive and extracted file paths.
- Verify raster readability and all 243 band files.
- Verify wavelength-to-band mapping.
- Inspect genotype, treatment, date and replicate labels.
- Confirm split strategy prevents leakage between related
  observations and replicates.
- Validate CRS and spatial metadata where applicable.
- Confirm that the actual files match the published metadata.

The source identifier and license are verified from the
repository's stored Dryad metadata record. Actual raster
validation is not claimed by this audit.
