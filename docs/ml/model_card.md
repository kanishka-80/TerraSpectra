# TerraSpectra Model Card - TerraSpectra3DCNN

## 1. Model Overview
- **Project Name:** TerraSpectra - Hyperspectral Crop Disease & Stress Intelligence
- **Selected Model Architecture:** TerraSpectra3DCNN (model_type: 3dcnn, class path terraspectra_ml.models.cnn3d.TerraSpectra3DCNN)
- **Decision Status:** provisional_retain_baseline (selection_outcome: inconclusive_pending_confirmed_dataset, decision date 2026-12-02)
- **Intended Task:** Multi-class pixel-centered spectral-spatial patch classification for crop physiological stress screening (objective: crop_stress_detection).
- **Model Version / Checkpoint Identifier:** checkpoint.identifier: null; checkpoint.path: null (status: untrained_awaiting_confirmed_dataset). Expected artifact location once real training completes: outputs/experiments/cnn3d/checkpoints/ (stored outside Git).

## 2. Intended Use
- **Primary Intended Use:** Screening narrowband hyperspectral image patches [B, 1, D, H, W] to distinguish healthy vegetation reflectance patterns from physiological stress indicators (subtle red-edge shift or water-absorption anomalies).
- **Crop-Stress Screening vs. Confirmed Disease Diagnosis:** Configured strictly for spectral-spatial crop stress screening (healthy vs. stressed). Does NOT perform pathogen-level or confirmed disease diagnosis, which requires laboratory assays and pathogen-verified ground truth.
- **Out-of-Scope Uses:** Autonomous pesticide/fertilizer application without human agronomic review, multi-date disease forecasting from single-date imagery, and uncalibrated RGB or 3-band multispectral imagery.

## 3. Training Data and Labels
- **Dataset Source & Version:** ml/configs/data.yaml has dataset.name: null, ground_truth_path: null, crs_expected: null, total_raw_bands: null, selected_bands_count: null. Upstream origin/khushi (5cd265f) registered metadata placeholders under data/external/rice_blast_hyperspectral/, while ml/configs/data.yaml remains UNCONFIRMED (source.path: null).
- **Verified Class Definitions (ml/configs/classes.yaml, confirmed: false):** 0 = healthy (is_alert_class: false); 1 = stressed (is_alert_class: true); -1 = nodata_class_id (excluded prior to inference).
- **Training Split Policy:** Spatially disjoint scene/block splitting with num_workers: 0 (Windows 11 safety constraint) and seed: 42. No real held-out evaluation split has been executed yet.
- **Preprocessing Configuration (ml/configs/data.yaml & ml/configs/final_model.yaml):** Spectral domain 400.0-2500.0 nm (ascending_wavelength_post_bad_band_removal) with water-absorption bands [1350.0, 1420.0] nm and [1800.0, 1950.0] nm removed; odd spatial patch size 9x9; training-split per-band standardization; 4D NCHW [B, D, H, W] converted via adapt_4d_patch_batch_to_5d() to 5D NCDHW [B, 1, D, H, W] float32.

## 4. Model Architecture (ml/configs/model_config.yaml & ml/configs/final_model.yaml)
- **Selected Architecture:** TerraSpectra3DCNN (24,682 trainable parameters; 96.41 KB FP32 parameter footprint).
- **3D Convolutional Backbone (3 blocks, GELU, BatchNorm3d, Dropout3d(0.1)):** conv_block_1 (1->8, kernel [7,3,3], stride [2,1,1], padding [3,1,1]); conv_block_2 (8->16, kernel [5,3,3], stride [2,1,1], padding [2,1,1]); conv_block_3 (16->32, kernel [3,3,3], stride [1,1,1], padding [1,0,0]).
- **Pooling & Classification Head:** AdaptiveAvgPool3d([1,1,1]) -> Flatten (32-dim) -> Linear(32, 128) -> Dropout(0.2) -> Linear(128, num_classes).
- **Input & Output Contract:** Input 5D float32 [B, 1, D, H, W] with B>=1, D>=8 (benchmarked at D=64), odd H=9 and W=9, finite values only. Output raw logits [B, num_classes], calibrated via Softmax inside predict_batch().

## 5. Evaluation (Verified Day 26 Results)
- **Real-Data Evaluation Status:** BLOCKED (confirmed: false, checkpoint.path: null). No held-out real hyperspectral accuracy, macro-F1, precision, recall, or confusion matrix metrics exist yet.
- **Deterministic Synthetic Smoke Pipeline Verification (reports/ml/final_evaluation.md):** Executed python ml/evaluate_final.py --allow-synthetic-smoke on synthetic fixtures (N=32, D=64, 9x9, seed=42) to verify metric computation and failure guards: Smoke Accuracy 0.5000 (16/32), Smoke Macro-F1 0.3333; healthy (precision 0.5000, recall 1.0000, f1 0.6667, support 16); stressed (precision 0.0000, recall 0.0000, f1 0.0000, support 16); Smoke Confusion Matrix [[16, 0], [16, 0]]. TerraSpectra3DCNN is the retained Week 2 baseline; real-data comparison against TerraSpectraViT and TerraSpectraHybridCNNViT awaits confirmed scenes/labels.
- **Hardware Inference Benchmarks (reports/ml/inference_benchmark.md):** CUDA (NVIDIA GeForce RTX 3050 6GB Laptop GPU): init 30.76 ms; batch-1 [1,1,64,9,9] mean 4.6675 ms / median 4.6020 ms (9.44 MB peak allocated / 22.0 MB reserved VRAM); batch-8 [8,1,64,9,9] mean 4.7039 ms / median 4.5652 ms (1700.71 samples/s, 11.34 MB peak allocated / 24.0 MB reserved VRAM). CPU (Intel Core i5-11400H): init 24.25 ms; batch-1 mean 4.9906 ms; batch-8 mean 6.5054 ms (1229.75 samples/s).

## 6. Limitations
- **Unconfirmed Dataset & Untrained Checkpoint:** No confirmed real hyperspectral scenes or trained weights exist yet.
- **Upstream Spatial Patch Mismatch:** Khushi data.yaml on origin/khushi specifies patch.size: 16 (even), whereas TerraSpectra3DCNN enforces odd spatial dimensions (9x9 or 13x13).
- **Class Imbalance & Domain Shift:** Real agricultural scenes exhibit class imbalance and spectral shifts across cultivars, growth stages, and sensors.
- **Nodata & Hardware Constraints:** NaN/Inf inputs raise InputContractError; inference targets 4 GB VRAM laptop hardware (inference_batch_size: 8, num_workers: 0).

## 7. Prohibited Overclaims
- Do NOT claim pathogen identification or confirmed disease diagnosis when labels represent binary crop stress (healthy vs. stressed).
- Do NOT claim early disease warning from single-date patch classification.
- Do NOT claim field-level accuracy without held-out spatial evaluation on confirmed georeferenced ground truth.
- Do NOT treat passing software unit tests or synthetic smoke runs as real-world agricultural performance.

## 8. Reproducibility
- **Configs:** ml/configs/final_model.yaml, ml/configs/model_config.yaml, ml/configs/classes.yaml, ml/configs/data.yaml.
- **Checkpoint:** checkpoint.path: null (once trained, supply outputs/experiments/cnn3d/checkpoints/<verified_ckpt>.pt with require_checkpoint=True).
- **Dependencies (ml/requirements.txt):** Windows 11, Python 3.11.9 (ml\.venv), torch 2.6.0+cu124 (CUDA 12.4), numpy 1.26.4, PyYAML 6.0.3, scipy>=1.12.0, scikit-learn>=1.4.0, rasterio>=1.3.9, tqdm>=4.66.0.
- **Verification Commands:** python -m unittest tests/test_end_to_end_inference.py -v; python -m unittest tests/test_api_model_integration.py -v; python ml/evaluate_final.py --allow-synthetic-smoke
