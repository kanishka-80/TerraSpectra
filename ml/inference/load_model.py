"""Stabilized model construction, checkpoint pairing, and safe loading for TerraSpectra."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys
from typing import Any, Dict, Optional
import torch
from torch import nn
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
ML_SRC = REPO_ROOT / "ml" / "src"
if str(ML_SRC) not in sys.path:
    sys.path.insert(0, str(ML_SRC))

from terraspectra_ml.models.cnn3d import TerraSpectra3DCNN
from terraspectra_ml.models.hybrid import TerraSpectraHybridCNNViT
from terraspectra_ml.models.input_contract import (
    InputContractError,
    InputContractSpec,
    resolve_target_device,
    validate_model_input,
)
from terraspectra_ml.models.vit import TerraSpectraViT, ViTArchitectureSpec
from terraspectra_ml.training.train import load_checkpoint, save_checkpoint


class ModelConfigurationError(ValueError):
    """Raised when final_model.yaml, model_config.yaml, or classes.yaml is inconsistent."""


class CheckpointCompatibilityError(RuntimeError):
    """Raised when a checkpoint is missing, corrupt, or incompatible with model configuration."""


@dataclass(frozen=True)
class LoadedModelBundle:
    """Container pairing a verified eval-mode model with its validated metadata and contract."""

    model: nn.Module
    model_name: str
    model_type: str
    device: torch.device
    num_classes: int
    class_mapping: Dict[int, str]
    labels_confirmed: bool
    contract_spec: InputContractSpec
    checkpoint_path: Optional[Path]
    checkpoint_metadata: Dict[str, Any]
    final_config: Dict[str, Any]


def _resolve_repo_path(path_like: str | Path) -> Path:
    p = Path(path_like)
    return p if p.is_absolute() else (REPO_ROOT / p).resolve()


def _load_yaml_dict(path: Path, label: str) -> Dict[str, Any]:
    if not path.exists():
        raise ModelConfigurationError(f"Required {label} file not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ModelConfigurationError(f"Invalid YAML structure in {label}: {path}")
    return data


def save_verified_checkpoint(
    filepath: str | Path,
    model: nn.Module,
    optimizer: torch.optim.Optimizer,
    epoch: int,
    val_loss: Optional[float],
    seed: int,
    model_name: str,
    model_type: str,
    num_classes: int,
    class_mapping: Dict[int, str],
    input_contract: Dict[str, Any],
    experiment_id: str,
    overwrite: bool = False,
) -> Path:
    """Save a checkpoint with explicit architecture, class mapping, and contract metadata."""
    target = Path(filepath)
    if target.exists() and not overwrite:
        raise FileExistsError(
            f"Refusing to overwrite existing checkpoint without overwrite=True: {target}"
        )

    config_snapshot = {
        "model_name": str(model_name),
        "model_type": str(model_type),
        "num_classes": int(num_classes),
        "class_mapping": {int(k): str(v) for k, v in class_mapping.items()},
        "input_contract": dict(input_contract),
        "experiment_id": str(experiment_id),
    }
    return save_checkpoint(
        filepath=target,
        model=model,
        optimizer=optimizer,
        epoch=epoch,
        val_loss=val_loss,
        seed=seed,
        config_snapshot=config_snapshot,
    )


def _validate_checkpoint_metadata(
    ckpt_payload: Dict[str, Any],
    expected_model_name: str,
    expected_model_type: str,
    expected_num_classes: int,
    expected_class_mapping: Dict[int, str],
    expected_channels: int,
    expected_patch_height: Optional[int],
    expected_patch_width: Optional[int],
) -> Dict[str, Any]:
    """Verify checkpoint metadata matches the target model configuration and class definitions."""
    if not isinstance(ckpt_payload, dict) or "model_state_dict" not in ckpt_payload:
        raise CheckpointCompatibilityError(
            "Checkpoint payload is malformed or missing 'model_state_dict'."
        )

    snap = ckpt_payload.get("config")
    if not isinstance(snap, dict):
        raise CheckpointCompatibilityError(
            "Checkpoint is missing required 'config' metadata snapshot for pairing verification."
        )

    ckpt_arch = snap.get("model_name") or snap.get("model", {}).get("name")
    if ckpt_arch is not None and str(ckpt_arch) != expected_model_name:
        raise CheckpointCompatibilityError(
            f"Checkpoint architecture mismatch: checkpoint has '{ckpt_arch}', "
            f"expected '{expected_model_name}'."
        )

    ckpt_type = snap.get("model_type")
    if ckpt_type is not None and str(ckpt_type).lower() != expected_model_type.lower():
        raise CheckpointCompatibilityError(
            f"Checkpoint model_type mismatch: checkpoint has '{ckpt_type}', "
            f"expected '{expected_model_type}'."
        )

    ckpt_classes = snap.get("num_classes")
    if ckpt_classes is not None and int(ckpt_classes) != int(expected_num_classes):
        raise CheckpointCompatibilityError(
            f"Checkpoint num_classes mismatch: checkpoint has {ckpt_classes}, "
            f"expected {expected_num_classes}."
        )

    ckpt_map = snap.get("class_mapping")
    if isinstance(ckpt_map, dict):
        normalized_ckpt_map = {int(k): str(v) for k, v in ckpt_map.items()}
        if normalized_ckpt_map != expected_class_mapping:
            raise CheckpointCompatibilityError(
                f"Checkpoint class_mapping mismatch: checkpoint has {normalized_ckpt_map}, "
                f"expected {expected_class_mapping}."
            )

    ckpt_contract = snap.get("input_contract")
    if isinstance(ckpt_contract, dict):
        if "channel_dim" in ckpt_contract and int(ckpt_contract["channel_dim"]) != expected_channels:
            raise CheckpointCompatibilityError(
                f"Checkpoint input channel_dim mismatch: checkpoint has {ckpt_contract['channel_dim']}, "
                f"expected {expected_channels}."
            )
        if (
            expected_patch_height is not None
            and "default_patch_height" in ckpt_contract
            and ckpt_contract["default_patch_height"] is not None
            and int(ckpt_contract["default_patch_height"]) != int(expected_patch_height)
        ):
            raise CheckpointCompatibilityError(
                f"Checkpoint patch_height mismatch: checkpoint has {ckpt_contract['default_patch_height']}, "
                f"expected {expected_patch_height}."
            )
        if (
            expected_patch_width is not None
            and "default_patch_width" in ckpt_contract
            and ckpt_contract["default_patch_width"] is not None
            and int(ckpt_contract["default_patch_width"]) != int(expected_patch_width)
        ):
            raise CheckpointCompatibilityError(
                f"Checkpoint patch_width mismatch: checkpoint has {ckpt_contract['default_patch_width']}, "
                f"expected {expected_patch_width}."
            )

    return {
        "epoch": ckpt_payload.get("epoch"),
        "val_loss": ckpt_payload.get("val_loss"),
        "random_seed": ckpt_payload.get("random_seed"),
        "experiment_id": snap.get("experiment_id", "unknown"),
    }


def load_final_model_bundle(
    final_config_path: str | Path = "ml/configs/final_model.yaml",
    checkpoint_path: Optional[str | Path] = None,
    device: Optional[str] = None,
    require_checkpoint: bool = True,
) -> LoadedModelBundle:
    """Construct the selected model from final_model.yaml and load its paired checkpoint."""
    final_cfg_file = _resolve_repo_path(final_config_path)
    final_cfg = _load_yaml_dict(final_cfg_file, "final_model.yaml")

    model_sec = final_cfg.get("model")
    task_sec = final_cfg.get("task")
    contract_sec = final_cfg.get("input_contract")
    runtime_sec = final_cfg.get("runtime", {})
    ckpt_sec = final_cfg.get("checkpoint", {})

    if not isinstance(model_sec, dict) or not isinstance(task_sec, dict) or not isinstance(contract_sec, dict):
        raise ModelConfigurationError(
            "final_model.yaml must contain 'model', 'task', and 'input_contract' sections."
        )

    model_name = str(model_sec.get("name", ""))
    model_type = str(model_sec.get("model_type", "")).strip().lower()
    arch_cfg_path = _resolve_repo_path(model_sec.get("architecture_config", "ml/configs/model_config.yaml"))
    classes_cfg_path = _resolve_repo_path(model_sec.get("classes_config", "ml/configs/classes.yaml"))

    arch_cfg = _load_yaml_dict(arch_cfg_path, "architecture_config")
    classes_cfg = _load_yaml_dict(classes_cfg_path, "classes_config")

    labels_confirmed = bool(classes_cfg.get("confirmed", False))
    yaml_class_map = {int(entry["id"]): str(entry["name"]) for entry in classes_cfg.get("classes", [])}
    final_class_map = {int(k): str(v) for k, v in task_sec.get("class_mapping", {}).items()}

    if not yaml_class_map or yaml_class_map != final_class_map:
        raise ModelConfigurationError(
            f"Class mapping mismatch between final_model.yaml ({final_class_map}) "
            f"and classes.yaml ({yaml_class_map})."
        )

    num_classes = int(task_sec.get("num_classes", len(yaml_class_map)))
    if num_classes != len(yaml_class_map) or num_classes < 2:
        raise ModelConfigurationError(
            f"Invalid num_classes={num_classes}; expected {len(yaml_class_map)} (>= 2)."
        )

    expected_channels = int(contract_sec.get("channel_dim", 1))
    min_bands = int(contract_sec.get("min_spectral_bands", 8))
    patch_h = contract_sec.get("default_patch_height")
    patch_w = contract_sec.get("default_patch_width")
    dtype_str = str(contract_sec.get("dtype", "float32"))

    contract_spec = InputContractSpec(
        expected_ndim=5,
        expected_channels=expected_channels,
        expected_depth=None,
        min_depth=min_bands,
        expected_height=int(patch_h) if patch_h is not None else None,
        expected_width=int(patch_w) if patch_w is not None else None,
        allowed_dtypes=(dtype_str,),
    )

    if model_type == "3dcnn":
        if model_name != "TerraSpectra3DCNN":
            raise ModelConfigurationError(
                f"Model name '{model_name}' does not match model_type '3dcnn'."
            )
        model: nn.Module = TerraSpectra3DCNN(
            model_cfg=arch_cfg,
            num_classes=num_classes,
            contract_spec=contract_spec,
        )
    elif model_type == "vit":
        vit_spec = ViTArchitectureSpec.from_yaml(arch_cfg_path)
        model = TerraSpectraViT(spec=vit_spec, num_classes=num_classes)
    elif model_type == "hybrid":
        model = TerraSpectraHybridCNNViT.from_configs(
            hybrid_config_path=arch_cfg_path,
            classes_config_path=classes_cfg_path,
            num_classes_override=num_classes,
        )
    else:
        raise ModelConfigurationError(
            f"Unsupported model_type '{model_type}' in final_model.yaml."
        )

    requested_device = device if device is not None else str(runtime_sec.get("device_preference", "auto"))
    target_device = torch.device(resolve_target_device(requested_device))

    raw_ckpt = checkpoint_path if checkpoint_path is not None else ckpt_sec.get("path")
    resolved_ckpt_path: Optional[Path] = _resolve_repo_path(raw_ckpt) if raw_ckpt is not None else None

    if resolved_ckpt_path is None:
        if require_checkpoint:
            raise CheckpointCompatibilityError(
                "No checkpoint path configured in final_model.yaml or passed explicitly. "
                "Provide a verified checkpoint path or set require_checkpoint=False for architecture smoke checks."
            )
        ckpt_meta: Dict[str, Any] = {"status": "uninitialized_smoke_only"}
    else:
        if not resolved_ckpt_path.exists():
            raise CheckpointCompatibilityError(
                f"Configured checkpoint file does not exist on disk: {resolved_ckpt_path}"
            )
        raw_payload = torch.load(resolved_ckpt_path, map_location="cpu", weights_only=False)
        ckpt_meta = _validate_checkpoint_metadata(
            ckpt_payload=raw_payload,
            expected_model_name=model_name,
            expected_model_type=model_type,
            expected_num_classes=num_classes,
            expected_class_mapping=yaml_class_map,
            expected_channels=expected_channels,
            expected_patch_height=int(patch_h) if patch_h is not None else None,
            expected_patch_width=int(patch_w) if patch_w is not None else None,
        )
        try:
            load_checkpoint(resolved_ckpt_path, model=model, map_location=target_device)
        except RuntimeError as exc:
            raise CheckpointCompatibilityError(
                f"State dict incompatible with {model_name}: {exc}"
            ) from exc

    model.to(target_device)
    model.eval()

    return LoadedModelBundle(
        model=model,
        model_name=model_name,
        model_type=model_type,
        device=target_device,
        num_classes=num_classes,
        class_mapping=yaml_class_map,
        labels_confirmed=labels_confirmed,
        contract_spec=contract_spec,
        checkpoint_path=resolved_ckpt_path,
        checkpoint_metadata=ckpt_meta,
        final_config=final_cfg,
    )
