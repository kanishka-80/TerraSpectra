# TerraSpectra — Model Stabilization & Checkpoint Loading Workflow (Day 23)

**Version:** 1.0.0 | **Date:** December 3, 2026 (Day 23) | **Author:** Harsh | **Branch:** `Harsh`

## 1. Selected Model & Configuration
- **Selected Model (Provisional):** `TerraSpectra3DCNN` (`model_type: "3dcnn"`), retained from Day 22 (`reports/ml/week4_model_decision.md`) while real scenes (`data.yaml`: `source.path: null`) and labels (`classes.yaml`: `confirmed: false`) remain pending from Khushi.
- **Configuration Hierarchy:** `ml/configs/final_model.yaml` references `ml/configs/model_config.yaml` and `ml/configs/classes.yaml`. `load_final_model_bundle()` cross-checks `num_classes` and `class_mapping` and raises `ModelConfigurationError` on mismatch.
- **Checkpoint Status:** `checkpoint.path: null` in `final_model.yaml` (no synthetic smoke checkpoint used as production weights). Expected artifact dir: `outputs/experiments/cnn3d/checkpoints/`. `save_verified_checkpoint(..., overwrite=False)` raises `FileExistsError` to protect existing checkpoints.

## 2. Initialization, Checkpoint Loading & Input/Output Contract
- **Loader Entrypoint (`ml/inference/load_model.py`):** `load_final_model_bundle()` validates YAML configs, builds `InputContractSpec` (`5D`, `C=1`, `D >= 8`, odd `9x9` spatial window, `float32`), verifies checkpoint metadata (`model_name`, `model_type`, `num_classes`, `class_mapping`, `channel_dim`, patch dimensions), loads `model_state_dict`, places the model on `cuda` or `cpu`, sets `model.eval()`, and returns `LoadedModelBundle`.
- **Input / Output:** Model-ready 5D `[B, 1, D, 9, 9]` `float32` (`adapt_4d_patch_batch_to_5d()` converts `[B, D, H, W]` batches) -> raw logits `[B, 2]` for `{0: "healthy", 1: "stressed"}` (`-1` NoData excluded prior to inference).

```python
import sys
sys.path.insert(0, ".")
from ml.inference.load_model import load_final_model_bundle

bundle = load_final_model_bundle(
    final_config_path="ml/configs/final_model.yaml",
    checkpoint_path="outputs/experiments/cnn3d/checkpoints/cnn3d_best.pt",
    device="auto",
    require_checkpoint=True,
)
```

## 3. Reproducibility Verification & Known Limitations
- **Fresh-Process Verification (`ml/tests/test_model_loading.py`):** Saved a verified checkpoint, reloaded config + `.pt` checkpoint in a fresh Python subprocess, and confirmed shape `(3, 2)` and numerical consistency (`torch.allclose` within `atol=1e-6` CPU / `1e-5` CUDA).
- **Test Suite:** `python -m unittest discover -s ml/tests -v` -> **66 passed, 0 failed, 0 skipped**.
- **Limitations:** Real hyperspectral scenes and confirmed labels remain blocked on Khushi (`confirmed: false`).
