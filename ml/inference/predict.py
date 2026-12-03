"""Clean, validated prediction interface for the selected TerraSpectra model."""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Any, Dict, List, Optional
import torch
from torch import nn

REPO_ROOT = Path(__file__).resolve().parents[2]
ML_SRC = REPO_ROOT / "ml" / "src"
if str(ML_SRC) not in sys.path:
    sys.path.insert(0, str(ML_SRC))

from terraspectra_ml.models.input_contract import (
    InputContractError,
    InputContractSpec,
    resolve_target_device,
    validate_model_input,
)
from .load_model import LoadedModelBundle, ModelConfigurationError
from .schemas import BatchPredictionResponse, SamplePrediction


class PredictionError(RuntimeError):
    """Raised when prediction preconditions, class mappings, or model outputs are invalid."""


def _validate_class_mapping(
    class_mapping: Optional[Dict[int, str]],
    num_classes: int,
) -> Dict[int, str]:
    """Ensure every class index [0 .. num_classes - 1] maps to a non-empty class name."""
    if not isinstance(class_mapping, dict) or not class_mapping:
        raise ModelConfigurationError(
            "A non-empty class_mapping dictionary is required for prediction."
        )

    normalized: Dict[int, str] = {}
    for raw_id, raw_name in class_mapping.items():
        cid = int(raw_id)
        cname = str(raw_name).strip()
        if not cname:
            raise ModelConfigurationError(f"Empty class name for class ID {cid}.")
        normalized[cid] = cname

    expected_ids = set(range(num_classes))
    if set(normalized.keys()) != expected_ids:
        raise ModelConfigurationError(
            f"Class mapping IDs {sorted(normalized.keys())} do not match expected IDs {sorted(expected_ids)}."
        )
    return normalized


def _validate_prediction_tensor(
    inputs: Any,
    spec: InputContractSpec,
) -> torch.Tensor:
    """Validate model-ready 5D tensor [B, 1, D, H, W] without silent reshaping or preprocessing."""
    if not isinstance(inputs, torch.Tensor):
        raise InputContractError(
            f"Model-ready inputs must be a torch.Tensor, got {type(inputs).__name__}."
        )
    if inputs.numel() == 0 or (inputs.ndim >= 1 and inputs.shape[0] < 1):
        raise InputContractError("Input batch must not be empty (B >= 1 required).")

    validate_model_input(inputs, spec=spec)
    return inputs


def predict_batch(
    inputs: torch.Tensor,
    model_or_bundle: LoadedModelBundle | nn.Module,
    class_mapping: Optional[Dict[int, str]] = None,
    device: Optional[str] = None,
    contract_spec: Optional[InputContractSpec] = None,
    model_name: Optional[str] = None,
    model_type: Optional[str] = None,
    labels_confirmed: Optional[bool] = None,
) -> BatchPredictionResponse:
    """Run validated no-gradient batch inference on model-ready 5D hyperspectral cubes."""
    if model_or_bundle is None:
        raise PredictionError("model_or_bundle must not be None.")

    if isinstance(model_or_bundle, LoadedModelBundle):
        model = model_or_bundle.model
        resolved_map = (
            class_mapping if class_mapping is not None else model_or_bundle.class_mapping
        )
        resolved_spec = (
            contract_spec if contract_spec is not None else model_or_bundle.contract_spec
        )
        resolved_name = model_name or model_or_bundle.model_name
        resolved_type = model_type or model_or_bundle.model_type
        resolved_confirmed = (
            model_or_bundle.labels_confirmed
            if labels_confirmed is None
            else bool(labels_confirmed)
        )
        target_device = (
            torch.device(resolve_target_device(device))
            if device is not None
            else model_or_bundle.device
        )
    elif isinstance(model_or_bundle, nn.Module):
        model = model_or_bundle
        resolved_map = class_mapping
        resolved_spec = contract_spec or getattr(model, "contract_spec", InputContractSpec())
        resolved_name = model_name or model.__class__.__name__
        resolved_type = model_type or "custom_module"
        resolved_confirmed = bool(labels_confirmed) if labels_confirmed is not None else False
        target_device = torch.device(resolve_target_device(device or "auto"))
    else:
        raise PredictionError(
            f"Expected LoadedModelBundle or torch.nn.Module, got {type(model_or_bundle).__name__}."
        )

    num_classes = len(resolved_map) if isinstance(resolved_map, dict) else 0
    validated_map = _validate_class_mapping(resolved_map, num_classes=max(num_classes, 2))
    validated_inputs = _validate_prediction_tensor(inputs, spec=resolved_spec)

    model.to(target_device)
    model.eval()
    device_inputs = validated_inputs.to(device=target_device)

    with torch.inference_mode():
        raw_logits = model(device_inputs)

    if not isinstance(raw_logits, torch.Tensor) or raw_logits.ndim != 2:
        raise PredictionError(
            f"Model must return a 2D logits tensor [B, K], got {type(raw_logits).__name__} "
            f"with shape {getattr(raw_logits, 'shape', None)}."
        )

    batch_size = validated_inputs.shape[0]
    expected_classes = len(validated_map)
    if tuple(raw_logits.shape) != (batch_size, expected_classes):
        raise PredictionError(
            f"Model output shape {tuple(raw_logits.shape)} does not match expected "
            f"({batch_size}, {expected_classes})."
        )

    if not torch.isfinite(raw_logits).all():
        raise PredictionError("Model produced non-finite (NaN or Inf) logit values.")

    # Multiclass mutually exclusive classification: convert raw logits to probabilities via Softmax
    probabilities = torch.softmax(raw_logits, dim=-1)
    predicted_ids = torch.argmax(probabilities, dim=-1)

    logits_cpu = raw_logits.detach().cpu().tolist()
    probs_cpu = probabilities.detach().cpu().tolist()
    pred_ids_cpu = predicted_ids.detach().cpu().tolist()

    sample_results: List[SamplePrediction] = []
    for idx in range(batch_size):
        pred_id = int(pred_ids_cpu[idx])
        if pred_id not in validated_map:
            raise PredictionError(
                f"Predicted class ID {pred_id} is missing from verified class mapping {validated_map}."
            )
        pred_name = validated_map[pred_id]
        sample_logits = {
            validated_map[cid]: float(logits_cpu[idx][cid]) for cid in range(expected_classes)
        }
        sample_probs = {
            validated_map[cid]: float(probs_cpu[idx][cid]) for cid in range(expected_classes)
        }
        sample_results.append(
            SamplePrediction(
                sample_index=idx,
                predicted_class_id=pred_id,
                predicted_class_name=pred_name,
                logits=sample_logits,
                probabilities=sample_probs,
                confidence=float(probs_cpu[idx][pred_id]),
            )
        )

    return BatchPredictionResponse(
        model_name=resolved_name,
        model_type=resolved_type,
        device=str(target_device),
        num_classes=expected_classes,
        labels_confirmed=resolved_confirmed,
        predictions=sample_results,
        metadata={
            "input_shape": list(validated_inputs.shape),
            "dtype": str(validated_inputs.dtype),
            "postprocessing": "softmax_multiclass",
            "preprocessing_applied_in_wrapper": False,
        },
    )


def predict_single(
    sample: torch.Tensor,
    model_or_bundle: LoadedModelBundle | nn.Module,
    class_mapping: Optional[Dict[int, str]] = None,
    device: Optional[str] = None,
) -> SamplePrediction:
    """Run validated inference on a single 5D sample [1, 1, D, H, W]."""
    if not isinstance(sample, torch.Tensor) or sample.ndim != 5 or sample.shape[0] != 1:
        raise InputContractError(
            "predict_single expects a single 5D sample tensor with shape [1, 1, D, H, W]."
        )
    response = predict_batch(
        inputs=sample,
        model_or_bundle=model_or_bundle,
        class_mapping=class_mapping,
        device=device,
    )
    return response.predictions[0]
