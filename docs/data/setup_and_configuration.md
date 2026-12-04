# TerraSpectra Data Pipeline — Setup and Configuration

## Environment

The project has been developed and tested in the repository's
local virtual environment on Windows using Git Bash.

Activate the existing environment from the repository root:

```bash
source .venv/Scripts/activate
```

Set the project import path:

```bash
export PYTHONPATH=".;ml/src"
```

Run the repository test suite:

```bash
.venv/Scripts/pytest.exe ml/tests tests -q
```

Use the dependency versions and installation instructions
maintained by the project. Do not assume that a different Python
or PyTorch version is compatible without verification.

## Configuration inventory

The repository configuration files identified during the
Week 4 review include:

- `ml/configs/data.yaml`
- `ml/configs/preprocessing.yaml`
- `ml/configs/baseline.yaml`
- `ml/configs/week3_preprocessing_experiment.json`

Review the actual configuration file before running a pipeline.
Do not copy guessed values into a new production configuration.

## Configuration safety

- Keep training and inference preprocessing consistent.
- Load saved training preprocessing parameters at inference time.
- Do not fit normalization or PCA on inference scenes.
- Preserve the exact approved band order.
- Do not silently change patch dimensions, label mapping,
  tensor layout, or data type.
- Record the configuration version used for each run.
- Keep raw scenes, credentials, virtual environments, and
  large generated outputs out of Git unless explicitly approved.

## Clean-environment verification

The recorded test results in this repository were produced
inside the existing local environment. A clean environment
must be created using the team's approved dependency manifest
and supported Python version before claiming clean-install
reproducibility.

PyTorch-dependent tests require a compatible PyTorch installation.
Their skipped status must not be described as a successful
PyTorch integration test.

## PyTorch setup and verification

PyTorch is an optional dependency for the ML DataLoader integration.
The core raster and preprocessing dependencies remain in ml/requirements.txt.

For Windows CPU-only setup, install PyTorch using:
`.venv/Scripts/pip.exe install torch --index-url https://download.pytorch.org/whl/cpu`

On 2026-12-04, the local environment used Python 3.14.7 and PyTorch 2.15.0+cpu.
The full test suite reported 133 passed, 1 skipped, and 4 subtests passed.
The skipped test checks the missing-PyTorch error path and is expected when
PyTorch is installed. Both PyTorch-dependent DataLoader tests passed.

These results verify software behavior in this local environment; they do
not establish real-scene validation or model accuracy.
