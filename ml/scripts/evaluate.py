"""CLI and programmatic evaluation and model comparison entry point for TerraSpectra models."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from typing import Any, Dict, Iterable, List, Optional
import numpy as np
import torch
from torch import nn
import yaml

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from terraspectra_ml.evaluation.metrics import compute_classification_metrics
from terraspectra_ml.evaluation.reports import (
    build_evaluation_report,
    export_evaluation_report,
)
from terraspectra_ml.models.cnn3d import TerraSpectra3DCNN
from terraspectra_ml.models.hybrid import TerraSpectraHybridCNNViT
from terraspectra_ml.models.input_contract import resolve_target_device
from terraspectra_ml.models.vit import TerraSpectraViT, ViTArchitectureSpec
from terraspectra_ml.training.engine import _unpack_and_prepare_batch
from terraspectra_ml.training.train import load_checkpoint


def load_class_mapping(classes_config_path: str | Path) -> tuple[Dict[int, str], bool]:
    """Load integer-to-name class mapping and verification status from classes.yaml."""
    with open(classes_config_path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    confirmed = bool(cfg.get("confirmed", False))
    mapping = {int(entry["id"]): str(entry["name"]) for entry in cfg["classes"]}
    return mapping, confirmed


def build_model_by_type(
    model_type: str,
    model_config_path: str | Path = "ml/configs/model_config.yaml",
    vit_config_path: str | Path = "ml/configs/vit.yaml",
    hybrid_config_path: str | Path = "ml/configs/hybrid_3dcnn_vit.yaml",
    classes_config_path: str | Path = "ml/configs/classes.yaml",
    num_classes_override: Optional[int] = None,
) -> nn.Module:
    """Instantiate 3D-CNN, standalone ViT, or Hybrid CNN-ViT from repository configs."""
    normalized = model_type.strip().lower()
    if normalized == "3dcnn":
        return TerraSpectra3DCNN.from_configs(
            model_config_path=model_config_path,
            classes_config_path=classes_config_path,
            num_classes_override=num_classes_override,
        )
    if normalized == "vit":
        if num_classes_override is not None:
            resolved_classes = int(num_classes_override)
        else:
            class_mapping, _ = load_class_mapping(classes_config_path)
            resolved_classes = len(class_mapping)
        vit_spec = ViTArchitectureSpec.from_yaml(vit_config_path)
        return TerraSpectraViT(spec=vit_spec, num_classes=resolved_classes)
    if normalized == "hybrid":
        return TerraSpectraHybridCNNViT.from_configs(
            hybrid_config_path=hybrid_config_path,
            model_config_path=model_config_path,
            vit_config_path=vit_config_path,
            classes_config_path=classes_config_path,
            num_classes_override=num_classes_override,
        )
    raise ValueError(
        f"Unsupported model_type '{model_type}'. Expected '3dcnn', 'vit', or 'hybrid'."
    )


def _prepare_model_inputs(model: nn.Module, inputs: torch.Tensor) -> torch.Tensor:
    """Adapt 5D cubes [B, 1, D, H, W] to token sequences [B, 25, 128] when evaluating standalone ViT."""
    if isinstance(model, TerraSpectraViT):
        if inputs.ndim == 5:
            b, c, d, h, w = inputs.shape
            pooled = torch.nn.functional.adaptive_avg_pool3d(inputs, (1, 5, 5))  # [B, 1, 1, 5, 5]
            spatial = pooled.squeeze(1).squeeze(1).reshape(b, 25, 1)
            # Project spectral summary deterministically to token_dim without altering ViT weights
            spec_mean = inputs.mean(dim=(1, 3, 4))  # [B, D]
            if spec_mean.shape[1] >= model.spec.input_token_dim:
                spec_vec = spec_mean[:, : model.spec.input_token_dim]
            else:
                spec_vec = torch.nn.functional.pad(
                    spec_mean, (0, model.spec.input_token_dim - spec_mean.shape[1])
                )
            return spec_vec.unsqueeze(1).expand(b, 25, model.spec.input_token_dim) + spatial
        return inputs
    return inputs


@torch.no_grad()
def benchmark_model_inference(
    model: nn.Module,
    sample_batch_5d: torch.Tensor,
    device: torch.device,
    warmup_runs: int = 3,
    timed_runs: int = 10,
) -> Dict[str, Any]:
    """Measure parameter count, parameter storage, warm-up-calibrated latency, and peak VRAM."""
    model.eval()
    model.to(device)
    x_dev = _prepare_model_inputs(model, sample_batch_5d.to(device))

    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    param_storage_kb = sum(p.numel() * p.element_size() for p in model.parameters()) / 1024.0

    for _ in range(max(1, warmup_runs)):
        _ = model(x_dev)
    if device.type == "cuda":
        torch.cuda.synchronize(device)
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats(device)

    latencies_ms: List[float] = []
    for _ in range(max(1, timed_runs)):
        if device.type == "cuda":
            torch.cuda.synchronize(device)
        t0 = time.perf_counter()
        _ = model(x_dev)
        if device.type == "cuda":
            torch.cuda.synchronize(device)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)

    peak_alloc_mb = (
        torch.cuda.max_memory_allocated(device) / (1024 ** 2)
        if device.type == "cuda"
        else None
    )
    peak_res_mb = (
        torch.cuda.max_memory_reserved(device) / (1024 ** 2)
        if device.type == "cuda"
        else None
    )

    return {
        "device": str(device),
        "input_shape": list(sample_batch_5d.shape),
        "total_params": int(total_params),
        "trainable_params": int(trainable_params),
        "param_storage_kb": round(float(param_storage_kb), 2),
        "mean_inference_ms": round(float(np.mean(latencies_ms)), 3),
        "std_inference_ms": round(float(np.std(latencies_ms)), 3),
        "peak_cuda_allocated_mb": round(float(peak_alloc_mb), 2) if peak_alloc_mb is not None else None,
        "peak_cuda_reserved_mb": round(float(peak_res_mb), 2) if peak_res_mb is not None else None,
    }


@torch.no_grad()
def evaluate_model_on_loader(
    model: nn.Module,
    dataloader: Iterable[Any],
    class_mapping: Dict[int, str],
    device: torch.device,
    metadata: Optional[Dict[str, Any]] = None,
    limitations: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Run inference in eval mode with no gradients and return a full evaluation report."""
    model.eval()
    model.to(device)

    all_preds: List[np.ndarray] = []
    all_targets: List[np.ndarray] = []

    for batch in dataloader:
        inputs, targets = _unpack_and_prepare_batch(batch, device=device)
        prepared_inputs = _prepare_model_inputs(model, inputs)
        logits = model(prepared_inputs)
        if logits.ndim != 2 or logits.shape[1] != len(class_mapping):
            raise ValueError(
                f"Model logits shape {tuple(logits.shape)} incompatible with "
                f"{len(class_mapping)} configured classes."
            )
        preds = torch.argmax(logits, dim=-1)
        all_preds.append(preds.detach().cpu().numpy())
        all_targets.append(targets.detach().cpu().numpy())

    if not all_targets:
        raise ValueError("Evaluation dataloader yielded 0 batches.")

    y_true = np.concatenate(all_targets, axis=0)
    y_pred = np.concatenate(all_preds, axis=0)

    metrics_result = compute_classification_metrics(
        y_true=y_true,
        y_pred=y_pred,
        class_mapping=class_mapping,
    )
    return build_evaluation_report(
        metrics_result=metrics_result,
        metadata=metadata or {},
        limitations=limitations,
    )


def compare_models_on_loader(
    models: Dict[str, nn.Module],
    dataloader: Iterable[Any],
    class_mapping: Dict[int, str],
    device: torch.device,
    sample_batch_5d: torch.Tensor,
    base_metadata: Optional[Dict[str, Any]] = None,
    limitations: Optional[List[str]] = None,
    output_dir: Optional[str | Path] = None,
) -> Dict[str, Any]:
    """Evaluate multiple models sequentially on identical held-out batches and benchmark runtime/VRAM."""
    cached_batches = list(dataloader)
    if not cached_batches:
        raise ValueError("Evaluation dataloader yielded 0 batches.")

    per_model_results: Dict[str, Any] = {}
    for model_key, model in models.items():
        meta = dict(base_metadata or {})
        meta["model_name"] = model_key
        report = evaluate_model_on_loader(
            model=model,
            dataloader=cached_batches,
            class_mapping=class_mapping,
            device=device,
            metadata=meta,
            limitations=limitations,
        )
        perf = benchmark_model_inference(
            model=model,
            sample_batch_5d=sample_batch_5d,
            device=device,
        )
        per_model_results[model_key] = {
            "report": report,
            "performance": perf,
        }
        if output_dir is not None:
            export_evaluation_report(
                report=report,
                output_dir=output_dir,
                file_stem=f"{model_key}_evaluation",
            )
        # Release GPU allocations before benchmarking the next architecture sequentially
        model.to("cpu")
        if device.type == "cuda":
            torch.cuda.empty_cache()

    comparison_summary = {
        "hardware": str(device),
        "num_eval_batches": len(cached_batches),
        "is_synthetic_smoke_fixture": bool((base_metadata or {}).get("is_synthetic_smoke_fixture", False)),
        "models": per_model_results,
    }
    if output_dir is not None:
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        with open(out_path / "comparison_summary.json", "w", encoding="utf-8") as f:
            json.dump(comparison_summary, f, indent=2)

    return comparison_summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate a trained TerraSpectra classification checkpoint.")
    parser.add_argument("--model-type", type=str, default="3dcnn", choices=["3dcnn", "vit", "hybrid"])
    parser.add_argument("--checkpoint", type=str, default=None, help="Path to trained model .pt checkpoint.")
    parser.add_argument("--dataset-path", type=str, default=None, help="Path to verified evaluation split.")
    parser.add_argument("--model-config", type=str, default="ml/configs/model_config.yaml")
    parser.add_argument("--vit-config", type=str, default="ml/configs/vit.yaml")
    parser.add_argument("--hybrid-config", type=str, default="ml/configs/hybrid_3dcnn_vit.yaml")
    parser.add_argument("--classes-config", type=str, default="ml/configs/classes.yaml")
    parser.add_argument("--experiment-config", type=str, default="ml/configs/experiment.yaml")
    parser.add_argument("--output-dir", type=str, default="ml/artifacts/reports")
    parser.add_argument("--device", type=str, default="auto")
    args = parser.parse_args()

    class_mapping, labels_confirmed = load_class_mapping(args.classes_config)

    if args.checkpoint is None or not Path(args.checkpoint).exists():
        raise RuntimeError(
            "Evaluation blocker: No trained model checkpoint (.pt) was provided or found on disk. "
            "Train a checkpoint on verified data before running ml/scripts/evaluate.py."
        )

    if args.dataset_path is None or not Path(args.dataset_path).exists() or not labels_confirmed:
        raise RuntimeError(
            "Evaluation blocker: Verified evaluation split or confirmed ground-truth labels "
            "(confirmed: true in ml/configs/classes.yaml) are not yet available from Data Engineering."
        )

    device = torch.device(resolve_target_device(args.device))
    model = build_model_by_type(
        model_type=args.model_type,
        model_config_path=args.model_config,
        vit_config_path=args.vit_config,
        hybrid_config_path=args.hybrid_config,
        classes_config_path=args.classes_config,
    )
    ckpt = load_checkpoint(args.checkpoint, model=model, map_location=device)
    _ = (class_mapping, ckpt, export_evaluation_report)


if __name__ == "__main__":
    main()
