# TerraSpectra — Clean Prediction Interface Documentation (Day 24)

**Version:** 1.0.0 | **Date:** December 4, 2026 (Day 24 / Week 4 Day 3) | **Author:** Harsh | **Branch:** `Harsh`

## 1. Selected Model & Loader Dependency
- **Selected Model (Provisional):** `TerraSpectra3DCNN` (`model_type: "3dcnn"`), loaded via `ml/inference/load_model.py` (`load_final_model_bundle()`) from `ml/configs/final_model.yaml`.
- **Entrypoints (`ml/inference/predict.py` & `ml/inference/schemas.py`):** `predict_batch()` and `predict_single()`, returning structured `BatchPredictionResponse` and `SamplePrediction` objects (with `.to_dict()` serialization).

## 2. Expected Input Tensor & Validation Rules
- **Input Tensor:** Model-ready 5D `torch.Tensor` with shape `[B, 1, D, 9, 9]`, `dtype=torch.float32`, `B >= 1`, `C == 1`, `D >= 8`, odd spatial dimensions (`9x9`), and finite values only (`NaN`/`Inf` rejected).
- **Preprocessing Separation:** Khushi's data pipeline owns band selection, band ordering, normalization, and patch extraction (`adapt_4d_patch_batch_to_5d()` converts `[B, D, H, W]` batches). `predict_batch()` never re-normalizes, reorders bands, resizes, or silently reshapes invalid inputs.

## 3. Device Selection, Output Schema & Class Mapping
- **Device & Execution:** Aligns model and input on `cuda` (`NVIDIA GeForce RTX 3050`) or `cpu` fallback, enforces `model.eval()`, and runs strictly inside `torch.inference_mode()`.
- **Logits vs. Probabilities:** `TerraSpectra3DCNN` outputs raw logits `[B, 2]`. `predict_batch()` preserves raw `logits` and applies `torch.softmax(..., dim=-1)` for mutually exclusive multiclass `probabilities` and `confidence`.
- **Provisional Class Mapping (`confirmed: false`):** `{0: "healthy", 1: "stressed"}` (`nodata_class_id: -1` excluded prior to inference). Represents crop stress state only—not specific pathogen diagnosis.

```python
import sys
import torch
sys.path.insert(0, ".")
from ml.inference import load_final_model_bundle, predict_batch

bundle = load_final_model_bundle(device="auto", require_checkpoint=False)
sample_batch = torch.randn((2, 1, 64, 9, 9), dtype=torch.float32)
response = predict_batch(sample_batch, bundle)
print(response.to_dict())
```

## 4. Error Handling, Repeatability & Known Limitations
- **Exceptions:** Raises `InputContractError` (bad rank, channels, spatial size, dtype, `NaN`/`Inf`, or empty batch), `ModelConfigurationError` (missing/incomplete class mapping), or `PredictionError` (`None` model, invalid output shape, or non-finite logits).
- **Repeatability & Test Suite:** Software repeatability verified in `ml/tests/test_prediction.py` (`atol=1e-6` on CPU). Full suite: `python -m unittest discover -s ml/tests -v` -> **71 passed, 0 failed, 0 skipped**.
- **Known Limitations:** Real hyperspectral scenes and confirmed labels remain pending from Khushi (`confirmed: false`, `checkpoint.path: null`).
