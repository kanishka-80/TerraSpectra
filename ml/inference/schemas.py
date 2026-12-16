"""Structured prediction output schemas for TerraSpectra inference."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List


@dataclass(frozen=True)
class SamplePrediction:
    """Structured inference result for a single hyperspectral patch sample."""

    sample_index: int
    predicted_class_id: int
    predicted_class_name: str
    logits: Dict[str, float]
    probabilities: Dict[str, float]
    confidence: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class BatchPredictionResponse:
    """Structured batch inference response returned by predict_batch()."""

    model_name: str
    model_type: str
    device: str
    num_classes: int
    labels_confirmed: bool
    predictions: List[SamplePrediction]
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_name": self.model_name,
            "model_type": self.model_type,
            "device": self.device,
            "num_classes": self.num_classes,
            "labels_confirmed": self.labels_confirmed,
            "predictions": [item.to_dict() for item in self.predictions],
            "metadata": dict(self.metadata),
        }
