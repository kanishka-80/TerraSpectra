# TerraSpectra — Inference Latency & Memory Benchmark Report (Day 26)

**Evaluation Date:** 2026-12-06 | **Author:** Harsh (ML Engineering Lead) | **Branch:** `Harsh`
**PyTorch Version:** `2.6.0+cu124` | **CUDA Available:** `True` (`12.4`)

## 1. Benchmark Methodology & Hardware
- **Selected Architecture:** `TerraSpectra3DCNN` (`ml/configs/final_model.yaml`, `in_channels=1`, `spectral_bands=64`, `patch_size=9`, `num_classes=2`).
- **Measurement Protocol:** Model initialization time is measured separately from inference; `10` warm-up iterations precede `50` measured `torch.inference_mode()` iterations; `torch.cuda.synchronize()` is called before/after every GPU timing window.
- **Batch Sizes Tested:** Single-sample (`batch_size=1`, `[1, 1, 64, 9, 9]`) and standard small evaluation batch (`batch_size=8`, `[8, 1, 64, 9, 9]`).

## 2. Measured Latency & Memory Results

| Device | Hardware | Init Time (ms) | Mode | Input Shape | Warmup / Iters | Mean (ms) | Median (ms) | Min (ms) | Max (ms) | Throughput (samples/s) | Peak GPU Alloc / Reserved |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `cuda` | NVIDIA GeForce RTX 3050 6GB Laptop GPU | 27.52 | `single_sample` | `[1, 1, 64, 9, 9]` | 10 / 50 | 5.5736 | 5.4953 | 3.8366 | 8.7082 | 179.42 | 9.44 MB / 22.0 MB |
| `cuda` | NVIDIA GeForce RTX 3050 6GB Laptop GPU | 27.52 | `batch_inference` | `[8, 1, 64, 9, 9]` | 10 / 50 | 4.9177 | 4.9199 | 3.4199 | 6.7023 | 1626.78 | 11.34 MB / 24.0 MB |
| `cpu` | CPU (Intel Core i5-11400H) | 25.69 | `single_sample` | `[1, 1, 64, 9, 9]` | 10 / 50 | 5.4075 | 4.9451 | 3.6406 | 8.9074 | 184.93 | N/A (CPU RSS unavailable) |
| `cpu` | CPU (Intel Core i5-11400H) | 25.69 | `batch_inference` | `[8, 1, 64, 9, 9]` | 10 / 50 | 8.3155 | 7.3474 | 5.8104 | 17.4197 | 962.06 | N/A (CPU RSS unavailable) |

## 3. Resource & Deployment Observations
- **Model Footprint:** `24,682` trainable parameters (`96.41 KB` FP32 weights), well within the 4 GB VRAM budget of the NVIDIA GeForce RTX 3050 Laptop GPU.
- **Startup vs. Per-Request Cost:** Initializing the model once at FastAPI startup (`TerraSpectraBackendPredictor.from_startup_config()`) avoids repeating model instantiation overhead on every API call.
- **Checkpoint Note:** Benchmarked with initialized `TerraSpectra3DCNN` weights (`checkpoint.path: null`); tensor compute operations and memory footprint are identical once trained weights are loaded.
