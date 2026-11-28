# TerraSpectra — Week 3 Hybrid End-to-End Integration Report (Day 19)

**Version:** 1.0.0  
**Date:** November 29, 2026  
**Author:** Harsh (ML Engineering Lead)  
**Collaborator:** Khushi (ML Developer, `origin/khushi` @ `baea3c7`)  
**Branch:** `Harsh`

---

## 1. Objective
Connect `TerraSpectraHybridCNNViT` (Day 18) to TerraSpectra's existing DataLoader adapter, shared PyTorch training engine (`train.py` / `engine.py`), and checkpointing utilities without duplicating data-loading or training code, and verify end-to-end execution on RTX 3050 CUDA hardware.

---

## 2. Architecture & Shared Pipeline Integration
- **Hybrid Model (`ml/src/terraspectra_ml/models/hybrid.py`):** Single-pass 3D-CNN volumetric extraction (`[B, 128]` global features + `[B, 25, 128]` spatial-spectral tokens) $ightarrow$ `TerraSpectraViT.extract_embedding()` (`[B, 128]`) $ightarrow$ `ConcatProjectionFusion` (`[B, 128]`) $ightarrow$ `ClassificationHead` (`[B, num_classes]`).
- **Data Pipeline Contract (`origin/khushi` @ `baea3c7`):** Khushi's `make_dataloader()` yields `(torch.float32 [B, D, H, W], torch.long [B])`, adapted to `[B, 1, D, H, W]` via `adapt_4d_patch_batch_to_5d()` inside `engine.py`'s `_unpack_and_prepare_batch()`.
- **Shared Training Entry Point (`ml/src/terraspectra_ml/training/train.py` & `ml/configs/hybrid_3dcnn_vit.yaml`):** Extended `main()` with `model_type="hybrid"` and `hybrid_config_path`, merging `training_overrides` (`batch_size: 8`, `checkpoint_dir: "outputs/experiments/hybrid/checkpoints"`, `run_id: "hybrid_3dcnn_vit"`, `output_dir: "outputs/experiments/hybrid/logs"`) onto `training.yaml`.

---

## 3. Verification Results (Synthetic Software Integration Tests)
- **Experiment Classification:** **Synthetic software integration test** (`[4, 1, 64, 9, 9]` / `24` train + `8` val synthetic patches, `batch_size=8`, `3` epochs, `seed=42` — **NOT real hyperspectral classification accuracy**).
- **One-Batch Forward/Backward (`test_01_one_batch_forward_backward_and_optimizer_step`):** Verified finite `[4, 2]` logits, finite `CrossEntropyLoss`, non-zero gradients, and verified parameter updates across `cnn.feature_extractor`, `vit.encoder`, and `fusion` after `AdamW.step()`.
- **3-Epoch Smoke-Training Run (`main(..., model_type="hybrid")`):**
  - Epoch 1: `train_loss = 0.650399`, `val_loss = 0.595649`
  - Epoch 2: `train_loss = 0.689174`, `val_loss = 0.612673`
  - Epoch 3: `train_loss = 0.663438`, `val_loss = 0.597408`
  - Best `val_loss`: `0.595649`
- **Checkpoint Save/Load & Inference Consistency:**
  - Saved `outputs/experiments/hybrid/checkpoints/hybrid_3dcnn_vit_best.pt` and `hybrid_3dcnn_vit_epoch_0003.pt`.
  - Restored via `load_checkpoint()` (`restored_epoch = 1`, `random_seed = 42`) and confirmed exact `eval()`-mode output consistency (`inference_max_abs_diff = 0.0`).

---

## 4. Measured Hardware & Runtime Telemetry
- **Device:** `cuda` (`NVIDIA GeForce RTX 3050 Laptop GPU`, 4 GB VRAM)
- **Model Parameters:** `329,710` (`1,287.93 KB` in `float32`)
- **3-Epoch Smoke-Test Runtime:** `4.566 s`
- **Peak CUDA VRAM:** `32.32 MB` allocated / `56.00 MB` reserved (< 1.4% of 4 GB budget)
- **Full Regression & Integration Suite:** `python -m unittest discover -s ml/tests -v` $ightarrow$ **`Ran 59 tests in 7.199s` — `OK`**

---

## 5. Data-Contract Issues, Limitations & Day 20 Readiness
- **Verification Level Achieved:** **Hybrid architecture implemented, training pipeline integrated, and synthetic software smoke test completed** (`59/59` tests passing). Real DataLoader scene loading, real dataset training, and real validation remain gated on Khushi's confirmation of dataset path, band indices, odd spatial patch size (`9x9` or `13x13` vs. `16x16`), and ground-truth labels (see `docs/ml/week3_data_contract_issues.md`).
- **Day 20 Readiness:** All three architectures (`3dcnn`, `vit`, and `hybrid`) now run through the identical `terraspectra_ml.training.train.main()` entrypoint and `evaluate.py` metrics pipeline for fair Day 20 / Week 4 comparison once real data is confirmed.
