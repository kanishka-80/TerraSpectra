"""Inference preprocessing using previously fitted training parameters."""

import numpy as np

from terraspectra_ml.data.preprocessing import StandardNormalizer


def preprocess_inference(
    images,
    normalizer_path,
    expected_band_count,
    metadata=None,
    expected_band_indices=None,
):
    """Validate and normalize channel-first inference images.

    This function never fits or refits preprocessing parameters.
    Band selection and PCA are intentionally outside this pending
    model-contract implementation.
    """
    if (
        not isinstance(expected_band_count, int)
        or isinstance(expected_band_count, bool)
        or expected_band_count < 1
    ):
        raise ValueError("expected_band_count must be a positive integer")

    x = np.asarray(images)

    if x.ndim < 2 or any(size == 0 for size in x.shape):
        raise ValueError("Expected non-empty channel-first inference input")

    if x.shape[1] != expected_band_count:
        raise ValueError("Inference band count does not match expected count")

    if not np.isfinite(x).all():
        raise ValueError("Inference input contains non-finite values")

    if expected_band_indices is not None:
        if metadata is None or "band_indices" not in metadata:
            raise ValueError("Band index metadata is required")

        actual = tuple(metadata["band_indices"])
        expected = tuple(expected_band_indices)

        if actual != expected:
            raise ValueError("Inference band order does not match expected order")

        if len(actual) != expected_band_count:
            raise ValueError("Band metadata length does not match input")

    normalizer = StandardNormalizer.load(normalizer_path)

    if len(normalizer.mean_) != expected_band_count:
        raise ValueError("Saved normalizer band count does not match input")

    result = normalizer.transform(x)

    if not np.isfinite(result).all():
        raise ValueError("Preprocessed inference output contains non-finite values")

    return result
