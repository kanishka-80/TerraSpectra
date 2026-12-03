"""Unit and repeatability tests for Day 24 clean prediction interface (ml/inference/predict.py).

Note: Synthetic tensors are used strictly for software verification of input validation,
structured output schemas, class-ID mapping, device handling, and repeatability—not for
scientific crop-stress classification performance claims.
"""

import pathlib
import sys
import tempfile
import unittest
import torch
from torch import nn

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
ML_SRC = REPO_ROOT / "ml" / "src"
for p in (str(REPO_ROOT), str(ML_SRC)):
    if p not in sys.path:
        sys.path.insert(0, p)

from ml.inference import (
    BatchPredictionResponse,
    ModelConfigurationError,
    PredictionError,
    SamplePrediction,
    load_final_model_bundle,
    predict_batch,
    predict_single,
    save_verified_checkpoint,
)
from terraspectra_ml.models.input_contract import InputContractError


class _BadShapeModule(nn.Module):
    """Test helper returning an invalid 1D output shape."""

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return torch.zeros((x.shape[0],), device=x.device)


class TestPredictionInterface(unittest.TestCase):
    """Covers Day 24 Tasks 3-8: validation, schemas, mapping, devices, and repeatability."""

    def test_a_valid_batch_and_single_prediction(self) -> None:
        bundle = load_final_model_bundle(device="cpu", require_checkpoint=False)
        gen = torch.Generator().manual_seed(42)
        batch_x = torch.randn((3, 1, 64, 9, 9), generator=gen, dtype=torch.float32)

        resp = predict_batch(batch_x, bundle)
        self.assertIsInstance(resp, BatchPredictionResponse)
        self.assertEqual(resp.model_name, "TerraSpectra3DCNN")
        self.assertEqual(resp.num_classes, 2)
        self.assertFalse(resp.labels_confirmed)
        self.assertEqual(len(resp.predictions), 3)
        self.assertFalse(resp.metadata["preprocessing_applied_in_wrapper"])

        payload = resp.to_dict()
        self.assertIn("predictions", payload)
        for item in resp.predictions:
            self.assertIn(item.predicted_class_id, (0, 1))
            self.assertEqual(
                item.predicted_class_name,
                {0: "healthy", 1: "stressed"}[item.predicted_class_id],
            )
            self.assertEqual(set(item.logits.keys()), {"healthy", "stressed"})
            self.assertEqual(set(item.probabilities.keys()), {"healthy", "stressed"})

        single = predict_single(batch_x[:1], bundle)
        self.assertIsInstance(single, SamplePrediction)
        self.assertEqual(single.predicted_class_id, resp.predictions[0].predicted_class_id)

    def test_b_invalid_inputs_raise_clear_errors(self) -> None:
        bundle = load_final_model_bundle(device="cpu", require_checkpoint=False)

        # Non-tensor input
        with self.assertRaises(InputContractError):
            predict_batch([1.0, 2.0], bundle)  # type: ignore[arg-type]

        # Empty batch (B=0)
        with self.assertRaises(InputContractError):
            predict_batch(torch.empty((0, 1, 64, 9, 9), dtype=torch.float32), bundle)

        # Wrong rank (4D instead of 5D)
        with self.assertRaises(InputContractError):
            predict_batch(torch.randn((2, 64, 9, 9), dtype=torch.float32), bundle)

        # Incorrect channel count (C=0 and C=3)
        with self.assertRaises(InputContractError):
            predict_batch(torch.empty((2, 0, 64, 9, 9), dtype=torch.float32), bundle)
        with self.assertRaises(InputContractError):
            predict_batch(torch.randn((2, 3, 64, 9, 9), dtype=torch.float32), bundle)

        # Unsupported spectral depth (< 8) and unsupported even spatial size (16x16)
        with self.assertRaises(InputContractError):
            predict_batch(torch.randn((2, 1, 4, 9, 9), dtype=torch.float32), bundle)
        with self.assertRaises(InputContractError):
            predict_batch(torch.randn((2, 1, 64, 16, 16), dtype=torch.float32), bundle)

        # Invalid dtype (float64 instead of float32)
        with self.assertRaises(InputContractError):
            predict_batch(torch.randn((2, 1, 64, 9, 9), dtype=torch.float64), bundle)

        # NaN and Inf values
        nan_x = torch.randn((2, 1, 64, 9, 9), dtype=torch.float32)
        nan_x[0, 0, 1, 4, 4] = float("nan")
        with self.assertRaises(InputContractError):
            predict_batch(nan_x, bundle)

        inf_x = torch.randn((2, 1, 64, 9, 9), dtype=torch.float32)
        inf_x[1, 0, 2, 4, 4] = float("inf")
        with self.assertRaises(InputContractError):
            predict_batch(inf_x, bundle)

    def test_c_output_scores_probabilities_and_mapping_consistency(self) -> None:
        bundle = load_final_model_bundle(device="cpu", require_checkpoint=False)
        x = torch.randn((2, 1, 64, 9, 9), dtype=torch.float32)
        resp = predict_batch(x, bundle)

        for item in resp.predictions:
            prob_sum = sum(item.probabilities.values())
            self.assertAlmostEqual(prob_sum, 1.0, places=5)
            for val in item.logits.values():
                self.assertTrue(torch.isfinite(torch.tensor(val)).item())
            best_name = max(item.probabilities.items(), key=lambda kv: kv[1])[0]
            self.assertEqual(item.predicted_class_name, best_name)

    def test_d_and_e_device_behavior_and_repeatability(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = pathlib.Path(tmpdir)
            torch.manual_seed(42)
            base_bundle = load_final_model_bundle(device="cpu", require_checkpoint=False)
            opt = torch.optim.AdamW(base_bundle.model.parameters(), lr=1e-3)
            ckpt = tmp / "day24_repeatability.pt"

            save_verified_checkpoint(
                filepath=ckpt,
                model=base_bundle.model,
                optimizer=opt,
                epoch=1,
                val_loss=0.61,
                seed=42,
                model_name="TerraSpectra3DCNN",
                model_type="3dcnn",
                num_classes=2,
                class_mapping={0: "healthy", 1: "stressed"},
                input_contract=base_bundle.final_config["input_contract"],
                experiment_id="day24_repeatability_software_test",
            )

            loaded_cpu = load_final_model_bundle(
                checkpoint_path=ckpt,
                device="cpu",
                require_checkpoint=True,
            )
            gen = torch.Generator().manual_seed(99)
            sample_batch = torch.randn((4, 1, 64, 9, 9), generator=gen, dtype=torch.float32)

            run_1 = predict_batch(sample_batch, loaded_cpu)
            run_2 = predict_batch(sample_batch, loaded_cpu)

            self.assertFalse(loaded_cpu.model.training)
            for p1, p2 in zip(run_1.predictions, run_2.predictions):
                self.assertEqual(p1.predicted_class_id, p2.predicted_class_id)
                self.assertEqual(p1.predicted_class_name, p2.predicted_class_name)
                for cname in ("healthy", "stressed"):
                    self.assertAlmostEqual(p1.logits[cname], p2.logits[cname], places=6)
                    self.assertAlmostEqual(
                        p1.probabilities[cname], p2.probabilities[cname], places=6
                    )

            if torch.cuda.is_available():
                loaded_cuda = load_final_model_bundle(
                    checkpoint_path=ckpt,
                    device="cuda",
                    require_checkpoint=True,
                )
                run_cuda = predict_batch(sample_batch.to("cuda"), loaded_cuda)
                self.assertEqual(run_cuda.device, "cuda")
                for p_cpu, p_gpu in zip(run_1.predictions, run_cuda.predictions):
                    self.assertEqual(p_cpu.predicted_class_id, p_gpu.predicted_class_id)
                    for cname in ("healthy", "stressed"):
                        self.assertAlmostEqual(
                            p_cpu.probabilities[cname], p_gpu.probabilities[cname], places=4
                        )
                loaded_cuda.model.to("cpu")
                torch.cuda.empty_cache()

    def test_f_error_handling_for_missing_mapping_and_bad_model_output(self) -> None:
        bundle = load_final_model_bundle(device="cpu", require_checkpoint=False)
        x = torch.randn((2, 1, 64, 9, 9), dtype=torch.float32)

        # Missing model
        with self.assertRaises(PredictionError):
            predict_batch(x, None)  # type: ignore[arg-type]

        # Missing or incomplete class mapping
        with self.assertRaises(ModelConfigurationError):
            predict_batch(x, bundle.model, class_mapping={}, device="cpu")
        with self.assertRaises(ModelConfigurationError):
            predict_batch(x, bundle.model, class_mapping={0: "healthy"}, device="cpu")

        # Invalid model output shape (1D instead of 2D [B, K])
        bad_model = _BadShapeModule()
        with self.assertRaises(PredictionError):
            predict_batch(
                x,
                bad_model,
                class_mapping={0: "healthy", 1: "stressed"},
                device="cpu",
                contract_spec=bundle.contract_spec,
            )


if __name__ == "__main__":
    unittest.main()
