import numpy as np
import pytest

from terraspectra_ml.data.preprocessing import SpectralNormalizer
from terraspectra_ml.features.dimensionality_reduction import SpectralPCA
from terraspectra_ml.data.preprocessing import StandardNormalizer
from terraspectra_ml.data.inference_preprocess import preprocess_inference


def test_spectral_normalizer_save_load(tmp_path):
    x = np.random.default_rng(1).normal(size=(20, 5))
    path = tmp_path / "spectral.npz"
    fitted = SpectralNormalizer().fit(x)
    fitted.save(path)
    loaded = SpectralNormalizer.load(path)
    assert np.allclose(fitted.transform(x), loaded.transform(x))


def test_spectral_normalizer_save_before_fit_fails(tmp_path):
    with pytest.raises(RuntimeError):
        SpectralNormalizer().save(tmp_path / "bad.npz")


def test_pca_save_load_preserves_transform(tmp_path):
    x = np.random.default_rng(2).normal(size=(30, 6))
    fitted = SpectralPCA(3).fit(x)
    path = tmp_path / "pca.npz"
    fitted.save(path)
    loaded = SpectralPCA.load(path)
    assert np.allclose(fitted.transform(x), loaded.transform(x), atol=1e-5)
    assert np.allclose(
        fitted.explained_variance_ratio,
        loaded.explained_variance_ratio,
    )


def test_pca_save_before_fit_fails(tmp_path):
    with pytest.raises(RuntimeError):
        SpectralPCA().save(tmp_path / "bad.npz")


def test_inference_applies_saved_pca_without_refitting(tmp_path):
    rng = np.random.default_rng(3)
    training = rng.normal(size=(20, 4, 5, 5)).astype(np.float32)
    normalizer_path = tmp_path / "normalizer.npz"
    pca_path = tmp_path / "pca.npz"

    StandardNormalizer().fit(training).save(normalizer_path)
    normalized = StandardNormalizer.load(normalizer_path).transform(training)
    pixel_samples = np.moveaxis(normalized, 1, -1).reshape(-1, 4)
    SpectralPCA(2).fit(pixel_samples).save(pca_path)

    inference = rng.normal(size=(2, 4, 5, 5)).astype(np.float32)
    result = preprocess_inference(
        inference,
        normalizer_path,
        expected_band_count=4,
        pca_path=pca_path,
    )
    assert result.shape == (2, 2, 5, 5)
    assert result.dtype == np.float32
    assert np.isfinite(result).all()


def test_inference_rejects_pca_band_mismatch(tmp_path):
    training = np.ones((4, 3, 2, 2), dtype=np.float32)
    normalizer_path = tmp_path / "normalizer.npz"
    pca_path = tmp_path / "pca.npz"
    StandardNormalizer().fit(training).save(normalizer_path)
    SpectralPCA(2).fit(np.random.default_rng(42).normal(size=(10, 4))).save(pca_path)

    with pytest.raises(ValueError, match="PCA feature count"):
        preprocess_inference(
            training,
            normalizer_path,
            expected_band_count=3,
            pca_path=pca_path,
        )
