# TerraSpectra — Week 3 Data-Contract Mismatches & Pending Clarifications (Day 19)

**Version:** 1.0.0  
**Date:** November 29, 2026  
**Author:** Harsh (ML Engineering Lead)  
**Collaborator:** Khushi (ML Developer, `origin/khushi` @ `baea3c7`)  
**Branch:** `Harsh`

---

## 1. Purpose
Document concrete tensor-contract and configuration mismatches discovered during Day 19 end-to-end hybrid integration without silently reshaping tensors, dropping spectral bands, or modifying Khushi's data pipeline.

---

## 2. Identified Data-Contract Mismatches

### Mismatch 1: Spatial Patch Size & Odd-Center-Pixel Constraint (`16x16` vs. `9x9` / `13x13`)
- **DataLoader Output (`origin/khushi:ml/src/terraspectra_ml/data/patch_dataset.py` & `origin/khushi:ml/configs/data.yaml`):**
  - `extract_patches()` and `data.yaml` default to `patch.size = 16`, emitting `(B, D, 16, 16)` `torch.float32` batches.
- **Model Expected Input (`ml/src/terraspectra_ml/models/input_contract.py` & `ml/configs/model_config.yaml`):**
  - `InputContractSpec` defaults to `expected_height = 9, expected_width = 9` (while local `ml/configs/data.yaml` specifies `patch_size: 13`) and enforces **odd spatial patch dimensions** (`H % 2 == 1` and `W % 2 == 1`) so the target agricultural pixel is centered (`InputContractError: Spatial patch dimensions (H=16, W=16) must be odd so the target pixel is centered`).
- **Affected Files:**
  - `ml/src/terraspectra_ml/data/patch_dataset.py`
  - `ml/configs/data.yaml`
  - `ml/configs/model_config.yaml`
  - `ml/src/terraspectra_ml/models/input_contract.py`
- **Why It Matters:** Passing `16x16` patches directly into `adapt_4d_patch_batch_to_5d()` raises `InputContractError`. Silently cropping or interpolating `16x16` to `9x9` or `13x13` would shift the center-pixel geospatial alignment.
- **Recommended Clarification / Action:** Coordinate with Khushi to lock a single odd spatial patch size (e.g., `9x9` or `13x13`) across `data.yaml`, `patch_dataset.py`, `model_config.yaml`, and `hybrid_3dcnn_vit.yaml` before real-scene training.

### Mismatch 2: Unconfirmed Dataset Path, Band Indices, and Class Mapping
- **DataLoader / Config State (`ml/configs/data.yaml` & `ml/configs/classes.yaml`):**
  - `source.identifier: UNCONFIRMED`, `source.path: null`, `bands.indices: null`, `selected_bands_count: null`, and `classes.yaml` remains provisional (`{0: "healthy", 1: "stressed"}`, `confirmed: false`).
- **Model Expected Input:**
  - Requires confirmed spectral depth $D \ge 8$ (`validate_model_input()`) and confirmed `num_classes` (`len(classes)`).
- **Recommended Clarification / Action:** Confirm target hyperspectral scene path, valid post-filtering spectral band count $D$, and verified ground-truth label mask prior to Week 4 scientific training and model comparison.
