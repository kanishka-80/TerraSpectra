"""Inference preprocessing using previously fitted training parameters."""

import numpy as np

from terraspectra_ml.data.preprocessing import StandardNormalizer
from terraspectra_ml.features.dimensionality_reduction import SpectralPCA


def preprocess_inference(
    images,
    normalizer_path,
    expected_band_count,
    metadata=None,
    expected_band_indices=None,
    pca_path=None,
):
    """Normalize inference images and optionally apply saved PCA.

    Neither normalization nor PCA parameters are fitted during inference.
    PCA, when requested, is applied independently to each pixel spectrum.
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
    if pca_path is not None:
        pca = SpectralPCA.load(pca_path)
        if pca.n_features_in_ != expected_band_count:
            raise ValueError("Saved PCA feature count does not match input bands")

        channel_last = np.moveaxis(result, 1, -1)
        original_shape = channel_last.shape[:-1]
        flattened = channel_last.reshape(-1, expected_band_count)
        reduced = pca.transform(flattened)
        reduced = reduced.reshape(*original_shape, pca.components_.shape[0])
        result = np.moveaxis(reduced, -1, 1)

    if not np.isfinite(result).all():
        raise ValueError("Preprocessed inference output contains non-finite values")
    return result
