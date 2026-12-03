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
