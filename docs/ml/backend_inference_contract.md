# TerraSpectra — Backend Inference Integration Contract (Day 25)

**Version:** 1.0.0 | **Date:** December 5, 2026 (Day 25 / Week 4 Day 4) | **Author:** Harsh (ML Engineering Lead) | **Branch:** `Harsh`

## 1. Execution Flow & Startup Requirements
- **End-to-End Flow:** `FastAPI POST /api/v1/predictions` -> `AnalysisRequestSchema` -> `InferenceService(predictor=TerraSpectraBackendPredictor)` -> Khushi's approved patch batch handoff -> `adapt_4d_patch_batch_to_5d()` -> `predict_batch()` -> `StandardResponseEnvelope`.
- **Startup Model Loading:** `TerraSpectraBackendPredictor.from_startup_config()` loads `LoadedModelBundle` (`TerraSpectra3DCNN` from `ml/configs/final_model.yaml`) **once at application startup** and reuses the `eval()` model instance across incoming requests.
- **Checkpoint & Configuration:** `ml/configs/final_model.yaml` currently sets `checkpoint.path: null` (`status: "untrained_awaiting_confirmed_dataset"`). Production deployment requires a verified `.pt` checkpoint trained on confirmed real scenes (`require_checkpoint=True`).

## 2. Input Contract, Preprocessing Dependency & Class Mapping
- **Request Fields (`AnalysisRequestSchema`):** `dataset_id`, `sensor_name`, `bounding_box` (`[min_lon, min_lat, max_lon, max_lat]` in `EPSG:4326`), and `include_uncertainty` (bool, default `True`).
- **Approved Preprocessing Dependency:** Khushi's data pipeline (`ml/src/terraspectra_ml/data/batch_contract.py` -> `prepare_patch_batch()`) owns band selection, normalization, and patch extraction, returning `patches` (`[N, D, H, W]` `float32`) plus per-patch `metadata` and `indices`. `TerraSpectraBackendPredictor` converts `[N, D, H, W]` -> `[N, 1, D, H, W]` via `adapt_4d_patch_batch_to_5d()` without duplicating normalization or band reordering.
- **Class Mapping (`ml/configs/classes.yaml`, `confirmed: false`):** `{0: "healthy", 1: "stressed"}` (`nodata_background: -1` excluded before inference).

## 3. Output Schema, Geospatial Metadata & Error Handling
- **Returned `data` Payload (`is_mock: False`, `prediction_type: "MODEL_INFERENCE"`):**
  - Summary fields: `job_id`, `inference_status`, `model_name`, `model_type`, `model_version`, `device`, `labels_confirmed`, `dominant_predicted_class`, `class_distribution`, `mean_confidence`, and `mean_uncertainty` (normalized Shannon entropy when `include_uncertainty=True`).
  - Geospatial preservation: `scene_tile_reference` (`dataset_id`, `sensor_name`, `bounding_box`, `crs: "EPSG:4326"`, `scene_ids`, `tile_ids`, `patch_count`) and per-patch `geospatial_metadata` preserved verbatim from Khushi's batch metadata.
- **Device & Exceptions:** Uses `cuda` (`NVIDIA GeForce RTX 3050`) when available with `cpu` fallback inside `torch.inference_mode()`. Raises `BackendIntegrationError` (invalid bounding box, missing batch provider/keys, metadata length mismatch), `InputContractError` (bad tensor shape/dtype/`NaN`), `CheckpointCompatibilityError`, or `PredictionError`.

```python
import numpy as np
from ml.inference import TerraSpectraBackendPredictor

predictor = TerraSpectraBackendPredictor.from_startup_config(
    patch_batch_provider=lambda req: {
        "patches": np.zeros((2, 64, 9, 9), dtype=np.float32),
        "metadata": [{"scene_id": "S1", "tile_id": "T01"}, {"scene_id": "S1", "tile_id": "T02"}],
    },
    device="auto",
    require_checkpoint=False,
)
result = predictor({"dataset_id": "demo_01", "bounding_box": [75.8, 22.6, 75.9, 22.7]})
```

## 4. Verification Status & Unresolved Requirements
- **Verification:** Software integration verified with synthetic `[N, 64, 9, 9]` patches across `ml/tests` (**71 passed**) and `tests/test_api_model_integration.py` (**3 passed**). Synthetic results verify contract wiring only—not real geospatial or crop-stress accuracy.
- **Pending Team Confirmation:** Real hyperspectral scenes (`data.yaml`: `source.path: null`), confirmed ground-truth labels (`classes.yaml`: `confirmed: false`), and merging `Harsh`, `khushi`, and `Kanishka` branches into the unified runtime.
