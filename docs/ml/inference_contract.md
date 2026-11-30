# TerraSpectra — ML Model Inference Contract & Developer Handoff (Day 21)

**Version:** 1.0.0  
**Date:** December 1, 2026  
**Prepared By:** Harsh (ML Engineering Lead)  
**Recipient:** Kanishka (Project Lead / Application Integration)  
**Branch:** `Harsh`

---

## A. Model Information & Candidate Selection Decision
- **Selected Default Candidate:** `TerraSpectra3DCNN` (Week 2 3D-CNN Baseline)
- **Alternative Integrated Candidates (Ready for Week 4 Real-Data Comparison):**
  - `TerraSpectraViT` (Standalone Vision Transformer)
  - `TerraSpectraHybridCNNViT` (Hybrid 3D-CNN + Vision Transformer)
- **Selection Reason:** Week 3 model comparison is **inconclusive** for real-world accuracy because real hyperspectral scenes (`ml/configs/data.yaml`: `source.path: null`) and verified ground-truth labels (`ml/configs/classes.yaml`: `confirmed: false`) are still pending from Data Engineering (Khushi). Per project model-selection rules, synthetic verification scores are never used to promote larger architectures; therefore, the lightweight, thoroughly verified `TerraSpectra3DCNN` baseline (`24,682` parameters, `96.41 KB`, `2.540 ms` inference on RTX 3050 CUDA) is retained as the default integration baseline.
- **Known Limitations:**
  - **No Verified Production Weights Yet:** Checkpoints under `outputs/experiments/` were produced solely during synthetic software smoke tests (`seed=42`) and must **not** be deployed for real crop diagnosis.
  - **Task Scope:** Single-date spectral-spatial crop stress classification (`crop_stress_detection`), not multi-date temporal forecasting or pathogen-specific disease diagnosis.

---

## B. Model-Loading Requirements
- **Verified Environment:** Python `3.11.9`, PyTorch `2.6.0+cu124` (CPU fallback supported via `resolve_target_device("auto")`), `PyYAML`, `NumPy`.
- **Model Class & Import Path:**
  - Default Baseline: `from terraspectra_ml.models.cnn3d import TerraSpectra3DCNN` (`ml/src/terraspectra_ml/models/cnn3d.py`)
  - Hybrid Alternative: `from terraspectra_ml.models.hybrid import TerraSpectraHybridCNNViT` (`ml/src/terraspectra_ml/models/hybrid.py`)
  - Input Contract Helpers: `from terraspectra_ml.models.input_contract import adapt_4d_patch_batch_to_5d, resolve_target_device`
- **Configuration File Locations:**
  - 3D-CNN Baseline Config: `ml/configs/model_config.yaml`
  - Class Mapping Config: `ml/configs/classes.yaml`
  - Hybrid Config (optional): `ml/configs/hybrid_3dcnn_vit.yaml` + `ml/configs/vit.yaml`
- **Checkpoint Location & Loading Procedure:**
  - When real-data training completes in Week 4, checkpoints are saved in `.pt` format and restored via `from terraspectra_ml.training.train import load_checkpoint` (`load_checkpoint(ckpt_path, model=model, map_location=device)`).
- **Device Requirements:** Runs on CUDA (`NVIDIA GeForce RTX 3050`, `< 15 MB` peak allocated VRAM at `batch_size=8`) or CPU automatically.

---

## C. Input Schema (Verified Tensor Contract)
- **Data Type:** `torch.float32`, finite values only (`NaN` and `Inf` raise `InputContractError`).
- **5D Model Input Tensor Shape:** `[B, C, D, H, W]` where:
  - `B`: Batch size (`B >= 1`, recommended `B <= 16` on 4 GB VRAM GPUs).
  - `C`: Volumetric channel dimension, strictly `1`.
  - `D`: Spectral band depth (`D >= 8`; benchmarked at `D = 64`; final band count pending Khushi confirmation).
  - `H, W`: Spatial patch dimensions — must be **odd** integers (`H == W`, `H % 2 == 1`) so the target agricultural pixel is centered (`9x9` default in `ml/configs/model_config.yaml`; `13x13` supported when `InputContractSpec` is configured).
- **4D DataLoader Adapter:** Batches emitted by Khushi's `make_dataloader()` have shape `[B, D, H, W]` (`NCHW` band-first) and must be converted via `adapt_4d_patch_batch_to_5d(patches_4d)` before calling `model(cubes_5d)`.
- **Normalization Requirements:** Must use training-split-only per-band standardization/normalization fitted identically to the checkpoint's training run (`fit_band_normalizer` in `ml/src/terraspectra_ml/data/`).

---

## D. Output Schema
- **Model Forward Output:** Raw unnormalized logits tensor of shape `[B, num_classes]` (`torch.float32`), where `num_classes = 2` under current `ml/configs/classes.yaml`.
- **Provisional Class Mapping (`ml/configs/classes.yaml`, `confirmed: false`):**
  - `0`: `"healthy"` (`is_alert_class: false`)
  - `1`: `"stressed"` (`is_alert_class: true`)
  - `-1`: `"unclassified_nodata"` (masked/cloud/NoData background bypassed prior to model inference)
- **Prediction & Post-Processing Procedure:** Apply `probs = torch.softmax(logits, dim=-1)` and `pred_ids = torch.argmax(probs, dim=-1)` outside the model forward pass during inference.

---

## E. Verified Working Python Inference Example
```python
import sys
from pathlib import Path
import torch

sys.path.insert(0, "ml/src")

from terraspectra_ml.models.cnn3d import TerraSpectra3DCNN
from terraspectra_ml.models.input_contract import (
    adapt_4d_patch_batch_to_5d,
    resolve_target_device,
)
from terraspectra_ml.training.train import load_checkpoint

# 1. Select device (CUDA if available, otherwise CPU fallback)
device = torch.device(resolve_target_device("auto"))

# 2. Initialize model from repository YAML configs
model = TerraSpectra3DCNN.from_configs(
    model_config_path="ml/configs/model_config.yaml",
    classes_config_path="ml/configs/classes.yaml",
).to(device)

# 3. Optional: Load trained checkpoint once Week 4 real-data checkpoint is available
ckpt_path = Path("outputs/experiments/cnn3d/checkpoints/cnn3d_best.pt")
if ckpt_path.exists():
    load_checkpoint(ckpt_path, model=model, map_location=device)

model.eval()

# 4. Prepare input batch: 4D DataLoader batch [B, D, H, W] -> 5D [B, 1, D, H, W]
patches_4d = torch.randn((2, 64, 9, 9), dtype=torch.float32)
cubes_5d = adapt_4d_patch_batch_to_5d(patches_4d).to(device)

# 5. Run inference without gradient tracking
with torch.inference_mode():
    logits = model(cubes_5d)                # [2, 2] raw logits
    probabilities = torch.softmax(logits, dim=-1)
    predicted_ids = torch.argmax(probabilities, dim=-1)

class_names = {0: "healthy", 1: "stressed"}
predictions = [class_names[int(idx)] for idx in predicted_ids.cpu()]
print("Logits shape:", tuple(logits.shape), "Predictions:", predictions)
```

---

## F. Inference Constraints & Operational Guardrails
- **Odd Spatial Window Enforcement:** Even spatial sizes (such as `16x16`) raise `InputContractError` because target-pixel centering requires odd `H` and `W`.
- **Sequential Model Execution on 4 GB VRAM:** Do not load multiple architectures onto the GPU simultaneously; call `model.to("cpu")` and `torch.cuda.empty_cache()` when switching models.
- **Windows DataLoader Rule:** Always pass `num_workers=0` on Windows 11.
- **NoData & NaN Guardrail:** Filter or mask `-1` / `NaN` pixels before model inference; non-finite tensors are rejected immediately by `validate_model_input()`.
