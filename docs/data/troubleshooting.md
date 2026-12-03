# TerraSpectra Data Pipeline Troubleshooting

## Import errors

From the repository root, activate the project environment and set:

```bash
source .venv/Scripts/activate
export PYTHONPATH=".;ml/src"
```

Run commands from the repository root unless a script explicitly
documents another working directory.

## Test collection or missing dependencies

Check that the project's virtual environment is active and that
the test runner is installed.

PyTorch-dependent tests may be skipped when PyTorch is unavailable.
A skipped test is not a passing integration test. Use the team's
approved Python and PyTorch versions before rerunning those tests.

## Invalid patch indices

Check that indices:
- Are one-dimensional
- Use an integer type
- Are not empty
- Refer to existing dataset entries

## Non-finite patch values

Inspect the source data, NoData representation, masking, and
preprocessing outputs. Do not silently replace invalid values
without a documented policy.

## Missing or unsupported raster metadata

Verify that the source raster is readable and that required band,
CRS, transform, and dimension metadata are present. Use an approved
source scene to verify the actual behavior.

## Geospatial mismatch

Check source CRS, affine transform, tile bounds, and source-scene
identity. Do not assume that matching array dimensions imply
matching geographic alignment.

## Inference output differs from training

Verify the approved band order and load the saved training
preprocessing parameters. Do not refit normalization or PCA on
the incoming inference scene.

## Missing sample data

The repository currently has no approved real demonstration sample.
Follow `data/samples/README.md` before adding data. Verify license
and provenance, and do not commit large raw scenes without approval.

## Contract mismatch

Stop and request confirmation:
- Harsh owns model input requirements.
- Kanishka owns backend/API request and response requirements.

Do not fix a mismatch by undocumented reshaping, band reordering,
or guessed field names.
