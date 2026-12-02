import numpy as np
import pytest

from terraspectra_ml.data.preprocessing import StandardNormalizer
from terraspectra_ml.data.inference_preprocess import preprocess_inference


def make_saved_normalizer(tmp_path):
    rng = np.random.default_rng(1202)
    training = rng.normal(size=(8, 3, 4, 4)).astype(np.float32)

    path = tmp_path / "training_normalizer.npz"
    StandardNormalizer().fit(training).save(path)

    return path


def test_inference_reuses_saved_parameters_deterministically(tmp_path):
    path = make_saved_normalizer(tmp_path)
    images = np.ones((2, 3, 4, 4), dtype=np.float32)

    first = preprocess_inference(images, path, expected_band_count=3)
    second = preprocess_inference(images, path, expected_band_count=3)

    assert first.shape == images.shape
    assert first.dtype == np.float32
    assert np.array_equal(first, second)


def test_inference_rejects_wrong_band_count(tmp_path):
    path = make_saved_normalizer(tmp_path)

    with pytest.raises(ValueError, match="band count"):
        preprocess_inference(np.ones((2, 2, 4, 4)), path, 2)


def test_inference_rejects_nonfinite_input(tmp_path):
    path = make_saved_normalizer(tmp_path)
    images = np.ones((2, 3, 4, 4))
    images[0, 0, 0, 0] = np.nan

    with pytest.raises(ValueError, match="non-finite"):
        preprocess_inference(images, path, 3)


def test_inference_checks_band_order_when_expected(tmp_path):
    path = make_saved_normalizer(tmp_path)
    images = np.ones((2, 3, 4, 4))
    metadata = {"band_indices": [2, 1, 0]}

    with pytest.raises(ValueError, match="band order"):
        preprocess_inference(
            images,
            path,
            3,
            metadata=metadata,
            expected_band_indices=[0, 1, 2],
        )


def test_inference_requires_band_metadata_when_expected(tmp_path):
    path = make_saved_normalizer(tmp_path)
    images = np.ones((2, 3, 4, 4))

    with pytest.raises(ValueError, match="metadata is required"):
        preprocess_inference(
            images,
            path,
            3,
            expected_band_indices=[0, 1, 2],
        )


def test_inference_rejects_empty_input(tmp_path):
    path = make_saved_normalizer(tmp_path)

    with pytest.raises(ValueError, match="non-empty"):
        preprocess_inference(np.empty((0, 3, 4, 4)), path, 3)


def test_inference_rejects_invalid_band_count_argument(tmp_path):
    path = make_saved_normalizer(tmp_path)

    with pytest.raises(ValueError, match="positive integer"):
        preprocess_inference(np.ones((2, 3, 4, 4)), path, 0)
