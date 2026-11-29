"""Unit and integration tests for multi-model evaluation and comparison (Day 20).

Note: All tensors used here are synthetic software fixtures for verifying that
TerraSpectra3DCNN, TerraSpectraViT, and TerraSpectraHybridCNNViT evaluate on identical
held-out batches, compute consistent metrics/confusion matrices, and benchmark
parameters/runtime/VRAM cleanly. They do not represent real classification accuracy.
"""

import pathlib
import subprocess
import sys
import tempfile
import unittest
import torch
from torch.utils.data import DataLoader, TensorDataset

ROOT_DIR = pathlib.Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
SCRIPTS_DIR = ROOT_DIR / "scripts"
for p in (str(SRC_DIR), str(SCRIPTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import evaluate


class TestMultiModelEvaluationAndComparison(unittest.TestCase):
    """Covers Day 20 model loading, identical-sample evaluation, metrics, and blockers."""

    def _build_all_three(self):
        return {
            "3dcnn": evaluate.build_model_by_type(
                "3dcnn",
                model_config_path=ROOT_DIR / "configs" / "model_config.yaml",
                classes_config_path=ROOT_DIR / "configs" / "classes.yaml",
            ),
            "vit": evaluate.build_model_by_type(
                "vit",
                vit_config_path=ROOT_DIR / "configs" / "vit.yaml",
                classes_config_path=ROOT_DIR / "configs" / "classes.yaml",
            ),
            "hybrid": evaluate.build_model_by_type(
                "hybrid",
                hybrid_config_path=ROOT_DIR / "configs" / "hybrid_3dcnn_vit.yaml",
                model_config_path=ROOT_DIR / "configs" / "model_config.yaml",
                vit_config_path=ROOT_DIR / "configs" / "vit.yaml",
                classes_config_path=ROOT_DIR / "configs" / "classes.yaml",
            ),
        }

    def test_01_all_three_models_load_and_compare_on_identical_samples(self) -> None:
        models = self._build_all_three()
        self.assertEqual(set(models.keys()), {"3dcnn", "vit", "hybrid"})

        gen = torch.Generator().manual_seed(42)
        x_eval = torch.randn((12, 32, 9, 9), generator=gen, dtype=torch.float32)
        y_eval = torch.tensor([0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1], dtype=torch.long)
        eval_loader = DataLoader(TensorDataset(x_eval, y_eval), batch_size=4, shuffle=False, num_workers=0)
        sample_5d = torch.randn((4, 1, 32, 9, 9), generator=gen, dtype=torch.float32)

        class_mapping, confirmed = evaluate.load_class_mapping(ROOT_DIR / "configs" / "classes.yaml")
        self.assertFalse(confirmed)
        self.assertEqual(class_mapping, {0: "healthy", 1: "stressed"})

        with tempfile.TemporaryDirectory() as tmpdir:
            summary = evaluate.compare_models_on_loader(
                models=models,
                dataloader=eval_loader,
                class_mapping=class_mapping,
                device=torch.device("cpu"),
                sample_batch_5d=sample_5d,
                base_metadata={
                    "experiment_id": "test_week3_comparison",
                    "evaluation_split": "synthetic_smoke_test",
                    "random_seed": 42,
                    "is_synthetic_smoke_fixture": True,
                },
                output_dir=tmpdir,
            )

            self.assertEqual(summary["num_eval_batches"], 3)
            self.assertTrue(summary["is_synthetic_smoke_fixture"])
            for key in ("3dcnn", "vit", "hybrid"):
                entry = summary["models"][key]
                overall = entry["report"]["evaluation_metrics"]
                cm = entry["report"]["confusion_matrix"]["matrix"]
                perf = entry["performance"]

                self.assertTrue(0.0 <= overall["accuracy"] <= 1.0)
                self.assertTrue(0.0 <= overall["macro_f1"] <= 1.0)
                self.assertEqual(len(cm), 2)
                self.assertEqual(len(cm[0]), 2)
                self.assertEqual(sum(sum(row) for row in cm), 12)
                self.assertGreater(perf["trainable_params"], 0)
                self.assertGreater(perf["mean_inference_ms"], 0.0)
                self.assertTrue((pathlib.Path(tmpdir) / f"{key}_evaluation.json").exists())
                self.assertTrue((pathlib.Path(tmpdir) / f"{key}_evaluation.md").exists())

            self.assertTrue((pathlib.Path(tmpdir) / "comparison_summary.json").exists())

    def test_02_invalid_model_type_and_cli_blocker_enforcement(self) -> None:
        with self.assertRaises(ValueError):
            evaluate.build_model_by_type("unknown_arch")

        proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "evaluate.py"), "--model-type", "hybrid"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("Evaluation blocker", proc.stderr)


if __name__ == "__main__":
    unittest.main()
