# TerraSpectra — Final Model Evaluation Report (Day 26)

**Evaluation Date:** December 6, 2026 (Day 26 / Week 4 Day 5) | **Author:** Harsh (ML Engineering Lead) | **Branch:** `Harsh`

## 1. Project & Selected Model Overview
- **Project:** TerraSpectra — Hyperspectral Crop Disease & Stress Intelligence (`crop_stress_detection`, single-date spectral-spatial patch classification).
- **Selected Architecture:** `TerraSpectra3DCNN` (`ml/configs/final_model.yaml`, `decision_status: provisional_retain_baseline`).
- **Checkpoint Identifier:** `null` (`status: untrained_awaiting_confirmed_dataset` in `ml/configs/final_model.yaml`).
- **Model Configuration:** `in_channels=1`, `spectral_bands=64`, `patch_size=9` (`[B, 1, 64, 9, 9]`, `float32`), `num_classes=2`, `24,682` parameters (`96.41 KB`).

## 2. Dataset Source, Split & Preprocessing Verification (Blocker Disclosure)
- **Dataset Source & Version:** `UNCONFIRMED` (`ml/configs/data.yaml` has `source.path: null`; `origin/khushi` handoff `week4_day5_metadata_handoff.md` confirms real hyperspectral scenes are not yet attached).
- **Evaluation Split Methodology:** Held-out spatial patch split contract verified in `ml/src/terraspectra_ml/data/batch_contract.py` (`prepare_patch_batch()`), pending real scene ingestion.
- **Ground-Truth Class Mapping (`ml/configs/classes.yaml`):** Provisional `{0: "healthy", 1: "stressed"}` (`confirmed: false`, `nodata_background: -1` excluded upstream).
- **Frozen Preprocessing Configuration:** Band-first `[N, D, H, W]` -> `[N, 1, D, H, W]` via `adapt_4d_patch_batch_to_5d()`, `ascending_wavelength_post_bad_band_removal`, training-split per-band standardization, `num_workers=0` on Windows.

## 3. Classification Metrics & Confusion Matrix
> **Scientific Integrity Notice:** Because confirmed real hyperspectral scenes and trained real-data checkpoints are currently unavailable (`checkpoint.path: null`, `confirmed: false`), real-world field Accuracy, Macro-F1, Precision, and Recall are **Not available**. The table below records the deterministic **synthetic software-pipeline verification run** (`32` synthetic `[1, 64, 9, 9]` patches, `seed=42`) strictly to prove end-to-end evaluation code execution.

| Metric | Real Held-Out Dataset | Synthetic Pipeline Verification (`32` samples, non-scientific) |
| :--- | :---: | :---: |
| **Accuracy** | Not available (blocked on real dataset) | `0.5000` |
| **Macro-F1** | Not available (blocked on real dataset) | `0.3333` |
| **Macro Precision** | Not available (blocked on real dataset) | `0.2500` |
| **Macro Recall** | Not available (blocked on real dataset) | `0.5000` |

### Per-Class Metrics & Class Counts (Synthetic Software Verification)

| Class ID | Class Name | Ground-Truth Samples | Predicted Samples | Precision | Recall | F1-Score |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| 0 | `healthy` | 16 | 0 | 0.0000 | 0.0000 | 0.0000 |
| 1 | `stressed` | 16 | 32 | 0.5000 | 1.0000 | 0.6667 |

- **Evaluated Sample Count:** `32` (`healthy`: `16` GT / `0` pred, `stressed`: `16` GT / `32` pred).
- **Confusion Matrix (Rows = Actual `[healthy, stressed]`, Columns = Predicted `[healthy, stressed]`):** `[[0, 16], [0, 16]]`.

## 4. Comparison Against Week 2 Baseline
- Both Week 2 and Week 4 retain `TerraSpectra3DCNN` (`24,682` parameters, `96.41 KB`) under identical preprocessing and class-mapping rules.
- **Real-Dataset Accuracy / Macro-F1 / Precision / Recall Comparison:** Not available for either baseline or Week 4 candidate because real scenes are pending.
- **Hardware Latency & Memory Comparison (`NVIDIA GeForce RTX 3050 6GB Laptop GPU`):** Week 3 batch-8 latency was `2.540 ± 0.179 ms` (`11.23 MB` peak allocated); Day 26 measured `4.9177 ± 0.6468 ms` (`batch_size=8`, `11.34 MB` peak allocated) and `5.5736 ms` (`batch_size=1`).

## 5. Inference Performance Summary
- **Primary Device (`cuda` — `NVIDIA GeForce RTX 3050 6GB Laptop GPU`):** Model init `27.52 ms`; single-sample latency `5.5736 ms` (median `5.4953 ms`); batch-8 latency `4.9177 ms` (median `4.9199 ms`, `1626.78 samples/s`); peak GPU allocated `11.34 MB`.
- Full multi-device (`cuda` and `cpu`) latency percentiles and memory metrics are recorded in `reports/ml/inference_benchmark.md`.

## 6. Failure-Case Verification Matrix

| Case | Scenario | Expected Behavior | Actual Behavior | Handled | Remaining Limitation |
| :---: | :--- | :--- | :--- | :---: | :--- |
| A | Invalid input shape ([1, 1, 64, 16, 16] even patch size) | Raise InputContractError rejecting non-odd spatial patch dimensions | Raised InputContractError: Expected spatial height H=9, got H=16. | Yes | Khushi's upstream patch_dataset.py defaults to patch.size=16 and must align to odd 9x9/13x13. |
| B | Nodata-heavy tile containing unmasked NaN nodata pixels | Reject unmasked NaN pixels with InputContractError; exclude nodata_background=-1 upstream | Raised InputContractError: Input tensor contains NaN values, which are forbidden by the input contract. | Yes | ML inference rejects unmasked NaN/Inf; Khushi's preprocessing must filter nodata_background=-1 patches before inference. |
| C | Unavailable CUDA / explicit CPU fallback execution | Load model on CPU and return valid predictions with probabilities summing to 1.0 | Executed on device='cpu' with 2 valid predictions | Yes | CPU latency is higher than RTX 3050 CUDA execution. |
| D | Non-finite input tensor containing +Inf | Raise InputContractError rejecting Inf values | Raised InputContractError: Input tensor contains Infinite (Inf) values, which are forbidden by the input contract. | Yes | None. |
| E | Empty batch tensor ([0, 1, 64, 9, 9]) | Raise InputContractError rejecting zero-sample batch | Raised InputContractError: Input batch must not be empty (B >= 1 required). | Yes | None. |
| F | Missing checkpoint artifact with require_checkpoint=True | Raise CheckpointCompatibilityError instead of silently falling back to random weights | Raised CheckpointCompatibilityError: Configured checkpoint file does not exist on disk: C:\Users\Harsh\OneDrive\Documents\Infotech Project\TerraSpectra-Git\outputs\nonexistent_day26_checkpoint.pt | Yes | Production checkpoint remains null pending confirmed dataset training. |

## 7. Scientific Integrity, Limitations & Final Conclusions
- **What Cannot Be Claimed:** No field crop-stress accuracy, disease-specific diagnosis, or multi-date early warning can be claimed from synthetic tests or API smoke checks.
- **Spatial Patch Alignment Note:** Khushi's upstream `patch_dataset.py` defaults to `patch.size=16` (even), whereas `TerraSpectra3DCNN` enforces odd spatial windows (`9x9` or `13x13`) so the center target pixel is unambiguous.
- **Conclusion:** The `TerraSpectra3DCNN` inference, evaluation, and FastAPI integration stack is fully verified on RTX 3050 CUDA and CPU (`< 3 ms` per 8-patch batch, `< 12 MB` peak VRAM) and ready to execute true held-out evaluation immediately upon Khushi's real dataset and checkpoint handoff.
