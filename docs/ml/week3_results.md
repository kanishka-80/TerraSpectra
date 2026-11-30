# TerraSpectra — Week 3 Model Comparison, Evaluation & Handoff Report (Days 20–21)

**Version:** 1.1.0  
**Date:** December 1, 2026  
**Author:** Harsh (ML Engineering Lead)  
**Collaborators:** Khushi (ML Developer — Data Pipeline), Kanishka (Project Lead — Application Integration)  
**Branch:** `Harsh`

---

## 1. Week 3 Objective
Implement, integrate, benchmark, and stabilize three spatial-spectral architectures for single-date hyperspectral crop stress classification (`crop_stress_detection`), compare them fairly under identical evaluation conditions, and deliver a reproducible ML handoff (`docs/ml/inference_contract.md`) without fabricating unverified accuracy claims.

---

## 2. Evaluated Model Architectures & Configurations
1. **Week 2 Baseline — 3D-CNN (`TerraSpectra3DCNN`):** Volumetric 3D convolutional extractor (`ml/src/terraspectra_ml/models/cnn3d.py`, `ml/configs/model_config.yaml`).
2. **Week 3 Standalone Vision Transformer (`TerraSpectraViT`):** Pre-LN Transformer encoder (`embed_dim=128`, `num_heads=4`, `num_layers=2`, `mlp_ratio=2.0`, `[CLS]` pooling) (`ml/src/terraspectra_ml/models/vit.py`, `ml/configs/vit.yaml`).
3. **Week 3 Hybrid 3D-CNN + ViT (`TerraSpectraHybridCNNViT`):** Single-pass 3D-CNN volumetric backbone feeding both global CNN features (`[B, 128]`) and spatial-spectral tokens (`[B, 25, 128]`) into `TerraSpectraViT` and `ConcatProjectionFusion` (`ml/src/terraspectra_ml/models/hybrid.py`, `ml/configs/hybrid_3dcnn_vit.yaml`).

---

## 3. Training, Evaluation Setup & Data Split Status
- **Shared Training & Evaluation Infrastructure:** All three models run through `ml/src/terraspectra_ml/training/train.py` (`model_type` in `{"3dcnn", "vit", "hybrid"}`) and `ml/scripts/evaluate.py` (`compare_models_on_loader()`), reusing `ml/src/terraspectra_ml/evaluation/metrics.py` and `reports.py`.
- **Evaluation Protocol:** Sequential GPU evaluation (`eval()` mode, `torch.no_grad()`, `torch.cuda.empty_cache()` between models) on identical held-out batches (`32` samples, `batch_size=8`, `[8, 1, 64, 9, 9]`, `seed=42`) on NVIDIA GeForce RTX 3050 Laptop GPU (`PyTorch 2.6.0+cu124`, `Python 3.11.9`).
- **Train / Validation / Test Split & Leakage Controls:** Spatially separated block splitting (`spatial_block_split`) and training-split-only normalization are configured in YAML, **but real hyperspectral scenes (`source.path: null`) and verified labels (`confirmed: false`) are not yet available on disk**.

---

## 4. Model Comparison Table (Identical Hardware & Evaluation Conditions)

> **Important Scientific Disclosure:** Because `ml/configs/classes.yaml` is provisional (`confirmed: false`) and `ml/configs/data.yaml` (`source.path: null`) is unconfirmed, **real-world crop stress classification Accuracy, Macro-F1, Per-Class Precision, and Per-Class Recall are UNAVAILABLE**. Parameter counts, parameter storage, inference latency, peak CUDA VRAM, and pipeline metric outputs below were measured on identical synthetic software verification fixtures (`32` samples, `batch_size=8`, `[8, 1, 64, 9, 9]`, untrained `seed=42` weights) and **do not represent real hyperspectral classification accuracy**.

| Metric | 3D-CNN (`TerraSpectra3DCNN`) | ViT (`TerraSpectraViT`) | Hybrid (`TerraSpectraHybridCNNViT`) |
| :--- | :--- | :--- | :--- |
| **Real Dataset Accuracy** | `UNAVAILABLE` (blocked) | `UNAVAILABLE` (blocked) | `UNAVAILABLE` (blocked) |
| **Real Dataset Macro-F1** | `UNAVAILABLE` (blocked) | `UNAVAILABLE` (blocked) | `UNAVAILABLE` (blocked) |
| **Real Dataset Per-Class Precision** | `UNAVAILABLE` (blocked) | `UNAVAILABLE` (blocked) | `UNAVAILABLE` (blocked) |
| **Real Dataset Per-Class Recall** | `UNAVAILABLE` (blocked) | `UNAVAILABLE` (blocked) | `UNAVAILABLE` (blocked) |
| **Trainable Parameters** | `24,682` | `271,362` | `329,710` |
| **Parameter Storage (`float32`)** | `96.41 KB` | `1,060.01 KB` | `1,287.93 KB` |
| **Inference Time (`batch_size=8`, CUDA)** | `2.540 ± 0.179 ms` | `4.292 ± 0.402 ms` | `8.410 ± 0.531 ms` |
| **Peak CUDA Allocated Memory** | `11.23 MB` | `11.17 MB` | `12.40 MB` |
| **Peak CUDA Reserved Memory** | `24.00 MB` | `24.00 MB` | `26.00 MB` |
| **Synthetic Pipeline Accuracy (Smoke Only)** | `0.5000` | `0.5000` | `0.5000` |
| **Synthetic Pipeline Macro-F1 (Smoke Only)** | `0.3333` | `0.4667` | `0.3333` |
| **Synthetic Pipeline Confusion Matrix (`[[TN, FP], [FN, TP]]`)** | `[[16, 0], [16, 0]]` | `[[12, 4], [12, 4]]` | `[[16, 0], [16, 0]]` |

---

## 5. Size, Runtime, Test Coverage & Failed Experiments
- **Model Size & Runtime Comparison:** `TerraSpectra3DCNN` is ~11.0x smaller than `TerraSpectraViT` and ~13.4x smaller than `TerraSpectraHybridCNNViT`, running in `2.540 ms` per `batch_size=8` forward pass vs. `4.292 ms` (ViT) and `8.410 ms` (Hybrid). All three fit comfortably within 4 GB VRAM (`11.17–12.40 MB` peak allocated; `32.32 MB` peak allocated during 3-epoch hybrid training).
- **Clean-Environment Test Suite Verification:** `python -m unittest discover -s ml/tests -v` executed **61 unit and integration tests** (`0` failures, `0` errors, `0` skipped) in `18.314s` (`OK`).
- **Failed / Blocked Experiments & Catch-Logs:**
  - Direct adaptation of `16x16` patches from Khushi's default `patch_dataset.py` failed strict input validation (`InputContractError: Spatial patch dimensions (H=16, W=16) must be odd so the target pixel is centered`), confirming the contract guardrail works without silently cropping patches.
  - CLI evaluation on real data (`ml/scripts/evaluate.py`) intentionally raises an explicit `RuntimeError` blocker while `confirmed: false` in `ml/configs/classes.yaml`.

---

## 6. Candidate Selection Decision (Inconclusive Comparison -> Retain 3D-CNN Baseline)
- **Decision:** Week 3 architectural comparison is **inconclusive** on predictive accuracy due to missing confirmed real-world hyperspectral data and ground-truth labels.
- **Handoff Candidate:** **Retain Week 2 `TerraSpectra3DCNN` baseline** as the default model in `docs/ml/inference_contract.md`, while keeping `TerraSpectraViT` and `TerraSpectraHybridCNNViT` ready for Week 4 head-to-head training once real labels are locked.

---

## 7. Data-Contract Status & Questions for Khushi (Data Engineering)
- **Confirmed Data Contract Details:**
  - `make_dataloader()` emits `(torch.float32 [B, D, H, W], torch.long [B])` (`NCHW` band-first), adapted cleanly to `[B, 1, D, H, W]` via `adapt_4d_patch_batch_to_5d()`.
  - `NoData` / masked background ID is `-1` (`ml/configs/classes.yaml`).
- **Unconfirmed Assumptions, Mismatches & Questions for Khushi:**
  1. **Dataset Source & Version:** What is the exact confirmed hyperspectral scene file path, sensor source, and acquisition date (`ml/configs/data.yaml`: `source.identifier` and `source.path`)?
  2. **Spectral Band Indices & Count ($D$):** Which exact band indices remain after water-absorption/bad-band removal, and what is the locked spectral depth $D$ (`bands.indices`, `wavelengths_nm`)?
  3. **Odd Spatial Patch Size Alignment:** `origin/khushi:ml/configs/data.yaml` and `patch_dataset.py` default to `patch.size = 16` (even), whereas `InputContractSpec` enforces odd windows (`9x9` in `model_config.yaml` or `13x13` in local `data.yaml`) for target-pixel centering. Can we lock a single odd `patch.size` (e.g., `9` or `13`) across `data.yaml` and `patch_dataset.py`?
  4. **Class Mapping & Label Quality:** Are the ground-truth labels binary crop stress (`{0: "healthy", 1: "stressed"}`) or multi-class stress categories, and how were ground-truth polygons validated (`classes.yaml`: `confirmed: true`)?
  5. **Spatial Train / Validation / Test Separation:** How are spatially disjoint field blocks or polygon splits persisted (`spatial_block_split`) so held-out test patches have zero spatial overlap with training patches?
  6. **Normalization Statistics:** Will training-split-only per-band mean/std statistics be exported alongside the processed split so inference uses identical preprocessing?

---

## 8. Week 4 Priorities (Documented Only — Not Started Today)
1. **[P0 — Critical] Resolve Data-Contract Mismatches & Lock Dataset (`Khushi` + `Harsh`):** Align odd patch size (`9x9` or `13x13`), lock usable spectral depth $D$, confirm `ml/configs/classes.yaml` (`confirmed: true`), and verify spatially disjoint `train`/`val`/`test` splits.
2. **[P1 — High] Train & Compare All Three Models on Real Spatially Split Data (`Harsh`):** Train `TerraSpectra3DCNN`, `TerraSpectraViT`, and `TerraSpectraHybridCNNViT` using identical seeds, preprocessing, and spatial splits, then run `compare_models_on_loader()` on the held-out test split to populate real Accuracy, Macro-F1, Per-Class Precision/Recall, and Confusion Matrices.
3. **[P1 — High] Checkpoint & Model-Loading Stabilization (`Harsh`):** Export verified `.pt` checkpoints for the winning model and validate end-to-end loading against `docs/ml/inference_contract.md`.
4. **[P2 — Medium] Application Integration Support (`Harsh` + `Kanishka`):** Support Kanishka in integrating the verified model inference wrapper (`torch.inference_mode()`, CPU/CUDA fallback, NoData `-1` masking) into the TerraSpectra backend/service layer.
