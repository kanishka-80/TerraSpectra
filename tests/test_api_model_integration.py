"""End-to-end integration tests for Day 25 FastAPI-to-ML inference adapter.

Note: Synthetic tensors and mock batch metadata are used strictly to verify software
contract compatibility, metadata preservation, and error handling—not geospatial or
crop-stress classification accuracy.
"""

import pathlib
import sys
import tempfile
import unittest
import numpy as np
import torch

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
ML_SRC = REPO_ROOT / "ml" / "src"
for p in (str(REPO_ROOT), str(ML_SRC)):
    if p not in sys.path:
        sys.path.insert(0, p)

from ml.inference import (
    BackendIntegrationError,
    CheckpointCompatibilityError,
    TerraSpectraBackendPredictor,
    load_final_model_bundle,
    save_verified_checkpoint,
)
from terraspectra_ml.models.input_contract import InputContractError


class _MockInferenceService:
    """Mirrors Kanishka's backend.app.services.inference_service.InferenceService contract."""

    def __init__(self, predictor):
        self.predictor = predictor

    def predict(self, request):
        data = self.predictor(request)
        return {
            "status": "success",
            "timestamp": "2026-12-05T10:00:00Z",
            "job_id": data["job_id"],
            "data": data,
        }


class TestApiModelIntegration(unittest.TestCase):
    """Covers Day 25 Tasks 3-6: backend adapter, metadata preservation, and error handling."""

    def test_01_end_to_end_prediction_and_metadata_preservation(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = pathlib.Path(tmpdir)
            torch.manual_seed(42)
            base_bundle = load_final_model_bundle(device="cpu", require_checkpoint=False)
            opt = torch.optim.AdamW(base_bundle.model.parameters(), lr=1e-3)
            ckpt = tmp / "day25_startup_cnn3d.pt"

            save_verified_checkpoint(
                filepath=ckpt,
                model=base_bundle.model,
                optimizer=opt,
                epoch=1,
                val_loss=0.58,
                seed=42,
                model_name="TerraSpectra3DCNN",
                model_type="3dcnn",
                num_classes=2,
                class_mapping={0: "healthy", 1: "stressed"},
                input_contract=base_bundle.final_config["input_contract"],
                experiment_id="day25_api_integration_test",
            )

            gen = np.random.default_rng(7)
            patches_4d = gen.standard_normal((3, 64, 9, 9)).astype(np.float32)

            def approved_batch_provider(req_fields):
                return {
                    "patches": patches_4d,
                    "labels": None,
                    "metadata": [
                        {"scene_id": "SCENE_2026_01", "tile_id": "TILE_001", "row": 12, "col": 34},
                        {"scene_id": "SCENE_2026_01", "tile_id": "TILE_002", "row": 12, "col": 43},
                        {"scene_id": "SCENE_2026_02", "tile_id": "TILE_003", "row": 21, "col": 10},
                    ],
                    "indices": np.array([10, 11, 25], dtype=np.int64),
                }

            predictor = TerraSpectraBackendPredictor.from_startup_config(
                patch_batch_provider=approved_batch_provider,
                checkpoint_path=ckpt,
                device="cpu",
                require_checkpoint=True,
            )
            service = _MockInferenceService(predictor=predictor)

            request_payload = {
                "dataset_id": "hyperspectral_demo_01",
                "sensor_name": "AVIRIS-NG",
                "bounding_box": [75.80, 22.60, 75.95, 22.75],
                "include_uncertainty": True,
            }

            envelope = service.predict(request_payload)
            self.assertEqual(envelope["status"], "success")
            data = envelope["data"]

            self.assertEqual(data["prediction_type"], "MODEL_INFERENCE")
            self.assertFalse(data["is_mock"])
            self.assertEqual(data["inference_status"], "completed")
            self.assertEqual(data["model_name"], "TerraSpectra3DCNN")
            self.assertEqual(data["model_version"], "day25_api_integration_test")
            self.assertFalse(data["labels_confirmed"])
            self.assertIn(data["dominant_predicted_class"], ("healthy", "stressed"))
            self.assertAlmostEqual(sum(data["class_distribution"].values()), 1.0, places=5)
            self.assertIsNotNone(data["mean_uncertainty"])

            ref = data["scene_tile_reference"]
            self.assertEqual(ref["dataset_id"], "hyperspectral_demo_01")
            self.assertEqual(ref["sensor_name"], "AVIRIS-NG")
            self.assertEqual(ref["bounding_box"], [75.8, 22.6, 75.95, 22.75])
            self.assertEqual(ref["crs"], "EPSG:4326")
            self.assertEqual(ref["scene_ids"], ["SCENE_2026_01", "SCENE_2026_02"])
            self.assertEqual(ref["tile_ids"], ["TILE_001", "TILE_002", "TILE_003"])
            self.assertEqual(ref["patch_count"], 3)

            # Reuse same startup model instance for a second request without reloading
            model_id_before = id(predictor.model_bundle.model)
            envelope_2 = service.predict(
                {"dataset_id": "hyperspectral_demo_01", "include_uncertainty": False}
            )
            self.assertEqual(id(predictor.model_bundle.model), model_id_before)
            self.assertIsNone(envelope_2["data"]["mean_uncertainty"])

    def test_02_invalid_request_and_batch_inputs_raise_clear_errors(self) -> None:
        bundle = load_final_model_bundle(device="cpu", require_checkpoint=False)

        # Invalid EPSG:4326 bounding box (min_lon >= max_lon)
        predictor_ok = TerraSpectraBackendPredictor(
            model_bundle=bundle,
            patch_batch_provider=lambda req: {
                "patches": np.zeros((1, 64, 9, 9), dtype=np.float32)
            },
        )
        with self.assertRaises(BackendIntegrationError):
            predictor_ok({"bounding_box": [76.0, 22.6, 75.8, 22.7]})

        # Missing 'patches' key in batch handoff
        predictor_missing_key = TerraSpectraBackendPredictor(
            model_bundle=bundle,
            patch_batch_provider=lambda req: {"metadata": []},
        )
        with self.assertRaises(BackendIntegrationError):
            predictor_missing_key({"dataset_id": "demo"})

        # Non-finite values in batch handoff
        bad_patches = np.zeros((1, 64, 9, 9), dtype=np.float32)
        bad_patches[0, 0, 4, 4] = np.nan
        predictor_nan = TerraSpectraBackendPredictor(
            model_bundle=bundle,
            patch_batch_provider=lambda req: {"patches": bad_patches},
        )
        with self.assertRaises(InputContractError):
            predictor_nan({"dataset_id": "demo"})

        # Unsupported even spatial patch dimensions (16x16 instead of odd 9x9)
        predictor_bad_shape = TerraSpectraBackendPredictor(
            model_bundle=bundle,
            patch_batch_provider=lambda req: {
                "patches": np.zeros((1, 64, 16, 16), dtype=np.float32)
            },
        )
        with self.assertRaises(InputContractError):
            predictor_bad_shape({"dataset_id": "demo"})

    def test_03_startup_checkpoint_failure_and_metadata_mismatch_handling(self) -> None:
        with self.assertRaises(CheckpointCompatibilityError):
            TerraSpectraBackendPredictor.from_startup_config(
                patch_batch_provider=lambda req: {},
                checkpoint_path="outputs/nonexistent_day25.pt",
                device="cpu",
                require_checkpoint=True,
            )

        bundle = load_final_model_bundle(device="cpu", require_checkpoint=False)
        predictor_meta_mismatch = TerraSpectraBackendPredictor(
            model_bundle=bundle,
            patch_batch_provider=lambda req: {
                "patches": np.zeros((2, 64, 9, 9), dtype=np.float32),
                "metadata": [{"tile_id": "ONLY_ONE"}],
            },
        )
        with self.assertRaises(BackendIntegrationError):
            predictor_meta_mismatch({"dataset_id": "demo"})


if __name__ == "__main__":
    unittest.main()
