# TerraSpectra — Final ML Handoff & Closure Document (Day 28)

**Date:** December 8, 2026 (Week 4, Day 7 — Final Closure)
**Author:** Harsh (ML Engineering Lead)
**Branch:** `Harsh` (HEAD at `df0e0dc` prior to this handoff commit)
**Status:** Code-side verified & frozen; **production training and real-data evaluation blocked on authenticated Dryad dataset download**

---

## 1. Selected Model & Checkpoint Status
- **Model Architecture:** `TerraSpectra3DCNN` (`terraspectra_ml.models.cnn3d.TerraSpectra3DCNN`)
- **Parameter Count:** `24,682` trainable parameters (`96.41 KB`)
- **Selection Status:** `provisional_retain_baseline` (`inconclusive_pending_confirmed_dataset`)
- **Checkpoint Location:** Expected at `outputs/experiments/cnn3d/checkpoints/` (stored outside Git)
- **Current Checkpoint Status:** `null` (no trained `TerraSpectra3DCNN` `.pt` checkpoint exists on disk; only smoke-test checkpoints exist for experimental `hybrid` and `vit` runs)

## 2. Configuration & Class Mapping
- **Production Config:** `ml/configs/final_model.yaml`
- **Architecture Config:** `ml/configs/model_config.yaml`
- **Class Config:** `ml/configs/classes.yaml`
- **Data Config:** `ml/configs/data.yaml` (`source.path: null` pending Dryad archive)
- **Class Mapping (Provisional — `confirmed: false`):**
  - `0`: `healthy`
  - `1`: `stressed`
  - `-1`: `nodata_class_id` (must be masked and excluded upstream prior to inference)

## 3. Environment & Dependencies
- **OS / Shell:** Windows 11, PowerShell
- **Virtual Environment:** `ml\.venv` (`.\ml\.venv\Scripts\Activate.ps1`)
- **Python / PyTorch:** Python `3.11.9`, PyTorch `2.6.0+cu124` (CUDA `12.4`)
- **Target Hardware:** NVIDIA GeForce RTX 3050 Laptop GPU (4–6 GB VRAM), 16 GB RAM
- **Runtime Settings:** `device_preference: "auto"`, `inference_batch_size: 8`, `dataloader_num_workers: 0`

## 4. Preprocessing & Input/Output Contract
- **Input Layout:** 4D `NCHW` `[B, D, 9, 9]` from DataLoader, automatically adapted to 5D `NCDHW` `[B, 1, D, 9, 9]` via `adapt_4d_patch_batch_to_5d()`
- **Patch Size:** Odd `9 × 9` spatial window required (even sizes such as `16 × 16` raise `InputContractError`)
- **Dtype & Finiteness:** `float32`, strictly finite (unmasked `NaN`/`Inf` raise `InputContractError`)
- **Spectral Bands:** `D >= 8` bands (`min_spectral_bands: 8`), ascending wavelength order post bad-band removal
- **Normalization:** Training-split per-band standardization (PCA disabled)
- **Output Schema:** Class ID (`0` or `1`), class name (`"healthy"` or `"stressed"`), softmax class probabilities summing to `1.0`, and preserved request/geospatial metadata (`scene_id`, `tile_id`, `max_tiles`, `crs`)

## 5. Day 28 Verified Test Results
Executed using `.\ml\.venv\Scripts\python.exe` (bare `pytest` falls back to global Python without `torch` because `pytest` is not installed in `ml\.venv`):
- **ML Unit & Model Tests (`ml/tests`):** **71 passed** in `28.107s` (`OK`)
- **Integration & End-to-End Inference Tests (`tests`):** **6 passed** in `4.162s` (`OK`)
- **Total Verified Tests:** **77 passed**, 0 failed

## 6. Verified Hardware Benchmarks (`outputs/experiments/day26_final_eval/inference_benchmark.json`)
- **CUDA (`NVIDIA GeForce RTX 3050 6GB Laptop GPU`):**
  - Single sample (`[1, 1, 64, 9, 9]`): mean `5.5736 ms`, median `5.4953 ms`, `179.42 samples/s`, peak allocated `9.44 MB`
  - Batch size 8 (`[8, 1, 64, 9, 9]`): mean `4.9177 ms`, median `4.9199 ms`, `1626.78 samples/s`, peak allocated `11.34 MB` (`24.0 MB` reserved)
- **CPU (`Intel Core i5-11400H`):**
  - Single sample (`[1, 1, 64, 9, 9]`): mean `5.4075 ms`, median `4.9451 ms`, `184.93 samples/s`
  - Batch size 8 (`[8, 1, 64, 9, 9]`): mean `8.3155 ms`, median `7.3474 ms`, `962.06 samples/s`

## 7. Notes & Sample Predictions Status for Frontend (Ritvik)
- **Verified Real Sample Predictions:** **Not available yet.** No real-data predictions or altered scores are fabricated here because the production `TerraSpectra3DCNN` checkpoint has not been trained on the Dryad archive.
- **Class Meaning & Limitations:**
  - `0 = healthy` and `1 = stressed` represent **crop stress classification**, **not** confirmed crop disease diagnosis.
  - Softmax scores represent relative model confidence between the two classes, not calibrated field probabilities.
  - Until a trained checkpoint and confirmed normalization artifacts are delivered, backend real inference readiness must remain disabled with explicit mock support.

## 8. Unresolved Issues & Blockers
| Issue | Status | Impact | Required to Resolve | Blocks Prototype? |
| :--- | :--- | :--- | :--- | :--- |
| Dryad dataset (`doi:10.5061/dryad.2jm63xsrm`, ~39.36 GB) requires login (effective Dec 11, 2026) | Open | Blocks production training, real evaluation metrics, and real sample predictions | Authenticated browser/API download via ORCID iD, integrity check, and staging to shared storage | Yes (blocks scientific metrics, not software architecture) |
| Missing trained `TerraSpectra3DCNN` `.pt` checkpoint & normalization stats | Open | Backend real inference readiness must remain disabled | Train `TerraSpectra3DCNN` (`batch_size=8`, `num_workers=0`) once Dryad archive is verified | Yes (blocks live inference) |
| `pytest` not installed inside `ml\.venv` | Minor | Running bare `pytest` picks up global Python without `torch` | Use `python -m unittest discover` or install `pytest` inside `ml\.venv` | No |
| Protected root `README.md` local modification | Unchanged | Left untouched per Day 28 safety rules | Separate team review/approval if root `README.md` update is needed | No |

## 9. Next Steps Beyond the Four-Week Prototype
1. **Data & Validation:** Complete authenticated Dryad download, lock `selected_bands_count`, confirm `0=healthy` / `1=stressed` labels, and generate the `seed: 42` spatially disjoint split manifest in `ml/configs/data.yaml`.
2. **Production Training & Evaluation:** Train `TerraSpectra3DCNN` (`batch_size=8`, `num_workers=0`), save the `.pt` bundle and per-band `mean`/`std` artifacts, and replace synthetic verification metrics in `reports/ml/final_evaluation.md` with held-out field metrics.
3. **Model Experiments:** After the baseline is locked, run controlled ablations comparing `TerraSpectraViT` and `TerraSpectraHybridCNNViT` on the exact same real-data split.
4. **Backend & Frontend Integration:** Forward `scene_id`, `tile_id`, `max_tiles`, and `crs` through the adapter, enable `require_checkpoint=True` once artifacts are delivered, and replace mock UI payloads with verified sample predictions.
