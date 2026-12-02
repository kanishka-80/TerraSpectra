"""Unit and fresh-process integration tests for Day 23 model loading & checkpoint workflow.

Note: Synthetic tensors are used strictly for software verification of model construction,
input contract validation, checkpoint metadata pairing, device placement, and cross-process
reproducibility—not for scientific accuracy claims.
"""

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
import torch
import yaml

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
ML_SRC = REPO_ROOT / "ml" / "src"
for p in (str(REPO_ROOT), str(ML_SRC)):
    if p not in sys.path:
        sys.path.insert(0, p)

from ml.inference.load_model import (
    CheckpointCompatibilityError,
    ModelConfigurationError,
    load_final_model_bundle,
    save_verified_checkpoint,
)
from terraspectra_ml.models.input_contract import InputContractError


class TestSelectedModelStabilizationAndLoading(unittest.TestCase):
    """Covers Day 23 Tasks 5 and 7: input validation, checkpoint pairing, and reproducibility."""

    def test_01_valid_input_forward_and_finite_outputs(self) -> None:
        bundle = load_final_model_bundle(
            final_config_path=REPO_ROOT / "ml" / "configs" / "final_model.yaml",
            device="cpu",
            require_checkpoint=False,
        )
        self.assertEqual(bundle.model_name, "TerraSpectra3DCNN")
        self.assertEqual(bundle.num_classes, 2)
        self.assertEqual(bundle.class_mapping, {0: "healthy", 1: "stressed"})
        self.assertFalse(bundle.labels_confirmed)
        self.assertFalse(bundle.model.training)

        gen = torch.Generator().manual_seed(42)
        x_valid = torch.randn((4, 1, 64, 9, 9), generator=gen, dtype=torch.float32)
        with torch.inference_mode():
            logits = bundle.model(x_valid)

        self.assertEqual(tuple(logits.shape), (4, 2))
        self.assertTrue(torch.isfinite(logits).all().item())

    def test_02_invalid_dimensions_and_ranks_raise_clear_errors(self) -> None:
        bundle = load_final_model_bundle(device="cpu", require_checkpoint=False)

        # Incorrect rank (4D instead of 5D)
        with self.assertRaises(InputContractError):
            bundle.model(torch.randn((2, 64, 9, 9), dtype=torch.float32))

        # Unsupported even spatial dimensions (16x16 instead of odd 9x9)
        with self.assertRaises(InputContractError):
            bundle.model(torch.randn((2, 1, 64, 16, 16), dtype=torch.float32))

        # Insufficient spectral depth (< min_spectral_bands=8)
        with self.assertRaises(InputContractError):
            bundle.model(torch.randn((2, 1, 4, 9, 9), dtype=torch.float32))

        # Non-finite input (NaN)
        bad_nan = torch.randn((2, 1, 64, 9, 9), dtype=torch.float32)
        bad_nan[0, 0, 0, 4, 4] = float("nan")
        with self.assertRaises(InputContractError):
            bundle.model(bad_nan)

    def test_03_missing_and_unexpected_channels_raise_errors(self) -> None:
        bundle = load_final_model_bundle(device="cpu", require_checkpoint=False)

        # Missing channel (C=0)
        with self.assertRaises(InputContractError):
            bundle.model(torch.empty((2, 0, 64, 9, 9), dtype=torch.float32))

        # Unexpected channel count (C=3 instead of C=1)
        with self.assertRaises(InputContractError):
            bundle.model(torch.randn((2, 3, 64, 9, 9), dtype=torch.float32))

    def test_04_checkpoint_errors_and_config_mismatch_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = pathlib.Path(tmpdir)
            missing_ckpt = tmp / "does_not_exist.pt"

            # Missing checkpoint error
            with self.assertRaises(CheckpointCompatibilityError):
                load_final_model_bundle(
                    checkpoint_path=missing_ckpt,
                    device="cpu",
                    require_checkpoint=True,
                )

            # Save a valid checkpoint first
            bundle = load_final_model_bundle(device="cpu", require_checkpoint=False)
            opt = torch.optim.AdamW(bundle.model.parameters(), lr=1e-3)
            ckpt_file = tmp / "cnn3d_verified.pt"
            save_verified_checkpoint(
                filepath=ckpt_file,
                model=bundle.model,
                optimizer=opt,
                epoch=1,
                val_loss=0.65,
                seed=42,
                model_name="TerraSpectra3DCNN",
                model_type="3dcnn",
                num_classes=2,
                class_mapping={0: "healthy", 1: "stressed"},
                input_contract=bundle.final_config["input_contract"],
                experiment_id="day23_unit_test",
            )

            # Refuses silent overwrite when overwrite=False
            with self.assertRaises(FileExistsError):
                save_verified_checkpoint(
                    filepath=ckpt_file,
                    model=bundle.model,
                    optimizer=opt,
                    epoch=2,
                    val_loss=0.60,
                    seed=42,
                    model_name="TerraSpectra3DCNN",
                    model_type="3dcnn",
                    num_classes=2,
                    class_mapping={0: "healthy", 1: "stressed"},
                    input_contract=bundle.final_config["input_contract"],
                    experiment_id="day23_unit_test",
                    overwrite=False,
                )

            # Incompatible checkpoint metadata (wrong architecture / num_classes)
            bad_ckpt = tmp / "incompatible_vit.pt"
            save_verified_checkpoint(
                filepath=bad_ckpt,
                model=bundle.model,
                optimizer=opt,
                epoch=1,
                val_loss=0.65,
                seed=42,
                model_name="TerraSpectraViT",
                model_type="vit",
                num_classes=5,
                class_mapping={0: "a", 1: "b", 2: "c", 3: "d", 4: "e"},
                input_contract=bundle.final_config["input_contract"],
                experiment_id="wrong_arch",
            )
            with self.assertRaises(CheckpointCompatibilityError):
                load_final_model_bundle(
                    checkpoint_path=bad_ckpt,
                    device="cpu",
                    require_checkpoint=True,
                )

            # Configuration mismatch between final_model.yaml and classes.yaml
            bad_final_cfg = dict(bundle.final_config)
            bad_final_cfg["task"] = dict(bad_final_cfg["task"])
            bad_final_cfg["task"]["class_mapping"] = {0: "wrong_a", 1: "wrong_b"}
            bad_cfg_path = tmp / "bad_final_model.yaml"
            with open(bad_cfg_path, "w", encoding="utf-8") as f:
                yaml.safe_dump(bad_final_cfg, f)

            with self.assertRaises(ModelConfigurationError):
                load_final_model_bundle(
                    final_config_path=bad_cfg_path,
                    device="cpu",
                    require_checkpoint=False,
                )

    def test_05_device_placement_and_fresh_process_reproducibility(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = pathlib.Path(tmpdir)
            torch.manual_seed(42)
            bundle = load_final_model_bundle(device="cpu", require_checkpoint=False)
            opt = torch.optim.AdamW(bundle.model.parameters(), lr=1e-3)
            ckpt_file = tmp / "repro_cnn3d.pt"

            save_verified_checkpoint(
                filepath=ckpt_file,
                model=bundle.model,
                optimizer=opt,
                epoch=3,
                val_loss=0.55,
                seed=42,
                model_name="TerraSpectra3DCNN",
                model_type="3dcnn",
                num_classes=2,
                class_mapping={0: "healthy", 1: "stressed"},
                input_contract=bundle.final_config["input_contract"],
                experiment_id="day23_fresh_process_repro",
            )

            gen = torch.Generator().manual_seed(123)
            x_input = torch.randn((3, 1, 64, 9, 9), generator=gen, dtype=torch.float32)
            input_file = tmp / "sample_input.pt"
            output_file = tmp / "fresh_output.pt"
            torch.save(x_input, input_file)

            with torch.inference_mode():
                ref_logits = bundle.model(x_input)

            # Launch a completely fresh Python process to reload config + checkpoint from disk
            worker_code = (
                "import sys, torch; "
                f"sys.path.insert(0, {str(REPO_ROOT)!r}); "
                "from ml.inference.load_model import load_final_model_bundle; "
                f"b = load_final_model_bundle(checkpoint_path={str(ckpt_file)!r}, device='cpu', require_checkpoint=True); "
                f"x = torch.load({str(input_file)!r}, weights_only=True); "
                "\nwith torch.inference_mode():\n    y = b.model(x)\n"
                f"torch.save(y, {str(output_file)!r})"
            )
            proc = subprocess.run(
                [sys.executable, "-c", worker_code],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=f"Fresh process failed: {proc.stderr}")

            fresh_logits = torch.load(output_file, weights_only=True)
            self.assertEqual(tuple(fresh_logits.shape), (3, 2))
            self.assertTrue(torch.allclose(ref_logits, fresh_logits, atol=1e-6))

            # Verify CUDA placement when GPU is available
            if torch.cuda.is_available():
                cuda_bundle = load_final_model_bundle(
                    checkpoint_path=ckpt_file,
                    device="cuda",
                    require_checkpoint=True,
                )
                self.assertEqual(cuda_bundle.device.type, "cuda")
                with torch.inference_mode():
                    cuda_logits = cuda_bundle.model(x_input.to("cuda"))
                self.assertEqual(cuda_logits.device.type, "cuda")
                self.assertTrue(torch.allclose(ref_logits, cuda_logits.cpu(), atol=1e-5))
                cuda_bundle.model.to("cpu")
                torch.cuda.empty_cache()


if __name__ == "__main__":
    unittest.main()
