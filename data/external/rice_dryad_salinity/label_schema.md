# Rice Dataset Label Schema

## Purpose
Define a provisional metadata contract for the Dryad rice
hyperspectral salinity experiment.

## Required observation fields
- sample_id
- source_folder_name
- observation_date (optional)
- experimental_day (1–18)
- genotype_id
- treatment (control or salinity)
- replicate_id (1–5)
- salinity_stress_label (control=0, salinity=1)
- composite_image_path
- spectral_band_directory
- label_source
- validation_status

## Label interpretation
The binary label represents the experimental salinity treatment only.
It is not a rice disease diagnosis or disease-risk label.

## Pending verification
- Actual folder naming convention
- Exact genotype identifiers
- Date-to-experimental-day mapping
- Completeness of all expected observations
- Individual wavelength-to-band mapping
- Availability of independent Na/K measurement labels

No observation records have been fabricated.
The schema must be validated against the original archive before use.
