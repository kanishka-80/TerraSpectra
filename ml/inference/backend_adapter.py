"""FastAPI backend integration adapter connecting Khushi's batch handoff and Harsh's ML inference."""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys
from typing import Any, Callable, Dict, List, Optional
from uuid import uuid4
import numpy as np
import torch

REPO_ROOT = Path(__file__).resolve().parents[2]
ML_SRC = REPO_ROOT / "ml" / "src"
if str(ML_SRC) not in sys.path:
    sys.path.insert(0, str(ML_SRC))

from terraspectra_ml.models.input_contract import (
    InputContractError,
    adapt_4d_patch_batch_to_5d,
)
from .load_model import LoadedModelBundle, load_final_model_bundle
from .predict import PredictionError, predict_batch


class BackendIntegrationError(RuntimeError):
    """Raised when the FastAPI-to-ML adapter encounters invalid request or batch handoff state."""


def _extract_request_fields(request: Any) -> Dict[str, Any]:
    """Extract AnalysisRequestSchema attributes or dict keys without importing backend internals."""
    if request is None:
        raise BackendIntegrationError("Analysis request payload must not be None.")
    if hasattr(request, "model_dump"):
        raw = request.model_dump(mode="python")
    elif isinstance(request, dict):
        raw = dict(request)
    else:
        raw = {
            "dataset_id": getattr(request, "dataset_id", None),
            "sensor_name": getattr(request, "sensor_name", None),
            "bounding_box": getattr(request, "bounding_box", None),
            "include_uncertainty": getattr(request, "include_uncertainty", True),
        }

    bbox = raw.get("bounding_box")
    if bbox is not None:
        if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
            raise BackendIntegrationError(
                "bounding_box must be [min_lon, min_lat, max_lon, max_lat] in EPSG:4326."
            )
        min_lon, min_lat, max_lon, max_lat = [float(v) for v in bbox]
        if not (-180.0 <= min_lon < max_lon <= 180.0 and -90.0 <= min_lat < max_lat <= 90.0):
            raise BackendIntegrationError(
                f"Invalid EPSG:4326 bounding_box coordinates: {bbox}."
            )

    return {
        "dataset_id": raw.get("dataset_id"),
        "sensor_name": raw.get("sensor_name"),
        "bounding_box": list(bbox) if bbox is not None else None,
        "include_uncertainty": bool(raw.get("include_uncertainty", True)),
    }


def _normalized_entropy(probs: Dict[str, float]) -> float:
    """Compute normalized Shannon entropy in [0.0, 1.0] across predicted class probabilities."""
    k = len(probs)
    if k <= 1:
        return 0.0
    max_ent = math.log(k)
    ent = 0.0
    for p in probs.values():
        p_clamped = max(float(p), 1e-12)
        ent -= p_clamped * math.log(p_clamped)
    return float(min(max(ent / max_ent, 0.0), 1.0))


@dataclass
class TerraSpectraBackendPredictor:
    """Reusable callable predictor compatible with Kanishka's InferenceService(predictor=...)."""

    model_bundle: LoadedModelBundle
    patch_batch_provider: Callable[[Dict[str, Any]], Dict[str, Any]]

    @classmethod
    def from_startup_config(
        cls,
        patch_batch_provider: Callable[[Dict[str, Any]], Dict[str, Any]],
        final_config_path: str | Path = "ml/configs/final_model.yaml",
        checkpoint_path: Optional[str | Path] = None,
        device: Optional[str] = None,
        require_checkpoint: bool = True,
    ) -> "TerraSpectraBackendPredictor":
        """Load the stabilized model once at FastAPI startup for reuse across requests."""
        bundle = load_final_model_bundle(
            final_config_path=final_config_path,
            checkpoint_path=checkpoint_path,
            device=device,
            require_checkpoint=require_checkpoint,
        )
        return cls(model_bundle=bundle, patch_batch_provider=patch_batch_provider)

    def __call__(self, request: Any) -> Dict[str, Any]:
        """Execute Request -> Approved Batch Handoff -> Model Prediction -> Contract Dict."""
        req_fields = _extract_request_fields(request)
        if self.patch_batch_provider is None:
            raise BackendIntegrationError(
                "No approved patch_batch_provider is configured for backend inference."
            )

        batch_handoff = self.patch_batch_provider(req_fields)
        if not isinstance(batch_handoff, dict) or "patches" not in batch_handoff:
            raise BackendIntegrationError(
                "Approved patch batch handoff must return a dict containing 'patches'."
            )

        raw_patches = batch_handoff["patches"]
        if isinstance(raw_patches, np.ndarray):
            if not np.isfinite(raw_patches).all():
                raise InputContractError("Approved patch batch contains non-finite values.")
            patch_tensor = torch.from_numpy(np.ascontiguousarray(raw_patches)).to(dtype=torch.float32)
        elif isinstance(raw_patches, torch.Tensor):
            patch_tensor = raw_patches
        else:
            raise InputContractError(
                f"Expected numpy.ndarray or torch.Tensor for 'patches', got {type(raw_patches).__name__}."
            )

        if patch_tensor.ndim == 4:
            # Convert Khushi's [N, D, H, W] patch batch to model-ready 5D [N, 1, D, H, W]
            model_ready_tensor = adapt_4d_patch_batch_to_5d(patch_tensor)
        elif patch_tensor.ndim == 5:
            model_ready_tensor = patch_tensor
        else:
            raise InputContractError(
                f"Expected 4D [N, D, H, W] or 5D [N, 1, D, H, W] patches, got {patch_tensor.ndim}D."
            )

        batch_response = predict_batch(
            inputs=model_ready_tensor,
            model_or_bundle=self.model_bundle,
        )

        patch_metadata_list: Optional[List[Dict[str, Any]]] = batch_handoff.get("metadata")
        raw_indices = batch_handoff.get("indices")
        indices_list = (
            [int(i) for i in raw_indices.tolist()]
            if isinstance(raw_indices, np.ndarray)
            else (list(raw_indices) if raw_indices is not None else None)
        )

        if patch_metadata_list is not None and len(patch_metadata_list) != len(batch_response.predictions):
            raise BackendIntegrationError(
                f"Metadata length ({len(patch_metadata_list)}) does not match batch predictions "
                f"({len(batch_response.predictions)})."
            )

        class_counts: Dict[str, int] = {
            cname: 0 for cname in self.model_bundle.class_mapping.values()
        }
        enriched_predictions: List[Dict[str, Any]] = []
        confidences: List[float] = []
        uncertainties: List[float] = []

        for idx, pred in enumerate(batch_response.predictions):
            class_counts[pred.predicted_class_name] += 1
            confidences.append(pred.confidence)
            sample_uncertainty = (
                _normalized_entropy(pred.probabilities)
                if req_fields["include_uncertainty"]
                else None
            )
            if sample_uncertainty is not None:
                uncertainties.append(sample_uncertainty)

            tile_meta: Dict[str, Any] = {}
            if patch_metadata_list is not None and isinstance(patch_metadata_list[idx], dict):
                tile_meta = dict(patch_metadata_list[idx])
            if indices_list is not None and idx < len(indices_list):
                tile_meta.setdefault("dataset_index", int(indices_list[idx]))
            if req_fields["dataset_id"] is not None:
                tile_meta.setdefault("dataset_id", req_fields["dataset_id"])
            if req_fields["sensor_name"] is not None:
                tile_meta.setdefault("sensor_name", req_fields["sensor_name"])

            item_dict = pred.to_dict()
            item_dict["uncertainty"] = sample_uncertainty
            item_dict["geospatial_metadata"] = tile_meta
            enriched_predictions.append(item_dict)

        total = max(len(batch_response.predictions), 1)
        class_distribution = {
            cname: round(count / total, 6) for cname, count in class_counts.items()
        }
        dominant_class = max(class_counts.items(), key=lambda kv: kv[1])[0]
        mean_confidence = float(sum(confidences) / total)
        mean_uncertainty = (
            float(sum(uncertainties) / total) if req_fields["include_uncertainty"] else None
        )

        scene_ids = sorted(
            {
                str(m["scene_id"])
                for m in (patch_metadata_list or [])
                if isinstance(m, dict) and m.get("scene_id") is not None
            }
        )
        tile_ids = sorted(
            {
                str(m["tile_id"])
                for m in (patch_metadata_list or [])
                if isinstance(m, dict) and m.get("tile_id") is not None
            }
        )

        ckpt_meta = self.model_bundle.checkpoint_metadata
        model_version = str(
            ckpt_meta.get("experiment_id")
            or self.model_bundle.final_config.get("version", "1.0.0")
        )

        return {
            "job_id": str(uuid4()),
            "prediction_type": "MODEL_INFERENCE",
            "is_mock": False,
            "inference_status": "completed",
            "model_name": self.model_bundle.model_name,
            "model_type": self.model_bundle.model_type,
            "model_version": model_version,
            "device": str(self.model_bundle.device),
            "labels_confirmed": self.model_bundle.labels_confirmed,
            "dominant_predicted_class": dominant_class,
            "class_distribution": class_distribution,
            "mean_confidence": mean_confidence,
            "mean_uncertainty": mean_uncertainty,
            "scene_tile_reference": {
                "dataset_id": req_fields["dataset_id"],
                "sensor_name": req_fields["sensor_name"],
                "bounding_box": req_fields["bounding_box"],
                "crs": "EPSG:4326" if req_fields["bounding_box"] is not None else None,
                "scene_ids": scene_ids,
                "tile_ids": tile_ids,
                "patch_count": len(enriched_predictions),
            },
            "input_summary": {k: v for k, v in req_fields.items() if v is not None},
            "predictions": enriched_predictions,
        }
