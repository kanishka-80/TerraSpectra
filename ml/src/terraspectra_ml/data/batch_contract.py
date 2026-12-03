import numpy as np

from .patch_dataset import PatchDataset


def prepare_patch_batch(dataset, indices):
    """Prepare an ordered NumPy batch while preserving patch metadata.

    This is a model-independent handoff utility. It does not run inference
    and does not replace the PyTorch DataLoader.
    """
    if not isinstance(dataset, PatchDataset):
        raise TypeError("dataset must be a PatchDataset")

    selected = np.asarray(indices)

    if selected.ndim != 1:
        raise ValueError("indices must be a one-dimensional sequence")

    if selected.size == 0:
        raise ValueError("indices must not be empty")

    if (
        not np.issubdtype(selected.dtype, np.integer)
        or np.issubdtype(selected.dtype, np.bool_)
    ):
        raise ValueError("indices must contain integers")

    selected = selected.astype(np.int64, copy=False)

    if np.any(selected < 0) or np.any(selected >= len(dataset)):
        raise IndexError("batch index is outside the dataset range")

    patches = np.ascontiguousarray(
        dataset.patches[selected],
        dtype=np.float32,
    )

    if not np.isfinite(patches).all():
        raise ValueError("Selected patches contain invalid values")

    labels = None
    if dataset.labels is not None:
        labels = np.ascontiguousarray(
            dataset.labels[selected],
            dtype=np.int64,
        )

    metadata = None
    if dataset.metadata is not None:
        metadata = [
            dataset.get_metadata(int(index))
            for index in selected
        ]

    return {
        "patches": patches,
        "labels": labels,
        "metadata": metadata,
        "indices": selected.copy(),
    }
