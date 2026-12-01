# TerraSpectra — Week 4 Final Model Selection Decision Report (Day 22)

**Version:** 1.0.0  
**Date:** December 2, 2026 (Day 22 / Week 4 Day 1)  
**Author:** Harsh (ML Engineering Lead)  
**Collaborators:** Khushi (Data Engineering), Kanishka (Backend & API Integration), Ritvik (Frontend & Coordination)  
**Branch:** `Harsh`

---

## 1. Project Overview
TerraSpectra classifies single-date hyperspectral crop patches into crop stress states (`crop_stress_detection`). During Weeks 2 and 3, three architectures were implemented, integrated into the shared PyTorch training/evaluation pipeline, and benchmarked under identical RTX 3050 CUDA conditions:
1. **Week 2 Baseline — 3D-CNN (`TerraSpectra3DCNN`)**
2. **Week 3 Standalone Vision Transformer (`TerraSpectraViT`)**
3. **Week 3 Hybrid 3D-CNN + Vision Transformer (`TerraSpectraHybridCNNViT`)**

---

## 2. Week 3 Experiments & Artifact Audit
- **3D-CNN Baseline (`TerraSpectra3DCNN`):**
  - Config: `ml/configs/model_config.yaml` + `ml/configs/classes.yaml`
  - Checkpoint: `None` on disk (no real-data training run executed; only unit/evaluation verification)
  - Evaluation Log: `outputs/experiments/week3_comparison/3dcnn_evaluation.json`
- **Standalone ViT (`TerraSpectraViT`):**
  - Config: `ml/configs/vit.yaml` + `ml/configs/classes.yaml`
  - Checkpoint: `outputs/experiments/vit/checkpoints/vit_standalone_best.pt` (synthetic 3-epoch smoke run only, `seed=42`)
  - Training / Evaluation Logs: `outputs/experiments/vit/logs/vit_standalone/training_history.json`, `outputs/experiments/week3_comparison/vit_evaluation.json`
- **Hybrid CNN–ViT (`TerraSpectraHybridCNNViT`):**
  - Config: `ml/configs/hybrid_3dcnn_vit.yaml` + `ml/configs/model_config.yaml` + `ml/configs/vit.yaml` + `ml/configs/classes.yaml`
  - Checkpoint: `outputs/experiments/hybrid/checkpoints/hybrid_3dcnn_vit_best.pt` (synthetic 3-epoch smoke run only, `seed=42`)
  - Training / Evaluation Logs: `outputs/experiments/hybrid/logs/hybrid_3dcnn_vit/training_history.json`, `outputs/experiments/week3_comparison/hybrid_evaluation.json`

---

## 3. Dataset, Preprocessing & Cross-Branch Verification
- **Verified Facts:**
  - DataLoader tensor layout contract (`origin/khushi` @ `cc7b542`): `(torch.float32 [B, D, H, W], torch.long [B])` (`NCHW` band-first), adapted to `[B, 1, D, H, W]` via `adapt_4d_patch_batch_to_5d()`.
  - All three models were evaluated sequentially on identical held-out synthetic batches (`32` samples, `batch_size=8`, `[8, 1, 64, 9, 9]`, `seed=42`) under `eval()` and `torch.no_grad()`.
  - Backend integration target (`origin/Kanishka` @ `afb6c3e`): `backend/app/services/inference_service.py` separates model inference from `backend/app/api/v1/predictions.py`.
- **Unconfirmed Information & Data-Contract Mismatches:**
  - `origin/khushi:ml/configs/data.yaml` remains unconfirmed (`source.identifier: UNCONFIRMED`, `source.path: null`, `bands.indices: null`, `label_semantics: UNCONFIRMED`).
  - `ml/configs/classes.yaml` remains provisional (`confirmed: false`, `{0: "healthy", 1: "stressed"}`).
  - Spatial patch dimension mismatch persists: Khushi's `data.yaml` / `patch_dataset.py` default to `patch.size: 16` (even), whereas `InputContractSpec` (`ml/configs/model_config.yaml`) enforces odd windows (`9x9` / `13x13`) so the target pixel is centered.

---

## 4. Model Validation & Resource Comparison Table

> **Scientific Integrity Note:** Real dataset Accuracy, Macro-F1, Precision, Recall, and Validation Loss are marked `Not available` because confirmed real hyperspectral data and labels do not exist yet. Hardware latency and memory below are actual measurements on NVIDIA GeForce RTX 3050 Laptop GPU (`[8, 1, 64, 9, 9]`, `float32`, `seed=42`).

| Evaluation | 3D-CNN (`TerraSpectra3DCNN`) | ViT (`TerraSpectraViT`) | Hybrid (`TerraSpectraHybridCNNViT`) |
| :--- | :--- | :--- | :--- |
| **Accuracy (Real Dataset)** | Not available | Not available | Not available |
| **Macro-F1 (Real Dataset)** | Not available | Not available | Not available |
| **Precision (Real Dataset)** | Not available | Not available | Not available |
| **Recall (Real Dataset)** | Not available | Not available | Not available |
| **Validation loss (Real Dataset)** | Not available | Not available | Not available |
| **Parameters** | `24,682` (`96.41 KB`) | `271,362` (`1,060.01 KB`) | `329,710` (`1,287.93 KB`) |
| **Inference time (`batch_size=8`, CUDA)** | `2.540 ± 0.179 ms` | `4.292 ± 0.402 ms` | `8.410 ± 0.531 ms` |
| **Memory usage (Peak Allocated / Reserved)** | `11.23 MB / 24.00 MB` | `11.17 MB / 24.00 MB` | `12.40 MB / 26.00 MB` |
| **Training stability** | Verified in unit tests (not yet trained on real data) | Finite loss on 3-epoch synthetic smoke (`0.691 -> 0.692`) | Finite loss on 3-epoch synthetic smoke (`0.650 -> 0.663`) |

---

## 5. Final Model Selection Decision: Option D — Inconclusive (Retain `TerraSpectra3DCNN` Baseline)
- **Decision:** **Inconclusive comparison — retain Week 2 `TerraSpectra3DCNN` baseline** as the primary model for Week 4 stabilization (`ml/configs/final_model.yaml`).
- **Reason for Decision:**
  1. No real hyperspectral dataset or verified ground-truth label mask is available (`confirmed: false`), so predictive generalization across architectures cannot be judged fairly.
  2. Promoting `TerraSpectraViT` (11.0x more parameters) or `TerraSpectraHybridCNNViT` (13.4x more parameters) without real validation evidence violates model-selection discipline.
  3. `TerraSpectra3DCNN` has the lowest latency (`2.540 ms`), smallest storage footprint (`96.41 KB`), minimal VRAM footprint (`11.23 MB`), and full test coverage (`61/61` tests passing).
- **Selected Checkpoint Identifier:** `null` (provisional — no real-data trained checkpoint exists yet; synthetic smoke checkpoints are excluded from deployment).
- **Selected Model Configuration:** `ml/configs/final_model.yaml` referencing `ml/configs/model_config.yaml` and `ml/configs/classes.yaml`.

---

## 6. Remaining Risks & Week 4 Stabilization Priorities
- **Remaining Risks:**
  1. Blocked real-world accuracy metrics until Khushi locks dataset path, usable band indices, odd patch size (`9x9` or `13x13`), and ground-truth labels.
  2. Backend integration (`backend/app/services/inference_service.py`) must gracefully handle provisional/untrained states or real `.pt` checkpoint loading without silent shape mismatches.
- **Week 4 Stabilization Priorities (Days 23–28):**
  1. **Day 23 — Checkpoint & Model-Loading Stabilization:** Harden deterministic checkpoint save/load, metadata verification (architecture, `num_classes`, `spectral_bands`, `patch_size`), and missing/corrupt checkpoint error handling.
  2. **Day 24 — Stable Prediction Interface:** Build a clean, reusable inference wrapper (`predict_batch` / `predict_single`) aligned with Kanishka's `backend/app/services/inference_service.py` contract (`torch.inference_mode()`, CPU/CUDA fallback, NoData `-1` handling).
  3. **Days 25–28 — Real-Data Re-Evaluation (Once Unblocked) & Final Release:** Run spatially separated training/evaluation when Khushi locks the dataset, re-compare `3dcnn`, `vit`, and `hybrid`, and finalize the ML model card.
