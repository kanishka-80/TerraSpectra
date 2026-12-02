import tempfile
import unittest
from pathlib import Path

try:
    import numpy as np
    import rasterio
    from affine import Affine
    from rasterio.transform import from_origin
    from rasterio.windows import Window
    from terraspectra_ml.data.raster_reader import read_window
    from terraspectra_ml.data.patch_dataset import (
        extract_patches_with_metadata,
    )
    AVAILABLE = True
except ImportError:
    AVAILABLE = False


@unittest.skipUnless(AVAILABLE, "Geospatial dependencies are unavailable")
class TestWeek4Day3Geospatial(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "scene.tif"

        data = np.arange(2 * 4 * 6, dtype=np.float32).reshape(2, 4, 6)

        with rasterio.open(
            self.path,
            "w",
            driver="GTiff",
            height=4,
            width=6,
            count=2,
            dtype="float32",
            crs="EPSG:4326",
            transform=from_origin(70, 30, 0.01, 0.01),
        ) as dst:
            dst.write(data)

    def tearDown(self):
        self.temp.cleanup()

    def test_window_metadata_tracks_pixel_and_geographic_bounds(self):
        result = read_window(
            self.path,
            Window(1, 1, 3, 2),
            return_metadata=True,
        )

        self.assertEqual(result["image"].shape, (2, 2, 3))
        self.assertEqual(result["crs"].to_string(), "EPSG:4326")
        self.assertEqual(result["window"]["row_off"], 1.0)
        self.assertEqual(result["window"]["col_off"], 1.0)
        self.assertEqual(result["window"]["height"], 2.0)
        self.assertEqual(result["window"]["width"], 3.0)
        self.assertEqual(result["source_dimensions"], {
            "width": 6,
            "height": 4,
        })
        self.assertFalse(result["is_edge_window"])
        self.assertEqual(len(result["bounds"]), 4)

    def test_edge_window_is_clipped_to_raster_extent(self):
        result = read_window(
            self.path,
            Window(4, 3, 4, 3),
            return_metadata=True,
        )

        self.assertEqual(result["image"].shape, (2, 1, 2))
        self.assertTrue(result["is_edge_window"])
        self.assertEqual(result["window"]["width"], 2.0)
        self.assertEqual(result["window"]["height"], 1.0)
        self.assertEqual(result["window"]["col_off"], 4.0)
        self.assertEqual(result["window"]["row_off"], 3.0)

    def test_non_overlapping_window_is_rejected(self):
        with self.assertRaises(ValueError):
            read_window(
                self.path,
                Window(10, 10, 2, 2),
                return_metadata=True,
            )

    def test_non_positive_window_is_rejected(self):
        with self.assertRaises(ValueError):
            read_window(
                self.path,
                Window(0, 0, 0, 2),
            )

    def test_patch_metadata_preserves_scene_traceability(self):
        image = np.ones((2, 6, 6), dtype=np.float32)
        transform = Affine.translation(70, 30) @ Affine.scale(0.01, -0.01)

        patches, records = extract_patches_with_metadata(
            image,
            patch_size=3,
            stride=3,
            transform=transform,
            crs="EPSG:4326",
            source_id="day3-fixture-scene",
        )

        self.assertEqual(patches.shape, (4, 2, 3, 3))
        self.assertEqual(len(records), len(patches))
        self.assertTrue(all(
            record["source_id"] == "day3-fixture-scene"
            for record in records
        ))
        self.assertTrue(all(
            record["crs"] == "EPSG:4326"
            for record in records
        ))

    def test_incomplete_edge_patches_are_excluded(self):
        image = np.ones((2, 5, 5), dtype=np.float32)

        patches, records = extract_patches_with_metadata(
            image,
            patch_size=3,
            stride=3,
            source_id="edge-fixture",
        )

        self.assertEqual(patches.shape, (1, 2, 3, 3))
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["row"], 0)
        self.assertEqual(records[0]["column"], 0)


if __name__ == "__main__":
    unittest.main()
