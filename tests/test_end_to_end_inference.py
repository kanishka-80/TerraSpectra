"""Day 27 End-to-End Inference & Metadata Flow Verification Suite.

Scientific Integrity Notice:
Because confirmed real georeferenced hyperspectral scenes and trained real-data
checkpoints remain pending Data Engineering handoff (ml/configs/data.yaml
source.path=null; ml/configs/final_model.yaml checkpoint.path=null), this suite
verifies end-to-end software pipeline execution, frozen tensor preprocessing
contracts, fresh-process checkpoint loading, and Kanishka/Ritvik metadata
preservation on controlled fixture inputs without claiming field accuracy.
"""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest
import numpy as np
import torch
import yaml

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
ML_SRC = REPO_ROOT / "ml" / "src"
for p in (str(REPO_ROOT), str(ML_SRC)):
    if p not in sys.path:
        sys.path.insert(0, p)

class ContractInferenceService:
    """Lightweight wrapper matching Kanishka's InferenceService(predictor=...) envelope contract."""

    def __init__(self, predictor: TerraSpectraBackendPredictor) -> None:
        self.predictor = predictor

    def predict(self, request: dict) -> dict:
        return {"status": "ok", "data": self.predictor(request)}


from ml.inference import (
    BackendIntegrationError,
    TerraSpectraBackendPredictor,
    load_final_model_bundle,
    predict_batch,
    save_verified_checkpoint,
)
from terraspectra_ml.models.input_contract import InputContractError, adapt_4d_patch_batch_to_5d


class TestEndToEndInference(unittest.TestCase):
    """Verify full software pipeline: preprocessing -> model -> prediction -> backend metadata."""

    def test_01_provisional_blocker_state_is_honestly_declared(self) -> None:
        final_cfg = yaml.safe_load((REPO_ROOT / "ml/configs/final_model.yaml").read_text(encoding="utf-8"))
        classes_cfg = yaml.safe_load((REPO_ROOT / "ml/configs/classes.yaml").read_text(encoding="utf-8"))
        data_cfg = yaml.safe_load((REPO_ROOT / "ml/configs/data.yaml").read_text(encoding="utf-8"))

        self.assertEqual(final_cfg["model"]["name"], "TerraSpectra3DCNN")
        self.assertIsNone(final_cfg["checkpoint"]["path"])
        self.assertFalse(classes_cfg["task"]["confirmed"])
        self.assertIsNone(data_cfg["dataset"]["name"]); self.assertIsNone(data_cfg["dataset"]["ground_truth_path"])

    def test_02_preprocessing_to_prediction_to_backend_metadata_flow(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = pathlib.Path(tmpdir)
            torch.manual_seed(42)

            # 1. Create and load a verified checkpoint in a fresh bundle load
            init_bundle = load_final_model_bundle(device="cpu", require_checkpoint=False)
            opt = torch.optim.AdamW(init_bundle.model.parameters(), lr=1e-3)
            ckpt_path = tmp / "terraspectra_3dcnn_handoff_smoke.pt"

            save_verified_checkpoint(
                filepath=ckpt_path,
                model=init_bundle.model,
                optimizer=opt,
                epoch=1,
                val_loss=0.61,
                seed=42,
                model_name="TerraSpectra3DCNN",
                model_type="3dcnn",
                num_classes=2,
                class_mapping={0: "healthy", 1: "stressed"},
                input_contract=init_bundle.final_config["input_contract"],
                experiment_id="day27_e2e_handoff_verification",
            )

            reloaded_bundle = load_final_model_bundle(
                checkpoint_path=ckpt_path,
                device="cpu",
                require_checkpoint=True,
            )
            self.assertFalse(reloaded_bundle.model.training)
            self.assertEqual(reloaded_bundle.class_mapping, {0: "healthy", 1: "stressed"})

            # 2. Simulate Khushi's NCHW [N, D, H, W] preprocessed patch batch + georeferenced metadata
            rng = np.random.default_rng(42)
            raw_nchw = rng.standard_normal((3, 64, 9, 9)).astype(np.float32)
            labels_np = np.array([0, 1, 0], dtype=np.int64)

            prepared_5d = adapt_4d_patch_batch_to_5d(torch.from_numpy(raw_nchw))
            prepared_labels = torch.from_numpy(labels_np)
            self.assertEqual(tuple(prepared_5d.shape), (3, 1, 64, 9, 9))
            self.assertEqual(prepared_5d.dtype, torch.float32)
            self.assertEqual(tuple(prepared_labels.shape), (3,))

            # 3. Direct prediction interface verification (reproducibility across two calls)
            pred_resp_1 = predict_batch(prepared_5d, reloaded_bundle)
            pred_resp_2 = predict_batch(prepared_5d, reloaded_bundle)
            self.assertEqual(len(pred_resp_1.predictions), 3)

            for p1, p2 in zip(pred_resp_1.predictions, pred_resp_2.predictions):
                self.assertIn(p1.predicted_class_id, (0, 1))
                self.assertEqual(p1.predicted_class_name, reloaded_bundle.class_mapping[p1.predicted_class_id])
                self.assertAlmostEqual(sum(p1.probabilities.values()), 1.0, places=5)
                self.assertEqual(p1.predicted_class_id, p2.predicted_class_id)
                self.assertAlmostEqual(p1.confidence, p2.confidence, places=6)

            # 4. End-to-end backend & frontend response envelope with geospatial metadata preservation
            georef_metadata = [
                {
                    "scene_id": "RICE_BLAST_SCENE_01",
                    "tile_id": "PATCH_R001_C004",
                    "crs": "EPSG:32643",
                    "spatial_resolution_m": 1.5,
                    "center_coords": [73.8567, 18.5204],
                },
                {
                    "scene_id": "RICE_BLAST_SCENE_01",
                    "tile_id": "PATCH_R002_C008",
                    "crs": "EPSG:32643",
                    "spatial_resolution_m": 1.5,
                    "center_coords": [73.8571, 18.5209],
                },
                {
                    "scene_id": "RICE_BLAST_SCENE_02",
                    "tile_id": "PATCH_R005_C002",
                    "crs": "EPSG:32643",
                    "spatial_resolution_m": 1.5,
                    "center_coords": [73.8580, 18.5215],
                },
            ]

            def approved_batch_provider(req_fields: dict) -> dict:
                return {
                    "patches": raw_nchw,
                    "metadata": georef_metadata,
                    "indices": [0, 1, 2],
                }

            predictor = TerraSpectraBackendPredictor.from_startup_config(
                patch_batch_provider=approved_batch_provider,
                checkpoint_path=ckpt_path,
                device="cpu",
                require_checkpoint=True,
            )
            service = ContractInferenceService(predictor=predictor)

            envelope = service.predict(
                {
                    "dataset_id": "rice_blast_hyperspectral_pending",
                    "sensor_name": "VIS-NIR-Hyperspectral",
                    "bounding_box": [73.85, 18.51, 73.86, 18.53],
                    "include_uncertainty": True,
                }
            )

            self.assertEqual(envelope["status"], "ok")
            data = envelope["data"]
            self.assertEqual(data["model_name"], "TerraSpectra3DCNN")
            self.assertEqual(len(data["predictions"]), 3)

            ref = data["scene_tile_reference"]
            self.assertEqual(ref["dataset_id"], "rice_blast_hyperspectral_pending")
            self.assertEqual(ref["sensor_name"], "VIS-NIR-Hyperspectral")
            self.assertEqual(ref["crs"], "EPSG:4326")
            self.assertEqual(ref["scene_ids"], ["RICE_BLAST_SCENE_01", "RICE_BLAST_SCENE_02"])
            self.assertEqual(
                ref["tile_ids"],
                ["PATCH_R001_C004", "PATCH_R002_C008", "PATCH_R005_C002"],
            )
            self.assertEqual(ref["patch_count"], 3)

            for idx, item in enumerate(data["predictions"]):
                self.assertEqual(item["geospatial_metadata"]["tile_id"], georef_metadata[idx]["tile_id"])
                self.assertEqual(item["geospatial_metadata"]["crs"], "EPSG:32643")
                self.assertEqual(item["geospatial_metadata"]["spatial_resolution_m"], 1.5)
                self.assertIn("uncertainty", item)

    def test_03_upstream_even_patch_mismatch_is_caught_before_model(self) -> None:
        # Khushi's data.yaml currently specifies patch.size=16 (even); verify contract blocks it
        with self.assertRaises(InputContractError):
            adapt_4d_patch_batch_to_5d(torch.zeros((2, 64, 16, 16), dtype=torch.float32))


if __name__ == "__main__":
    unittest.main()
