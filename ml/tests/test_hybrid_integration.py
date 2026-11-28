"""End-to-end integration tests for TerraSpectraHybridCNNViT training, checkpointing,
and inference consistency (Day 19).

Note: All tensors used here are synthetic software fixtures for verifying DataLoader
compatibility, forward/backward passes, optimizer updates, checkpoint save/load, and
inference output consistency only. They do not represent real classification accuracy.
"""

import pathlib
import sys
import tempfile
import unittest
import torch
from torch.utils.data import DataLoader, TensorDataset
import yaml

ROOT_DIR = pathlib.Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from terraspectra_ml.models import InputContractError, InputContractSpec, TerraSpectraHybridCNNViT
from terraspectra_ml.models.input_contract import adapt_4d_patch_batch_to_5d
from terraspectra_ml.training.train import load_checkpoint, main


class TestHybridEndToEndIntegration(unittest.TestCase):
    """Covers DataLoader integration, one-batch updates, checkpoints, and inference consistency."""

    def _make_synthetic_4d_loaders(self, num_samples: int = 16, bands: int = 32, patch_size: int = 9):
        gen = torch.Generator().manual_seed(42)
        x_train = torch.randn((num_samples, bands, patch_size, patch_size), generator=gen, dtype=torch.float32)
        y_train = torch.randint(0, 2, (num_samples,), generator=gen, dtype=torch.long)
        x_val = torch.randn((8, bands, patch_size, patch_size), generator=gen, dtype=torch.float32)
        y_val = torch.randint(0, 2, (8,), generator=gen, dtype=torch.long)

        train_loader = DataLoader(TensorDataset(x_train, y_train), batch_size=4, shuffle=False, num_workers=0)
        val_loader = DataLoader(TensorDataset(x_val, y_val), batch_size=4, shuffle=False, num_workers=0)
        return train_loader, val_loader

    def test_01_one_batch_forward_backward_and_optimizer_step(self) -> None:
        model = TerraSpectraHybridCNNViT.from_configs(
            hybrid_config_path=ROOT_DIR / "configs" / "hybrid_3dcnn_vit.yaml",
            model_config_path=ROOT_DIR / "configs" / "model_config.yaml",
            vit_config_path=ROOT_DIR / "configs" / "vit.yaml",
            classes_config_path=ROOT_DIR / "configs" / "classes.yaml",
        )
        model.train()
        optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=0.01)

        train_loader, _ = self._make_synthetic_4d_loaders(num_samples=8, bands=48, patch_size=9)
        patches_4d, labels = next(iter(train_loader))
        cubes_5d = adapt_4d_patch_batch_to_5d(patches_4d)
        self.assertEqual(tuple(cubes_5d.shape), (4, 1, 48, 9, 9))

        before_cnn = next(model.cnn.feature_extractor.parameters()).detach().clone()
        before_vit = next(model.vit.encoder.parameters()).detach().clone()
        before_fusion = next(model.fusion.parameters()).detach().clone()

        optimizer.zero_grad(set_to_none=True)
        logits = model(cubes_5d)
        self.assertEqual(tuple(logits.shape), (4, 2))
        self.assertTrue(torch.isfinite(logits).all())

        loss = torch.nn.functional.cross_entropy(logits, labels)
        self.assertTrue(torch.isfinite(loss))
        loss.backward()
        optimizer.step()

        after_cnn = next(model.cnn.feature_extractor.parameters()).detach()
        after_vit = next(model.vit.encoder.parameters()).detach()
        after_fusion = next(model.fusion.parameters()).detach()

        self.assertFalse(torch.equal(before_cnn, after_cnn))
        self.assertFalse(torch.equal(before_vit, after_vit))
        self.assertFalse(torch.equal(before_fusion, after_fusion))

    def test_02_end_to_end_training_checkpoint_and_inference_consistency(self) -> None:
        train_loader, val_loader = self._make_synthetic_4d_loaders(num_samples=16, bands=32, patch_size=9)
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = pathlib.Path(tmpdir)
            with open(ROOT_DIR / "configs" / "hybrid_3dcnn_vit.yaml", "r", encoding="utf-8") as hf:
                hybrid_cfg = yaml.safe_load(hf)

            hybrid_cfg["training_overrides"] = {
                "training": {"epochs": 2, "batch_size": 4, "num_workers": 0},
                "checkpointing": {
                    "checkpoint_dir": str(tmp_path / "checkpoints"),
                    "save_recovery_every_n_epochs": 1,
                },
                "logging": {
                    "run_id": "test_hybrid_smoke",
                    "output_dir": str(tmp_path / "logs"),
                },
            }
            custom_hybrid_yaml = tmp_path / "hybrid_test.yaml"
            with open(custom_hybrid_yaml, "w", encoding="utf-8") as out_f:
                yaml.safe_dump(hybrid_cfg, out_f, sort_keys=False)

            summary = main(
                training_config_path=ROOT_DIR / "configs" / "training.yaml",
                model_config_path=ROOT_DIR / "configs" / "model_config.yaml",
                vit_config_path=ROOT_DIR / "configs" / "vit.yaml",
                classes_config_path=ROOT_DIR / "configs" / "classes.yaml",
                train_loader=train_loader,
                val_loader=val_loader,
                model_type="hybrid",
                hybrid_config_path=custom_hybrid_yaml,
            )

            self.assertEqual(summary["run_id"], "test_hybrid_smoke")
            self.assertEqual(len(summary["history"]), 2)
            for row in summary["history"]:
                self.assertTrue(torch.isfinite(torch.tensor(row["train_loss"])))
                self.assertTrue(torch.isfinite(torch.tensor(row["val_loss"])))

            best_ckpt = pathlib.Path(summary["best_checkpoint"])
            last_ckpt = pathlib.Path(summary["last_recovery_checkpoint"])
            self.assertTrue(best_ckpt.exists())
            self.assertTrue(last_ckpt.exists())

            # Restore checkpoint and verify exact inference consistency in eval mode
            restored_a = TerraSpectraHybridCNNViT.from_configs(
                hybrid_config_path=custom_hybrid_yaml,
                model_config_path=ROOT_DIR / "configs" / "model_config.yaml",
                vit_config_path=ROOT_DIR / "configs" / "vit.yaml",
                classes_config_path=ROOT_DIR / "configs" / "classes.yaml",
            )
            restored_b = TerraSpectraHybridCNNViT.from_configs(
                hybrid_config_path=custom_hybrid_yaml,
                model_config_path=ROOT_DIR / "configs" / "model_config.yaml",
                vit_config_path=ROOT_DIR / "configs" / "vit.yaml",
                classes_config_path=ROOT_DIR / "configs" / "classes.yaml",
            )
            ckpt_a = load_checkpoint(best_ckpt, model=restored_a, map_location="cpu")
            ckpt_b = load_checkpoint(best_ckpt, model=restored_b, map_location="cpu")
            self.assertEqual(ckpt_a["epoch"], ckpt_b["epoch"])
            self.assertEqual(ckpt_a["random_seed"], 42)

            restored_a.eval()
            restored_b.eval()
            probe = torch.randn((3, 1, 32, 9, 9), dtype=torch.float32)
            with torch.no_grad():
                logits_a = restored_a(probe)
                logits_b = restored_b(probe)
            self.assertTrue(torch.allclose(logits_a, logits_b, atol=1e-6))

    def test_03_invalid_inputs_and_khushi_16x16_patch_compatibility(self) -> None:
        model = TerraSpectraHybridCNNViT.from_configs(
            hybrid_config_path=ROOT_DIR / "configs" / "hybrid_3dcnn_vit.yaml",
            model_config_path=ROOT_DIR / "configs" / "model_config.yaml",
            vit_config_path=ROOT_DIR / "configs" / "vit.yaml",
            classes_config_path=ROOT_DIR / "configs" / "classes.yaml",
        )
        model.eval()

        # Default 9x9 contract must reject unaligned 16x16 patches rather than silently reshaping
        khushi_patches_4d = torch.randn((2, 32, 16, 16), dtype=torch.float32)
        with self.assertRaises(InputContractError):
            adapt_4d_patch_batch_to_5d(khushi_patches_4d)

        # Even 16x16 patches are rejected even with matching H/W because target pixel requires odd window
        spec_16 = InputContractSpec(expected_height=16, expected_width=16)
        with self.assertRaises(InputContractError):
            adapt_4d_patch_batch_to_5d(khushi_patches_4d, spec=spec_16)

        # Odd 13x13 patches (local data.yaml) adapt and execute cleanly when configured
        patches_13 = torch.randn((2, 32, 13, 13), dtype=torch.float32)
        spec_13 = InputContractSpec(expected_height=13, expected_width=13)
        cubes_13 = adapt_4d_patch_batch_to_5d(patches_13, spec=spec_13)
        model.cnn.contract_spec = spec_13
        with torch.no_grad():
            logits_13 = model(cubes_13)
        self.assertEqual(tuple(logits_13.shape), (2, 2))
        self.assertTrue(torch.isfinite(logits_13).all())

        # Non-finite input must be rejected by input contract
        bad_cube = cubes_13.clone()
        bad_cube[0, 0, 0, 0, 0] = float("nan")
        with self.assertRaises(InputContractError):
            model(bad_cube)


if __name__ == "__main__":
    unittest.main()
