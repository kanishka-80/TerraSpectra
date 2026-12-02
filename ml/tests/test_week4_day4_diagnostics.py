import logging
import tempfile
import unittest
from pathlib import Path

try:
    import numpy as np
    import rasterio
    from rasterio.transform import from_origin
    from terraspectra_ml.data.diagnostics import profile_operation
    from terraspectra_ml.data.quality_checks import validate_raster_file
    AVAILABLE = True
except ImportError:
    AVAILABLE = False


class TestPipelineDiagnostics(unittest.TestCase):

    def test_profile_returns_result_and_metrics(self):
        report = profile_operation(
            lambda: sum(range(100)),
            scene_id="fixture-scene",
            tile_id="tile-001",
            config_version="test-v1",
        )

        self.assertEqual(report["result"], 4950)
        self.assertGreaterEqual(report["elapsed_seconds"], 0)
        self.assertGreaterEqual(report["peak_memory_bytes"], 0)
        self.assertEqual(report["scene_id"], "fixture-scene")
        self.assertEqual(report["tile_id"], "tile-001")
        self.assertEqual(report["config_version"], "test-v1")

    def test_profile_rejects_non_callable(self):
        with self.assertRaises(TypeError):
            profile_operation("not-callable")

    def test_profile_logs_context(self):
        with self.assertLogs(
            "terraspectra_ml.data.diagnostics",
            level=logging.INFO,
        ) as captured:
            profile_operation(
                lambda: "ok",
                scene_id="scene-log",
                tile_id="tile-log",
                config_version="cfg-v2",
            )

        output = "\n".join(captured.output)
        self.assertIn("scene-log", output)
        self.assertIn("tile-log", output)
        self.assertIn("cfg-v2", output)

    def test_profile_reraises_operation_error(self):
        def fail():
            raise RuntimeError("fixture failure")

        with self.assertLogs(
            "terraspectra_ml.data.diagnostics",
            level=logging.ERROR,
        ):
            with self.assertRaisesRegex(RuntimeError, "fixture failure"):
                profile_operation(fail, scene_id="failed-scene")


@unittest.skipUnless(AVAILABLE, "NumPy or Rasterio is unavailable")
class TestDay4RasterReliability(unittest.TestCase):

    def test_window_size_must_be_positive_integer_not_boolean(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "scene.tif"
            data = np.arange(16, dtype=np.float32).reshape(1, 4, 4)

            with rasterio.open(
                path,
                "w",
                driver="GTiff",
                height=4,
                width=4,
                count=1,
                dtype="float32",
                crs="EPSG:4326",
                transform=from_origin(70, 30, 0.01, 0.01),
            ) as dst:
                dst.write(data)

            for invalid_size in (0, -1, True, 1.5):
                with self.subTest(window_size=invalid_size):
                    with self.assertRaises(ValueError):
                        validate_raster_file(
                            path,
                            window_size=invalid_size,
                        )

    def test_all_nodata_scene_is_invalid(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "all_nodata.tif"
            data = np.full((1, 4, 4), -9999, dtype=np.float32)

            with rasterio.open(
                path,
                "w",
                driver="GTiff",
                height=4,
                width=4,
                count=1,
                dtype="float32",
                crs="EPSG:4326",
                transform=from_origin(70, 30, 0.01, 0.01),
                nodata=-9999,
            ) as dst:
                dst.write(data)

            result = validate_raster_file(path, window_size=2)

            self.assertFalse(result["valid"])
            self.assertEqual(
                result["band_checks"][0]["finite_pixels"],
                0,
            )
            self.assertTrue(any(
                "no finite pixels" in issue
                for issue in result["issues"]
            ))


if __name__ == "__main__":
    unittest.main()
