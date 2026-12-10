import numpy as np


class SpectralPCA:
    """PCA fitted on training samples and reusable without refitting."""

    def __init__(self, n_components=10):
        if not isinstance(n_components, int) or isinstance(n_components, bool) or n_components < 1:
            raise ValueError("n_components must be a positive integer")
        self.n_components = n_components
        self.model = None
        self.n_features_in_ = None
        self.components_ = None
        self.mean_ = None
        self.explained_variance_ratio_ = None

    def fit(self, training_samples):
        from sklearn.decomposition import PCA

        x = np.asarray(training_samples, dtype=np.float32)
        if x.ndim != 2 or not np.isfinite(x).all():
            raise ValueError("Expected finite 2D training data")
        if x.shape[0] < 2 or x.shape[1] < 1:
            raise ValueError("PCA requires at least two samples and one feature")

        count = min(self.n_components, x.shape[0], x.shape[1])
        self.model = PCA(n_components=count, random_state=42)
        self.model.fit(x)
        self.n_features_in_ = x.shape[1]
        self.components_ = self.model.components_.astype(np.float64)
        self.mean_ = self.model.mean_.astype(np.float64)
        self.explained_variance_ratio_ = (
            self.model.explained_variance_ratio_.astype(np.float64)
        )
        return self

    def transform(self, samples):
        if self.components_ is None:
            raise RuntimeError("Fit or load PCA before transform")

        x = np.asarray(samples, dtype=np.float32)
        if x.ndim != 2 or x.shape[1] != self.n_features_in_:
            raise ValueError("Input feature count does not match fitted PCA")
        if not np.isfinite(x).all():
            raise ValueError("PCA input contains non-finite values")

        return ((x - self.mean_) @ self.components_.T).astype(np.float32)

    def fit_transform(self, training_samples):
        return self.fit(training_samples).transform(training_samples)

    def save(self, path):
        if self.components_ is None:
            raise RuntimeError("PCA has not been fitted")
        np.savez(
            path,
            n_components=np.asarray(self.n_components),
            n_features=np.asarray(self.n_features_in_),
            components=self.components_,
            mean=self.mean_,
            explained_variance_ratio=self.explained_variance_ratio_,
        )

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as params:
            n_components = int(params["n_components"])
            n_features = int(params["n_features"])
            components = np.asarray(params["components"], dtype=np.float64)
            mean = np.asarray(params["mean"], dtype=np.float64)
            variance = np.asarray(
                params["explained_variance_ratio"], dtype=np.float64
            )

        if (
            n_components < 1
            or n_features < 1
            or components.ndim != 2
            or components.shape != (len(variance), n_features)
            or len(variance) < 1
            or len(variance) > n_components
            or mean.shape != (n_features,)
            or not np.isfinite(components).all()
            or not np.isfinite(mean).all()
            or not np.isfinite(variance).all()
        ):
            raise ValueError("Invalid saved PCA parameters")

        result = cls(n_components=n_components)
        result.n_features_in_ = n_features
        result.components_ = components
        result.mean_ = mean
        result.explained_variance_ratio_ = variance
        return result

    @property
    def explained_variance_ratio(self):
        if self.explained_variance_ratio_ is None:
            raise RuntimeError("PCA not fitted")
        return self.explained_variance_ratio_
