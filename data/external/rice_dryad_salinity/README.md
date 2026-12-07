# Rice Hyperspectral Dataset — Dryad

## Verified source
- Title: Image dataset: Applicability of hyperspectral imaging during salinity stress in rice for tracking Na+ and K+ levels in planta
- DOI: https://doi.org/10.5061/dryad.2jm63xsrm
- Repository: Dryad
- License: CC0 1.0
- Publication date: 3 May 2022
- Original archive size: approximately 39.36 GB

## Data characteristics
- Crop: Oryza sativa L. (rice)
- Data type: hyperspectral images
- Spectral bands: 243
- Wavelength range: 550–1700 nm
- Experiment duration: 18 days
- Genotypes: 6
- Treatments: control and salinity stress
- Replicates: 5 per treatment and line

## Image organization
According to the Dryad metadata, each image folder contains 246 files:
- 0_0_0.jpg: composite image
- 1_0_0.jpg: placeholder
- 2_0_0.jpg through 244_0_0.jpg: 243 spectral bands
- info.txt: placeholder

## Scientific limitations
This dataset concerns salinity stress and Na+/K+ tracking.
It is NOT a disease classification dataset.
Do not invent disease labels or use salinity labels as disease labels.
Real-scene disease detection cannot be claimed from this dataset.

## Local files
- dataset_metadata.json: metadata retrieved from the Dryad API.
- README.md: this verified source and data record.
- Original image archive: not downloaded yet.

## Before preprocessing
Inspect the archive structure, verify wavelength ordering and image dimensions,
identify treatment/genotype labels, and document train/validation splits.
Keep original data unchanged and preserve source attribution.

## Citation
Pabuayon et al. (2022). Dryad dataset.
https://doi.org/10.5061/dryad.2jm63xsrm
