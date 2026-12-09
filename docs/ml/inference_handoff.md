# TerraSpectra ML Inference & Integration Handoff Guide

**Audience:** Backend Engineering (Kanishka), Frontend Integration (Ritvik), Data Engineering (Khushi)
**Owner:** Harsh (ML Engineering Lead)
**Last Updated:** 2026-12-09 (Day 27 Handoff)

## 1. Selected Model Architecture
- **Model Name:** TerraSpectra3DCNN (model_type: 3dcnn)
- **Implementation:** ml/src/terraspectra_ml/models/cnn3d.py (terraspectra_ml.models.cnn3d.TerraSpectra3DCNN)
- **Parameter Footprint:** 24,682 trainable parameters (96.41 KB FP32 weights)
- **Architecture Summary:** 3-block 3D CNN (1->8->16->32 channels, kernels [7,3,3], [5,3,3], [3,3,3], BatchNorm3d, GELU, Dropout3d(0.1)) -> AdaptiveAvgPool3d([1,1,1]) -> Linear(32, 128) -> Dropout(0.2) -> Linear(128, num_classes).

## 2. Checkpoint Identifier & Storage Location
- **Current Status:** checkpoint.identifier: null, checkpoint.path: null (status: untrained_awaiting_confirmed_dataset).
- **Approved Storage Location:** outputs/experiments/cnn3d/checkpoints/ (local/team artifact directory outside Git; large .pt files are not committed to Git).
- **Verification Contract (ml/inference/load_model.py):** Checkpoints saved with save_verified_checkpoint() embed model_name, model_type, num_classes, class_mapping, input_contract, and experiment_id. load_final_model_bundle(..., require_checkpoint=True) raises CheckpointCompatibilityError if missing or mismatched.

## 3. Configuration Files
- **Primary Inference Config:** ml/configs/final_model.yaml
- **Architecture Config:** ml/configs/model_config.yaml
- **Class Mapping Config:** ml/configs/classes.yaml
- **Preprocessing Contract Config:** ml/configs/data.yaml

## 4. Class Mapping (ml/configs/classes.yaml)
- **Task Type:** multiclass_classification (num_classes: 2, confirmed: false pending real dataset lock)
- **Mapping:** 0 -> healthy (is_alert_class: false); 1 -> stressed (is_alert_class: true); -1 -> nodata sentinel (filter out prior to inference).

## 5. Required Preprocessing (Frozen Upstream Contract)
Do NOT add custom resizing, band selection, or normalization in FastAPI routes or inference wrappers. Upstream preprocessing (Khushi) must provide:
1. **Spectral Band Order:** Ascending wavelength (400.0-2500.0 nm), bad bands and water-absorption windows ([1350.0, 1420.0] nm, [1800.0, 1950.0] nm) removed, >= 8 bands (64 bands used in verified benchmarks).
2. **Odd Spatial Patches:** Odd window dimensions (9x9 default; 13x13 supported). Note: Khushi patch.size: 16 must be switched to 9 (or 13).
3. **Normalization & Nodata Masking:** Training-split per-band standardization; all NaN/Inf nodata pixels excluded prior to batching.
4. **Layout Conversion:** 4D NCHW [B, D, H, W] float32 batches are converted to 5D NCDHW [B, 1, D, H, W] by TerraSpectraBackendPredictor via adapt_4d_patch_batch_to_5d().

## 6. Expected Input Tensor
- **Shape:** [B, 1, D, H, W] (or 4D [B, D, H, W] when passed through TerraSpectraBackendPredictor), with B >= 1 (recommended inference_batch_size: 8), C = 1, D >= 8 (64 benchmarked), odd H = 9 and W = 9.
- **Dtype & Values:** torch.float32, finite values only (torch.isfinite(x).all()).

## 7. Prediction Functions & Backend Adapter (ml/inference/)
- **Startup Loader:** TerraSpectraBackendPredictor.from_startup_config(patch_batch_provider=..., final_config_path=ml/configs/final_model.yaml, checkpoint_path=..., device=None, require_checkpoint=True) — call once at FastAPI startup and inject into Kanishka InferenceService(predictor=predictor).
- **Direct Batch Inference:** predict_batch(inputs, model_or_bundle, batch_size=8) in ml/inference/predict.py — executes under torch.inference_mode() in eval() mode.

## 8. Expected Output Schema (ml/inference/schemas.py & backend_adapter.py)
TerraSpectraBackendPredictor(request) returns a JSON-serializable dict for InferenceService.predict() ({status: ok, data: <dict>}):
- prediction_type: MODEL_INFERENCE, is_mock: false, inference_status: completed
- model_name: TerraSpectra3DCNN, model_version: checkpoint experiment_id (or untrained_smoke_baseline), labels_confirmed: false
- dominant_predicted_class: healthy or stressed, class_distribution: {healthy: float, stressed: float}
- mean_confidence: float in [0.0, 1.0], mean_uncertainty: float in [0.0, 1.0] (or null if include_uncertainty=False)
- scene_tile_reference: dataset_id, sensor_name, bounding_box, crs (EPSG:4326 when bounding_box provided), scene_ids, tile_ids, patch_count
- predictions: list of per-patch dicts with sample_index, predicted_class_id, predicted_class_name, confidence, probabilities, uncertainty, and geospatial_metadata (scene_id, tile_id, crs, spatial_resolution_m, center_coords, dataset_index).

## 9. Device & Environment Requirements
- **Target Hardware:** NVIDIA RTX 3050 Laptop GPU (4 GB VRAM) or Intel Core i5-11400H CPU (16 GB RAM).
- **Benchmarks (reports/ml/inference_benchmark.md):** CUDA batch-8 [8,1,64,9,9] mean 4.7039 ms (1700.71 samples/s, 11.34 MB peak allocated VRAM); CPU batch-8 mean 6.5054 ms (1229.75 samples/s).
- **Activation (Windows 11 PowerShell):** .\ml\.venv\Scripts\Activate.ps1 (Python 3.11.9, torch 2.6.0+cu124, CUDA 12.4, numpy 1.26.4, PyYAML 6.0.3).
- **Safety Rules:** Keep dataloader_num_workers: 0, inference_batch_size: 8, and load a single model instance at startup.

## 10. Backend & Frontend Integration Requirements (Kanishka & Ritvik)
- **Kanishka (FastAPI):** Implement patch_batch_provider(req_fields) returning {patches: np.ndarray[N, D, H, W], metadata: list[dict], indices: list[int]} with len(metadata) == N.
- **Ritvik (Frontend):** Display a provisional screening warning whenever data[labels_confirmed] is false, and map tile predictions using predictions[i][geospatial_metadata][tile_id].

## 11. Minimal Verified Inference Example
Run from repo root with ml\.venv active:
python -c 'import sys, numpy as np; sys.path[:0]=['.','ml/src']; from ml.inference import TerraSpectraBackendPredictor; p=TerraSpectraBackendPredictor.from_startup_config(patch_batch_provider=lambda r: {'patches': np.random.default_rng(42).standard_normal((2,64,9,9)).astype(np.float32), 'metadata': [{'scene_id':'SCENE_01','tile_id':'TILE_001'},{'scene_id':'SCENE_01','tile_id':'TILE_002'}]}, checkpoint_path=None, device='cpu', require_checkpoint=False); out=p({'dataset_id':'rice_blast_pending','bounding_box':[73.85,18.51,73.86,18.53]}); print(out['model_name'], out['dominant_predicted_class'], out['scene_tile_reference'])'

## 12. Known Limitations & Active Blockers
- **Blocker 1 (Real Dataset & Labels):** ml/configs/data.yaml has dataset.name: null and ground_truth_path: null; origin/khushi (5cd265f) contains metadata placeholders only.
- **Blocker 2 (Patch Size Mismatch):** Khushi patch.size: 16 (even) conflicts with TerraSpectra3DCNN odd spatial window requirement (9x9).
- **Blocker 3 (Trained Checkpoint Pending):** checkpoint.path remains null until confirmed labeled training patches are delivered.

## 13. Troubleshooting Instructions
- **CheckpointCompatibilityError (missing checkpoint):** Supply a verified .pt file from save_verified_checkpoint() with require_checkpoint=True, or set require_checkpoint=False for software-only integration checks.
- **InputContractError (Expected spatial height H=9, got H=16):** Re-extract patches with odd patch_size=9 (or 13).
- **InputContractError (NaN / Infinite values):** Mask and drop nodata pixels in upstream preprocessing.
- **BackendIntegrationError (Metadata length mismatch):** Ensure len(metadata) equals batch size N in patch_batch_provider.
