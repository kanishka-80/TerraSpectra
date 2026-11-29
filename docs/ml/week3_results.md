# TerraSpectra — Week 3 Model Comparison, Evaluation & Results Report (Day 20)

**Version:** 1.0.0  
**Date:** November 30, 2026  
**Author:** Harsh (ML Engineering Lead)  
**Collaborator:** Khushi (ML Developer, `origin/khushi` @ `1fc85d8`)  
**Branch:** `Harsh`

---

## 1. Project & Experiment Overview
TerraSpectra evaluates three spatial-spectral neural architectures for single-date hyperspectral crop stress classification (`crop_stress_detection`):
1. **Week 2 Baseline — 3D-CNN (`TerraSpectra3DCNN`):** Volumetric 3D convolutional feature extractor (`ml/src/terraspectra_ml/models/cnn3d.py`, `ml/configs/model_config.yaml`).
2. **Week 3 Standalone Vision Transformer (`TerraSpectraViT`):** Pre-LN Transformer encoder with `[CLS]` pooling (`ml/src/terraspectra_ml/models/vit.py`, `ml/configs/vit.yaml`).
3. **Week 3 Hybrid 3D-CNN + ViT (`TerraSpectraHybridCNNViT`):** Single-pass 3D-CNN volumetric backbone feeding both global CNN features (`[B, 128]`) and spatial-spectral tokens (`[B, 25, 128]`) into `TerraSpectraViT` and `ConcatProjectionFusion` (`ml/src/terraspectra_ml/models/hybrid.py`, `ml/configs/hybrid_3dcnn_vit.yaml`).

All three architectures were evaluated sequentially on identical held-out batches in `eval()` mode under `torch.no_grad()` via `ml/scripts/evaluate.py` (`compare_models_on_loader()`), reusing `ml/src/terraspectra_ml/evaluation/metrics.py` and `reports.py`.

---

## 2. Dataset, Label & Split Status (Data Contract Audit)
- **Dataset Source (`origin/khushi:ml/configs/data.yaml` @ `1fc85d8`):** `source.identifier: UNCONFIRMED`, `source.path: null`, `bands.indices: null`, `wavelengths_nm: null`.
- **Class Mapping (`ml/configs/classes.yaml`):** Provisional binary mapping `{0: "healthy", 1: "stressed"}` (`objective: "crop_stress_detection"`, `confirmed: false`).
- **Train / Validation / Test Split & Leakage Control:** Spatially separated field/block splits (`spatial_block_split`) are configured in YAML (`ml/configs/experiment.yaml`, `ml/configs/hybrid_3dcnn_vit.yaml`) to prevent spatial autocorrelation leakage, **but no confirmed hyperspectral scene or ground-truth label mask is yet available on disk**.
- **Patch Dimension Contract Mismatch (`docs/ml/week3_data_contract_issues.md`):** Khushi's `patch_dataset.py` and `origin/khushi:ml/configs/data.yaml` default to `patch.size: 16` (even), whereas `InputContractSpec` (`ml/configs/model_config.yaml`) enforces odd center-pixel windows (`9x9` / `13x13`). No tensors were silently cropped or reshaped.

---

## 3. Preprocessing & Model Configurations
- **Evaluation Batch Contract:** `torch.float32` 4D `[B, D, H, W]` adapted via `adapt_4d_patch_batch_to_5d()` to `[B, 1, D, H, W]` (`[8, 1, 64, 9, 9]` for controlled benchmarking).
- **Hardware & Precision:** NVIDIA GeForce RTX 3050 Laptop GPU (4 GB VRAM), `float32`, `num_workers: 0`, sequential model loading with `torch.cuda.empty_cache()` between models, 3 warm-up forward passes, and 10 CUDA-synchronized timed inference passes (`seed=42`).

---

## 4. Model Comparison Table (Identical Hardware & Evaluation Conditions)

> **Important Scientific Disclosure:** Because `ml/configs/classes.yaml` is provisional (`confirmed: false`) and `data.yaml` (`source.path: null`) is unconfirmed, **real-world crop stress classification Accuracy, Macro-F1, Precision, and Recall are UNAVAILABLE**. Parameter counts, parameter storage, inference latency, peak CUDA VRAM, and pipeline metric outputs below were measured on identical synthetic software verification fixtures (`32` samples, `batch_size=8`, `[8, 1, 64, 9, 9]`, untrained `seed=42` weights) and **do not represent real hyperspectral classification accuracy**.

| Metric | 3D-CNN (`TerraSpectra3DCNN`) | ViT (`TerraSpectraViT`) | Hybrid (`TerraSpectraHybridCNNViT`) |
| :--- | :--- | :--- | :--- |
| **Real Dataset Accuracy** | `UNAVAILABLE` (blocked) | `UNAVAILABLE` (blocked) | `UNAVAILABLE` (blocked) |
| **Real Dataset Macro-F1** | `UNAVAILABLE` (blocked) | `UNAVAILABLE` (blocked) | `UNAVAILABLE` (blocked) |
| **Real Dataset Macro-Precision** | `UNAVAILABLE` (blocked) | `UNAVAILABLE` (blocked) | `UNAVAILABLE` (blocked) |
| **Real Dataset Macro-Recall** | `UNAVAILABLE` (blocked) | `UNAVAILABLE` (blocked) | `UNAVAILABLE` (blocked) |
| **Trainable Parameters** | `24,682` | `271,362` | `329,710` |
| **Parameter Storage (`float32`)** | `96.41 KB` | `1,060.01 KB` | `1,287.93 KB` |
| **Inference Time (`batch_size=8`, CUDA)** | `2.540 ± 0.179 ms` | `4.292 ± 0.402 ms` | `8.410 ± 0.531 ms` |
| **Peak CUDA Allocated Memory** | `11.23 MB` | `11.17 MB` | `12.40 MB` |
| **Peak CUDA Reserved Memory** | `24.00 MB` | `24.00 MB` | `26.00 MB` |
| **Synthetic Pipeline Accuracy (Smoke Only)** | `0.5000` | `0.5000` | `0.5000` |
| **Synthetic Pipeline Macro-F1 (Smoke Only)** | `0.3333` | `0.4667` | `0.3333` |
| **Synthetic Pipeline Confusion Matrix (`[[TN, FP], [FN, TP]]`)** | `[[16, 0], [16, 0]]` | `[[12, 4], [12, 4]]` | `[[16, 0], [16, 0]]` |

---

## 5. Confusion Matrix, Size & Runtime Observations
- **Parameter & Storage Scaling:** `TerraSpectra3DCNN` is ultra-compact (`24,682` params, `96.41 KB`). `TerraSpectraViT` (`271,362` params, `1,060.01 KB`) is ~11.0x larger, and `TerraSpectraHybridCNNViT` (`329,710` params, `1,287.93 KB`) adds ~58.3K parameters (`227.9 KB`) over standalone ViT for the 3D-CNN backbone and `ConcatProjectionFusion` layer.
- **Latency & VRAM Efficiency on RTX 3050 (4 GB VRAM):** All three models execute in `< 9 ms` per `batch_size=8` forward pass on CUDA (`2.540 ms` for 3D-CNN, `4.292 ms` for ViT, `8.410 ms` for Hybrid) and consume only `11.17–12.40 MB` peak allocated VRAM (`24.00–26.00 MB` reserved, < 0.7% of the 4 GB VRAM budget).
- **Confusion Matrix & Pipeline Verification:** `compute_classification_metrics()` and `export_evaluation_report()` generated complete per-class precision/recall reports and `2x2` confusion matrices under `outputs/experiments/week3_comparison/` (`3dcnn_evaluation.{json,md}`, `vit_evaluation.{json,md}`, `hybrid_evaluation.{json,md}`, `comparison_summary.json`). On untrained `seed=42` weights, predictions collapse toward majority/initial logits (`0.5000` random-chance baseline accuracy), confirming that metric calculation, zero-division handling, and imbalance diagnostics operate cleanly without fabricating scores.

---

## 6. Limitations, Leakage Controls & Recommended Next Steps
- **Limitations:**
  1. Real hyperspectral scene path (`data.yaml`), spectral band indices, odd spatial patch size alignment (`9x9` or `13x13` vs. `16x16`), and ground-truth labels (`classes.yaml`: `confirmed: false`) remain pending from Khushi.
  2. Task scope is single-date crop stress classification (`crop_stress_detection`), not multi-date temporal disease progression or pathogen-specific diagnosis.
- **Recommended Next Steps (Week 4):**
  1. Lock the dataset path, valid spectral band count $D$, odd patch size (`9x9` or `13x13`), and verified label mapping with Khushi.
  2. Run spatially separated (`spatial_block_split`) training across `3dcnn`, `vit`, and `hybrid` using identical seeds and preprocessing, then re-run `compare_models_on_loader()` on the held-out spatial test split to populate real classification accuracy and Macro-F1 metrics.
